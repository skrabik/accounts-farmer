"""Настройки для одного аккаунта (из тела запроса API)."""

import os
import re
from dataclasses import dataclass
from pathlib import Path


def sanitize_profile_name(name: str) -> str:
    """Имя папки профиля: только буквы, цифры, подчёркивания."""
    return re.sub(r"[^a-zA-Z0-9_\-]", "_", str(name)).strip("_").strip("-") or "default"


def get_app_data_dir(project_root: str) -> Path:
    """
    Возвращает корневую папку runtime-данных приложения.
    Через APP_DATA_DIR можно вынести данные в Docker volume.
    """
    configured_dir = os.getenv("APP_DATA_DIR", "").strip()
    if configured_dir:
        data_dir = Path(configured_dir)
    else:
        data_dir = Path(project_root) / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


@dataclass
class Settings:
    """Учётные данные и параметры запуска для одного аккаунта."""

    login: str
    password: str
    article_title: str
    article_text: str
    chrome_profile_dir: str
    headless: bool
    screenshot_path: str = "yandex_login_error.png"

    @property
    def has_article_content(self) -> bool:
        return bool(self.article_title or self.article_text)


def settings_from_account_payload(
    *,
    account_id: str = "",
    account_slug: str = "",
    login: str,
    password: str,
    article_title: str = "",
    article_text: str = "",
    project_root: str,
    headless: bool = True,
) -> Settings:
    """
    Собирает Settings из данных запроса API. Профиль Chrome привязан к account_slug или account_id,
    чтобы одна и та же сессия (куки Dzen/Яндекс) использовалась при повторных запросах с тем же аккаунтом.
    """
    data_dir = get_app_data_dir(project_root)
    profiles_dir = data_dir / "profiles"
    screenshots_dir = data_dir / "screenshots"
    profiles_dir.mkdir(parents=True, exist_ok=True)
    screenshots_dir.mkdir(parents=True, exist_ok=True)

    profile_key = (account_slug or account_id or login).strip()
    profile_name = sanitize_profile_name(profile_key)
    chrome_profile_dir = str(profiles_dir / profile_name)
    
    return Settings(
        login=login.strip(),
        password=password.strip(),
        article_title=(article_title or "").strip(),
        article_text=(article_text or "").strip(),
        chrome_profile_dir=chrome_profile_dir,
        headless=headless,
        screenshot_path=str(screenshots_dir / f"yandex_login_error_{profile_name}.png"),
    )
