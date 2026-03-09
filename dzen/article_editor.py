"""Редактор статьи Dzen: заголовок, текст, кнопка «Опубликовать», модалка настроек. Логика как в legacy (строки 318-461)."""

import logging
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from utils.browser_utils import current_page_url, save_page_html
from utils.draft_editor import send_keys_char_by_char

log = logging.getLogger(__name__)

# Legacy: те же селекторы и порядок (строки 324-346)
TITLE_SELECTORS = [
    "[class*='article-editor-desktop--editor__titleInput'] div.public-DraftEditor-content[contenteditable='true']",
    "[class*='editable-input__editableInput'] div.public-DraftEditor-content[contenteditable='true']",
    "[class*='titleInput'] .public-DraftEditor-content[contenteditable='true']",
]

BODY_SELECTORS = [
    "[class*='article-editor-desktop--editor__zenDraftEditor'] div.public-DraftEditor-content[contenteditable='true']",
    "[class*='zen-draft-editor__zenEditor'] div.public-DraftEditor-content[contenteditable='true']",
    "[class*='zenDraftEditor'] .public-DraftEditor-content[contenteditable='true']",
    "div[class*='zenEditor'] div.public-DraftEditor-content[contenteditable='true']",
]

# Попап «Помощь» в редакторе статьи — кнопка закрытия (внутри модалки)
HELP_POPUP_CLOSE_SELECTORS = [
    "div[class*='help-popup'] [aria-label='Закрыть']",
    "[class*='help-popup__closeCross']",
    ".ReactModal__Content[class*='help-popup'] [aria-label='Закрыть']",
]


