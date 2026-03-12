"""
FastAPI: эндпоинт для отправки данных аккаунта. Для каждого аккаунта используется
отдельная папка профиля Chrome (по account-slug или account-id), поэтому сессия
Dzen/Яндекс сохраняется между запросами и повторный логин не требуется.
"""

import logging
import os
import threading

from dotenv import load_dotenv
from fastapi import APIRouter, FastAPI, HTTPException

load_dotenv()
from pydantic import BaseModel, Field

from config.settings import settings_from_account_payload
from browser import create_driver
from services import run_dzen_session

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

# Храним ссылки на драйверы, которые пользователь просит оставить открытыми.
_kept_drivers: dict[str, object] = {}
_kept_drivers_lock = threading.Lock()


def should_keep_browser_open() -> bool:
    """Читает флаг из env на каждый запрос, без необходимости перезапуска сервера."""
    return os.getenv("KEEP_BROWSER_OPEN", "false").lower() in ("true", "1", "yes")


def keep_driver_open(driver, account_key: str) -> None:
    """Сохраняет ссылку на драйвер, чтобы Python не закрыл его после завершения запроса."""
    with _kept_drivers_lock:
        old_driver = _kept_drivers.get(account_key)
        _kept_drivers[account_key] = driver
    if old_driver and old_driver is not driver:
        try:
            old_driver.quit()
        except Exception:
            pass


def release_kept_driver(driver) -> None:
    """Удаляет драйвер из реестра открытых браузеров, если он там был."""
    with _kept_drivers_lock:
        for account_key, kept_driver in list(_kept_drivers.items()):
            if kept_driver is driver:
                _kept_drivers.pop(account_key, None)
                break

class ListLogHandler(logging.Handler):
    """Собирает форматированные логи в память для возврата в JSON-ответе."""

    def __init__(self):
        super().__init__()
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        try:
            msg = self.format(record)
            self.messages.append(msg)
        except Exception:
            self.handleError(record)

API_PREFIX = "/accounts-farmer/api"

app = FastAPI(
    title="Yandex Dzen Poster API",
    version="0.1.0",
    docs_url=f"{API_PREFIX}/docs",
    redoc_url=f"{API_PREFIX}/redoc",
    openapi_url=f"{API_PREFIX}/openapi.json",
)
router = APIRouter(prefix=API_PREFIX)


class AccountPayload(BaseModel):
    """Тело запроса: данные аккаунта и статьи."""

    account_id: str = Field("", alias="account-id", description="Уникальный id аккаунта")
    account_slug: str = Field("", alias="account-slug", description="Человекочитаемый слаг аккаунта")
    login: str = Field(..., description="Логин Яндекс")
    password: str = Field(..., description="Пароль")
    article_title: str = Field("", alias="article_title")
    article_text: str = Field("", alias="article_text")
    headless: bool = Field(
        True,
        description="True — браузер в фоне (без окна). False — окно Chrome видно, можно смотреть, что делается.",
    )

    model_config = {"populate_by_name": True}


@router.get("/")
async def root():
    return {"message": "Yandex Dzen Poster API", "docs": f"{API_PREFIX}/docs"}


@router.post("/post-article")
async def post_article(payload: AccountPayload):
    """
    Принимает данные аккаунта и статьи, запускает сессию Chrome (логин в Dzen при необходимости),
    публикует статью. Профиль Chrome сохраняется по account-slug или account-id — при следующих
    запросах с тем же слагом/id сессия уже будет залогинена.
    """
    return await _post_article_json_response(payload)


async def _post_article_json_response(payload: AccountPayload):
    """Выполняет запрос и возвращает итог вместе со всеми логами одним JSON-ответом."""
    project_root = os.path.dirname(os.path.abspath(__file__))
    headless = payload.headless
    keep_browser_open = should_keep_browser_open()
    account_key = payload.account_slug or payload.account_id or payload.login

    if not payload.login or not payload.password:
        raise HTTPException(status_code=400, detail="login и password обязательны")

    handler = ListLogHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S"))
    root = logging.getLogger()
    root.addHandler(handler)

    driver = None
    close_browser = True
    try:
        settings = settings_from_account_payload(
            account_id=payload.account_id,
            account_slug=payload.account_slug,
            login=payload.login,
            password=payload.password,
            article_title=payload.article_title,
            article_text=payload.article_text,
            project_root=project_root,
            headless=headless,
        )
        driver = create_driver(settings)
        log.info("Запуск сессии для аккаунта %s (профиль: %s)", payload.login, settings.chrome_profile_dir)
        if keep_browser_open:
            keep_driver_open(driver, account_key)
            if headless:
                log.info("KEEP_BROWSER_OPEN=true: драйвер будет сохранён, но headless=true не покажет окно браузера")
            else:
                log.info("KEEP_BROWSER_OPEN=true: браузер останется открытым после ответа API")
        ok = run_dzen_session(driver, settings)
        if not ok:
            return {
                "status": "error",
                "account_id": payload.account_id,
                "account_slug": payload.account_slug,
                "message": "Ошибка входа или публикации",
                "logs": handler.messages,
            }
        return {
            "status": "ok",
            "account_id": payload.account_id,
            "account_slug": payload.account_slug,
            "message": "Сессия выполнена, статья опубликована (если заданы заголовок/текст). Сессия сохранена в профиле для следующих запросов.",
            "logs": handler.messages,
        }
    except Exception as e:
        close_browser = False
        log.exception("Ошибка при выполнении сессии")
        raise HTTPException(
            status_code=500,
            detail={
                "message": str(e),
                "logs": handler.messages,
            },
        )
    finally:
        root.removeHandler(handler)
        if driver and not keep_browser_open and close_browser:
            release_kept_driver(driver)
            try:
                driver.quit()
            except Exception:
                pass


@router.post("/post-article/stream")
async def post_article_stream(payload: AccountPayload):
    """
    Совместимость со старым маршрутом: теперь тоже возвращает обычный JSON-ответ
    со всеми логами после завершения сессии.
    """
    return await _post_article_json_response(payload)


app.include_router(router)
