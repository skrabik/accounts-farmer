"""Страница passport.yandex.ru: логин, пароль, WebAuthn, форма кода 2FA."""

import logging
import os
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from utils.browser_utils import current_page_url, save_page_html

log = logging.getLogger(__name__)

LOGIN_INPUT_SELECTORS = [
    (By.XPATH, "//input[@placeholder='Username or email']"),
    (By.XPATH, "//input[@placeholder='Имя пользователя или email']"),
    (By.CSS_SELECTOR, "input[type='text']:not([type='password'])"),
    (By.NAME, "login"),
    (By.XPATH, "//input[contains(@placeholder, 'email') or contains(@placeholder, 'Username')]"),
]

WEBAUTHN_LATER_SELECTORS = [
    (By.CSS_SELECTOR, "[data-testid='webauthn-reg-later-button']"),
    (By.XPATH, "//button[@data-testid='webauthn-reg-later-button']"),
    (By.XPATH, "//button[.//span[contains(text(), 'Напомнить позже')]]"),
    (By.XPATH, "//button[contains(., 'Напомнить позже')]"),
    (By.XPATH, "//span[contains(text(), 'Напомнить позже')]/ancestor::button"),
    (By.XPATH, "//button[contains(., 'позже')]"),
]

CODE_INPUT_SELECTORS = [
    (By.CSS_SELECTOR, "input[inputmode='numeric'][maxlength='6']"),
    (By.CSS_SELECTOR, "input[data-testid*='code']"),
    (By.XPATH, "//input[contains(@placeholder, 'код') or contains(@placeholder, 'code')]"),
    (By.CSS_SELECTOR, "input[type='text'][maxlength='6']"),
]

COOKIE_BANNER_SELECTORS = [
    "#gdpr-popup-v3-button-all",
    ".gdpr-popup-v3-button_id_all",
    "[id='gdpr-popup-v3-button-all']",
]


def _webauthn_or_redirect_or_code(driver):
    if "passport.yandex" not in driver.current_url:
        return True
    if driver.find_elements(By.CSS_SELECTOR, "[data-testid='page-webauthn-reg-start']"):
        return True
    if driver.find_elements(By.CSS_SELECTOR, "input[inputmode='numeric'][maxlength='6']"):
        return True
    return False


class PassportPage:
    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(driver, 25)

    def open(self, auth_url: str) -> None:
        self.driver.get(auth_url)
        log.info("Переход на страницу входа Яндекс")
        WebDriverWait(self.driver, 10).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )

    def fill_login(self, login: str, screenshot_path: str = "yandex_login_error.png") -> bool:
        """Вводит логин и нажимает Enter. При ошибке — скриншот и False."""
        for by, selector in LOGIN_INPUT_SELECTORS:
            try:
                el = WebDriverWait(self.driver, 8).until(
                    EC.visibility_of_element_located((by, selector))
                )
                if el and el.is_displayed():
                    log.info("Поле логина найдено, ввод логина")
                    el.clear()
                    el.send_keys(login)
                    el.send_keys(Keys.ENTER)
                    log.info("Нажат Enter (Далее)")
                    return True
            except Exception:
                continue
        url = current_page_url(self.driver)
        html_path = os.path.splitext(screenshot_path)[0] + ".html"
        saved_html = save_page_html(self.driver, html_path)
        log.error(
            "Поле логина не найдено, сохранён скриншот %s. Страница: %s%s",
            screenshot_path,
            url,
            f". HTML сохранён: {saved_html}" if saved_html else "",
        )
        self.driver.save_screenshot(screenshot_path)
        return False

    def fill_password(self, password: str) -> None:
        """Вводит пароль и нажимает Enter."""
        el = self.wait.until(
            EC.visibility_of_element_located((By.CSS_SELECTOR, "input[type='password']"))
        )
        el.clear()
        el.send_keys(password)
        el.send_keys(Keys.ENTER)
        log.info("Пароль введён, нажат Enter (вход)")

    def wait_after_password(self) -> None:
        """Ждёт уход с passport или появление WebAuthn/формы кода."""
        try:
            WebDriverWait(self.driver, 20).until(_webauthn_or_redirect_or_code)
        except Exception:
            pass
        time.sleep(1)

    def _dismiss_cookie_banner(self) -> None:
        for sel in COOKIE_BANNER_SELECTORS:
            try:
                els = self.driver.find_elements(By.CSS_SELECTOR, sel)
                if els and els[0].is_displayed():
                    self.driver.execute_script("arguments[0].click();", els[0])
                    log.info("Баннер cookies закрыт (Allow all)")
                    time.sleep(1)
                    return
            except Exception:
                pass

    def _click_webauthn_later(self) -> bool:
        """Нажимает «Напомнить позже» на странице WebAuthn. Возвращает True если нажато."""
        for by, selector in WEBAUTHN_LATER_SELECTORS:
            try:
                el = WebDriverWait(self.driver, 6).until(
                    EC.element_to_be_clickable((by, selector))
                )
                if el and el.is_displayed():
                    self.driver.execute_script(
                        "arguments[0].scrollIntoView({block: 'center'});", el
                    )
                    time.sleep(0.5)
                    self.driver.execute_script("arguments[0].click();", el)
                    log.info("Страница WebAuthn закрыта (нажато «Напомнить позже»)")
                    time.sleep(2)
                    return True
            except Exception:
                continue
        # Fallback: ActionChains
        for by, selector in WEBAUTHN_LATER_SELECTORS:
            try:
                els = self.driver.find_elements(by, selector)
                if els and els[0].is_displayed():
                    ActionChains(self.driver).move_to_element(els[0]).pause(0.3).click().perform()
                    log.info("Страница WebAuthn закрыта (ActionChains)")
                    time.sleep(2)
                    return True
            except Exception:
                pass
        return False

    def _is_webauthn_page(self) -> bool:
        els = self.driver.find_elements(By.CSS_SELECTOR, "[data-testid='page-webauthn-reg-start']")
        if els and els[0].is_displayed():
            return True
        return "webauthn" in self.driver.current_url.lower()

    def _find_code_input(self):
        for by, selector in CODE_INPUT_SELECTORS:
            try:
                els = self.driver.find_elements(by, selector)
                if els and els[0].is_displayed():
                    return els[0]
            except Exception:
                pass
        return None

    def handle_webauthn_and_redirect(
        self, screenshot_path: str = "yandex_login_error.png"
    ) -> bool:
        """
        Обрабатывает WebAuthn («Напомнить позже») и ждёт редирект с passport.
        Если появляется форма кода 2FA — выходим из цикла (код не вводим).
        Возвращает True если успешно ушли с passport.
        """
        for _ in range(25):
            if "passport.yandex" not in self.driver.current_url:
                return True
            if self._is_webauthn_page():
                self._dismiss_cookie_banner()
                if self._click_webauthn_later():
                    break
            if self._find_code_input():
                # Форма кода есть — логика ввода кода отключена
                break
            time.sleep(1)
        try:
            WebDriverWait(self.driver, 15).until(
                lambda d: "passport.yandex" not in d.current_url
            )
            return True
        except Exception:
            url = current_page_url(self.driver)
            saved_html = save_page_html(self.driver, "passport_redirect_timeout.html")
            log.warning(
                "Редирект не произошёл за 15 сек, продолжаем без ожидания. Страница: %s%s",
                url,
                f". HTML сохранён: {saved_html}" if saved_html else "",
            )
            return False