class ArticleEditorPage:
    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(driver, 25)

    def _find_title_element(self):
        for sel in TITLE_SELECTORS:
            try:
                el = WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, sel))
                )
                if el and el.is_displayed():
                    return el
            except Exception:
                continue
        try:
            root = self.driver.find_element(By.CSS_SELECTOR, "[data-testid='editor-root']")
            content_editables = root.find_elements(
                By.CSS_SELECTOR, "div.public-DraftEditor-content[contenteditable='true']"
            )
            if len(content_editables) >= 2:
                return content_editables[0]
        except Exception:
            pass
        return None

    def _find_body_element(self):
        for sel in BODY_SELECTORS:
            try:
                el = WebDriverWait(self.driver, 8).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, sel))
                )
                if el and el.is_displayed():
                    return el
            except Exception:
                continue
        try:
            all_ce = WebDriverWait(self.driver, 5).until(
                lambda d: d.find_elements(
                    By.CSS_SELECTOR, "div.public-DraftEditor-content[contenteditable='true']"
                )
            )
            if len(all_ce) >= 2 and all_ce[1].is_displayed():
                return all_ce[1]
        except Exception:
            pass
        try:
            root = self.driver.find_element(By.CSS_SELECTOR, "[data-testid='editor-root']")
            content_editables = root.find_elements(
                By.CSS_SELECTOR, "div.public-DraftEditor-content[contenteditable='true']"
            )
            if len(content_editables) >= 2:
                return content_editables[1]
        except Exception:
            pass
        return None

    def _dismiss_help_popup(self, timeout: float = 2.0) -> None:
        """Закрывает попап «Помощь» в редакторе, если он открыт."""
        for selector in HELP_POPUP_CLOSE_SELECTORS:
            try:
                close_btn = WebDriverWait(self.driver, timeout).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                )
                if close_btn and close_btn.is_displayed():
                    close_btn.click()
                    log.info("Закрыт попап «Помощь» в редакторе статьи")
                    time.sleep(0.5)
                    return
            except Exception:
                continue

    def fill_title(self, title: str) -> None:
        """Legacy: title_el.click(), sleep(0.3), Ctrl+A, _send_keys_char_by_char."""
        el = self._find_title_element()
        if not el or not title:
            return
        el.click()
        time.sleep(0.3)
        el.send_keys(Keys.CONTROL, "a")
        send_keys_char_by_char(el, title)
        log.info("Введён заголовок статьи")

    def fill_body(self, text: str) -> None:
        """Legacy: body_el.click(), sleep(0.4), Ctrl+A, sleep(0.2), send_keys_char_by_char или JS fallback."""
        el = self._find_body_element()
        if not el or not text:
            return
        el.click()
        time.sleep(0.4)
        el.send_keys(Keys.CONTROL, "a")
        time.sleep(0.2)
        try:
            send_keys_char_by_char(el, text)
            log.info("Введён текст статьи")
        except Exception:
            try:
                self.driver.execute_script(
                    "var el = arguments[0]; el.focus(); el.innerText = arguments[1]; "
                    "el.dispatchEvent(new Event('input', { bubbles: true }));",
                    el,
                    text,
                )
                log.info("Текст статьи вставлен (JS)")
            except Exception:
                pass

    def click_publish(self) -> None:
        """Legacy: wait 10, scrollIntoView, sleep(0.5), click, sleep(2)."""
        try:
            btn = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "[data-testid='article-publish-btn']"))
            )
            self.driver.execute_script(
                "arguments[0].scrollIntoView({block: 'center'});", btn
            )
            time.sleep(0.5)
            btn.click()
            log.info("Нажата кнопка «Опубликовать»")
            time.sleep(2)
        except Exception as e:
            url = current_page_url(self.driver)
            saved_html = save_page_html(self.driver, "article_editor_error.html")
            log.warning(
                "Кнопка «Опубликовать» не найдена или не нажата: %s. Страница: %s%s",
                e,
                url,
                f". HTML сохранён: {saved_html}" if saved_html else "",
            )

    def handle_publish_modal(self) -> None:
        """Legacy: wait «Опубликовать позже» 10, sleep(1), comment 6, scroll 0.3 click 0.8, all_users 6 JS click 0.5, scrollBy 300, 0.5, uncheck, 0.5, publish-btn 6 scroll 0.3 click 2."""
        try:
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located(
                    (By.XPATH, "//*[contains(., 'Опубликовать позже')]")
                )
            )
            time.sleep(1)
            try:
                comment_trigger = WebDriverWait(self.driver, 6).until(
                    EC.element_to_be_clickable(
                        (By.CSS_SELECTOR, "[data-testid='select-trigger-button-comment']")
                    )
                )
                self.driver.execute_script(
                    "arguments[0].scrollIntoView({block: 'center'});", comment_trigger
                )
                time.sleep(0.3)
                comment_trigger.click()
                log.info("Открыт выбор «Кто может комментировать»")
                time.sleep(0.8)
                all_users = WebDriverWait(self.driver, 6).until(
                    EC.element_to_be_clickable(
                        (By.CSS_SELECTOR, "[data-testid='Все пользователи']")
                    )
                )
                self.driver.execute_script("arguments[0].click();", all_users)
                log.info("Выбрано «Все пользователи» для комментариев")
                time.sleep(0.5)
            except Exception as e:
                url = current_page_url(self.driver)
                saved_html = save_page_html(self.driver, "article_editor_error.html")
                log.warning(
                    "Не удалось выбрать «Все пользователи»: %s. Страница: %s%s",
                    e,
                    url,
                    f". HTML сохранён: {saved_html}" if saved_html else "",
                )
            self.driver.execute_script("window.scrollBy(0, 300);")
            time.sleep(0.5)
            unchecked = False
            for sel in [
                "//*[contains(., 'Опубликовать позже')]//*[contains(@class, 'checkbox-v2__rootElement')]",
                "//*[contains(., 'Опубликовать позже')]//*[contains(@class, 'checkbox-v2__input')]",
                "//*[contains(@class, 'checkbox-v2__rootElement')][ancestor::*[contains(., 'Опубликовать позже')]]",
                "//*[contains(@class, 'checkbox-v2__input')][ancestor::*[contains(., 'Опубликовать позже')]]",
            ]:
                try:
                    els = self.driver.find_elements(By.XPATH, sel)
                    for el in els:
                        if not el.is_displayed():
                            continue
                        inp = el.find_elements(By.CSS_SELECTOR, "input[type='checkbox']")
                        inp = inp[0] if inp else (el if el.tag_name.lower() == "input" else None)
                        if inp and inp.is_selected():
                            self.driver.execute_script("arguments[0].click();", el)
                            log.info("Снята галочка «Опубликовать позже»")
                            unchecked = True
                            break
                    if unchecked:
                        break
                except Exception:
                    continue
            time.sleep(0.5)
            try:
                modal_btn = WebDriverWait(self.driver, 6).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "[data-testid='publish-btn']"))
                )
                self.driver.execute_script(
                    "arguments[0].scrollIntoView({block: 'center'});", modal_btn
                )
                time.sleep(0.3)
                modal_btn.click()
                log.info("Нажата кнопка «Опубликовать» в окне настроек")
                time.sleep(2)
            except Exception as e:
                url = current_page_url(self.driver)
                saved_html = save_page_html(self.driver, "article_editor_error.html")
                log.warning(
                    "Кнопка «Опубликовать» в модалке не найдена: %s. Страница: %s%s",
                    e,
                    url,
                    f". HTML сохранён: {saved_html}" if saved_html else "",
                )
        except Exception as e:
            url = current_page_url(self.driver)
            saved_html = save_page_html(self.driver, "article_editor_error.html")
            log.warning(
                "Окно настроек публикации не обработано: %s. Страница: %s%s",
                e,
                url,
                f". HTML сохранён: {saved_html}" if saved_html else "",
            )

    def fill_and_publish(self, title: str, text: str) -> None:
        """Legacy: если нет title и text — лог и return. Иначе закрытие попапа помощи, fill_title, fill_body, click_publish, handle_publish_modal."""
        if not title and not text:
            log.info("ARTICLE_TITLE и ARTICLE_TEXT не заданы, статья не заполняется")
            return
        self._dismiss_help_popup()
        self.fill_title(title)
        self.fill_body(text)
        self.click_publish()
        self.handle_publish_modal()
