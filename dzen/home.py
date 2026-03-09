"""Главная страница dzen.ru: проверка логина, кнопка «Войти». Логика как в yandex_login_legacy.py."""

import logging
import os

from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from utils.browser_utils import current_page_url, save_page_html

log = logging.getLogger(__name__)

DZEN_URL = "https://dzen.ru"

# Попап «Яндекс станет основным поиском» — кнопка закрытия
PROMO_CLOSE_SELECTOR = (By.CSS_SELECTOR, "[aria-label='Закрыть']")

# Селекторы и таймаут как в legacy (строки 90-96)
LOGIN_BUTTON_SELECTORS = [
    (By.CSS_SELECTOR, "[data-testid='login-button-wrapper'] button"),
    (By.CSS_SELECTOR, "button[data-testid='login-button'][aria-label='Войти']"),
    (By.XPATH, "//button[@data-testid='login-button' and contains(., 'Войти')]"),
    (By.XPATH, "//button[contains(., 'Войти')]"),
    (By.CSS_SELECTOR, "button[aria-label='Войти']"),
]


def dismiss_yandex_search_promo(driver: WebDriver, timeout: float = 5.0) -> None:
    """Закрывает попап «Яндекс станет основным поиском», если он появился."""
    try:
        close_btn = WebDriverWait(driver, timeout).until(
            EC.element_to_be_clickable(PROMO_CLOSE_SELECTOR)
        )
        if close_btn and close_btn.is_displayed():
            close_btn.click()
            log.info("Закрыт попап «Яндекс станет основным поиском»")
    except Exception:
        pass


class DzenHomePage:
    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(driver, 25)

    def open(self) -> None:
        self.driver.get(DZEN_URL)
        log.info("Открыта страница %s", DZEN_URL)
        dismiss_yandex_search_promo(self.driver)

    def is_logged_in(self) -> bool:
        """True, если видно меню профиля (пользователь уже залогинен). Legacy: 5 сек, presence, profile-menu-wrapper."""
        try:
            el = WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "[data-testid='profile-menu-wrapper']")
                )
            )
            if el and el.is_displayed():
                log.info("Пользователь уже залогинен, переходим к созданию статьи")
                return True
        except Exception:
            pass
        return False

    def click_login(self, screenshot_path: str = "yandex_login_error.png") -> bool:
        """Нажимает кнопку «Войти». Legacy: 8 сек, element_to_be_clickable, scrollIntoView, click."""
        for by, selector in LOGIN_BUTTON_SELECTORS:
            try:
                el = WebDriverWait(self.driver, 8).until(
                    EC.element_to_be_clickable((by, selector))
                )
                if el and el.is_displayed():
                    self.driver.execute_script(
                        "arguments[0].scrollIntoView({block: 'center'});", el
                    )
                    el.click()
                    log.info("Нажата кнопка «Войти», ожидание модального окна")
                    return True
            except Exception:
                continue
        url = current_page_url(self.driver)
        html_path = os.path.splitext(screenshot_path)[0] + ".html"
        saved_html = save_page_html(self.driver, html_path)
        log.error(
            "Кнопка «Войти» не найдена. Скриншот: %s. Страница: %s%s",
            screenshot_path,
            url,
            f". HTML сохранён: {saved_html}" if saved_html else "",
        )
        self.driver.save_screenshot(screenshot_path)
        return False
