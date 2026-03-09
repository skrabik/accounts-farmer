"""Dzen после входа: меню профиля → «Создать публикацию» → «Написать статью». Логика как в legacy (строки 274-318)."""

import logging
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from utils.browser_utils import current_page_url, save_page_html

log = logging.getLogger(__name__)

# Legacy: два селектора, 5 сек, element_to_be_clickable
PROFILE_TRIGGER_SELECTORS = [
    "[data-testid='profile-menu-wrapper']",
    "[data-testid='profile-menu-wrapper'] button.dzen-layout--avatar__avatar-3y",
]


class DzenLoggedInPage:
    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(driver, 25)

    def is_on_dzen(self) -> bool:
        return "dzen.ru" in self.driver.current_url

    def open_article_editor(self) -> bool:
        """
        Открывает меню профиля → «Создать публикацию» → «Написать статью».
        Один в один как в legacy: клики без scrollIntoView, таймауты 5/10/10, sleep(1)/sleep(1)/sleep(2).
        """
        profile_trigger = None
        for sel in PROFILE_TRIGGER_SELECTORS:
            try:
                el = WebDriverWait(self.driver, 5).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, sel))
                )
                if el and el.is_displayed():
                    profile_trigger = el
                    break
            except Exception:
                profile_trigger = None
        if not profile_trigger:
            url = current_page_url(self.driver)
            saved_html = save_page_html(self.driver, "dzen_profile_menu_error.html")
            log.warning(
                "Кнопка меню профиля не найдена. Страница: %s%s",
                url,
                f". HTML сохранён: {saved_html}" if saved_html else "",
            )
            return False
        profile_trigger.click()
        log.info("Открыто меню профиля")
        time.sleep(1)

        create_btn = WebDriverWait(self.driver, 10).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "button[data-testid='create-button']"))
        )
        create_btn.click()
        log.info("Нажато «Создать публикацию»")
        time.sleep(1)

        article_btn = WebDriverWait(self.driver, 10).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "button[data-testid='profile-menu-create-article']")
            )
        )
        article_btn.click()
        log.info("Нажато «Написать статью»")
        time.sleep(2)
        return True
