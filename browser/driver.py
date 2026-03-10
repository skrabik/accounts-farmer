"""Создание Chrome-драйвера с опциями (профиль, анти-детект)."""

import logging
import os
import shutil
from importlib import import_module
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

from config.settings import Settings

log = logging.getLogger(__name__)


def cleanup_stale_profile_locks(profile_dir: Path) -> None:
    """Удаляет lock-файлы Chrome, оставшиеся после аварийного завершения."""
    removed = []
    for path in profile_dir.glob("Singleton*"):
        try:
            path.unlink()
            removed.append(path.name)
        except FileNotFoundError:
            continue
        except OSError as exc:
            log.warning("Не удалось удалить lock-файл профиля %s: %s", path, exc)
    if removed:
        log.info("Удалены stale lock-файлы Chrome: %s", ", ".join(sorted(removed)))


def resolve_chrome_binary() -> str | None:
    """Возвращает путь к Chrome, если он явно найден в текущей ОС."""
    env_binary = os.getenv("CHROME_BINARY", "").strip()
    if env_binary:
        if Path(env_binary).exists():
            return env_binary
        log.warning("CHROME_BINARY указан, но путь не существует: %s", env_binary)

    for command in ("google-chrome-stable", "google-chrome", "chrome", "chromium", "chromium-browser"):
        binary_path = shutil.which(command)
        if binary_path:
            return binary_path

    local_app_data = os.getenv("LOCALAPPDATA", "")
    program_files = os.getenv("PROGRAMFILES", "")
    program_files_x86 = os.getenv("PROGRAMFILES(X86)", "")
    windows_candidates = [
        Path(local_app_data) / "Google/Chrome/Application/chrome.exe",
        Path(program_files) / "Google/Chrome/Application/chrome.exe",
        Path(program_files_x86) / "Google/Chrome/Application/chrome.exe",
    ]
    for candidate in windows_candidates:
        if str(candidate) and candidate.exists():
            return str(candidate)

    return None


def apply_stealth_settings(driver: webdriver.Chrome) -> None:
    """Применяет анти-детект настройки к уже созданному Chrome-драйверу."""
    stealth_fn = import_module("selenium_stealth").stealth
    stealth_fn(
        driver,
        languages=["ru-RU", "ru"],
        vendor="Google Inc.",
        platform="Win32",
        webgl_vendor="Intel Inc.",
        renderer="Intel Iris OpenGL Engine",
        fix_hairline=True,
    )
    driver.execute_script(
        "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    )


def create_driver(settings: Settings) -> webdriver.Chrome:
    """Создаёт и возвращает экземпляр Chrome с настроенным профилем и опциями."""
    profile_dir = Path(settings.chrome_profile_dir)
    profile_dir.mkdir(parents=True, exist_ok=True)
    cleanup_stale_profile_locks(profile_dir)

    options = Options()
    options.page_load_strategy = "eager"
    chrome_binary = resolve_chrome_binary()
    if chrome_binary:
        options.binary_location = chrome_binary
    options.add_argument(f"--user-data-dir={profile_dir}")
    options.add_argument("--profile-directory=Default")
    if settings.headless:
        options.add_argument("--headless=new")
        log.info("Режим headless включён")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-setuid-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-software-rasterizer")
    options.add_argument("--no-first-run")
    options.add_argument("--no-default-browser-check")
    options.add_argument("--remote-debugging-port=9222")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)

    service = Service()

    log.info("Профиль браузера (сессия): %s", settings.chrome_profile_dir)
    log.info("Chrome binary: %s", options.binary_location or "auto-detect")
    driver = webdriver.Chrome(service=service, options=options)
    apply_stealth_settings(driver)
    driver.set_window_size(1920, 1080)
    log.info("Браузер Chrome запущен")
    return driver
