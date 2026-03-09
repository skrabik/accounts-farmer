"""Создание Chrome-драйвера с опциями (профиль, анти-детект)."""

import logging
import os

from selenium import webdriver
from selenium.webdriver.chrome.options import Options

from config.settings import Settings

log = logging.getLogger(__name__)


def create_driver(settings: Settings) -> webdriver.Chrome:
    """Создаёт и возвращает экземпляр Chrome с настроенным профилем и опциями."""
    options = Options()
    options.page_load_strategy = "eager"
    options.add_argument(f"--user-data-dir={settings.chrome_profile_dir}")
    options.add_argument("--profile-directory=Default")
    if settings.headless:
        options.add_argument("--headless=new")
        log.info("Режим headless включён")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)

    log.info("Профиль браузера (сессия): %s", settings.chrome_profile_dir)
    driver = webdriver.Chrome(options=options)
    driver.execute_script(
        "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    )
    driver.set_window_size(1920, 1080)
    log.info("Браузер Chrome запущен")
    return driver
