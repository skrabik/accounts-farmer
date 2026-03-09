"""Создание Chrome-драйвера с опциями (профиль, анти-детект)."""

import logging
import os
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


def create_driver(settings: Settings) -> webdriver.Chrome:
    """Создаёт и возвращает экземпляр Chrome с настроенным профилем и опциями."""
    profile_dir = Path(settings.chrome_profile_dir)
    profile_dir.mkdir(parents=True, exist_ok=True)
    cleanup_stale_profile_locks(profile_dir)

    running_in_docker = Path("/.dockerenv").exists()
    headless_enabled = settings.headless
    if not headless_enabled and running_in_docker and not os.getenv("DISPLAY"):
        log.warning("В Docker без DISPLAY принудительно включён headless-режим")
        headless_enabled = True

    options = Options()
    options.page_load_strategy = "eager"
    options.binary_location = os.getenv("CHROME_BINARY", "/usr/bin/google-chrome-stable")
    options.add_argument(f"--user-data-dir={profile_dir}")
    options.add_argument("--profile-directory=Default")
    if headless_enabled:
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
    log.info("Chrome binary: %s", options.binary_location)
    driver = webdriver.Chrome(service=service, options=options)
    driver.execute_script(
        "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    )
    driver.set_window_size(1920, 1080)
    log.info("Браузер Chrome запущен")
    return driver
