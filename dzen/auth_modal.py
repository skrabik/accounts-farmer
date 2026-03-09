"""Модальное окно «Войти» на dzen.ru: ссылка «Войти через Яндекс ID»."""

import logging

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

import os

from utils.browser_utils import current_page_url, save_page_html

log = logging.getLogger(__name__)

AUTH_LINK_SELECTORS = [
    "a[aria-label='Войти через Яндекс ID']",
    "a[href*='passport.yandex'][href*='dzen']",
]


def get_auth_url(driver, screenshot_path: str = "yandex_login_error.png") -> str | None:
    """Ищет ссылку на авторизацию в модалке и возвращает её href. При ошибке — скриншот и None."""
    for selector in AUTH_LINK_SELECTORS:
        try:
            el = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, selector))
            )
            if el and el.get_attribute("href"):
                url = el.get_attribute("href")
                log.info("Найдена ссылка на авторизацию: %s...", url[:70])
                return url
        except Exception:
            continue
    url = current_page_url(driver)
    html_path = os.path.splitext(screenshot_path)[0] + ".html"
    saved_html = save_page_html(driver, html_path)
    log.error(
        "Ссылка на авторизацию в модалке не найдена, скриншот: %s. Страница: %s%s",
        screenshot_path,
        url,
        f". HTML сохранён: {saved_html}" if saved_html else "",
    )
    driver.save_screenshot(screenshot_path)
    return None
