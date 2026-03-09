"""
Сценарий один в один как в yandex_login_legacy.py:
открыть dzen.ru → проверка логина → при необходимости логин через passport → меню профиля → редактор → публикация.
"""

import logging

from config.settings import Settings
from dzen.home import DzenHomePage
from dzen.auth_modal import get_auth_url
from dzen.passport_page import PassportPage
from dzen.logged_in import DzenLoggedInPage
from dzen.article_editor import ArticleEditorPage
from utils.browser_utils import current_page_url, save_page_html

log = logging.getLogger(__name__)


def run_dzen_session(driver, settings: Settings) -> bool:
    """
    Полный сценарий как в legacy: без лишних ожиданий dzen.ru и без закрытия баннера.
    Возвращает True при успехе. При фатальной ошибке логина возвращает False.
    """
    home = DzenHomePage(driver)
    home.open()

    if not home.is_logged_in():
        if not home.click_login(settings.screenshot_path):
            return False
        auth_url = get_auth_url(driver, settings.screenshot_path)
        if not auth_url:
            return False
        passport = PassportPage(driver)
        passport.open(auth_url)
        if not passport.fill_login(settings.login, settings.screenshot_path):
            return False
        passport.fill_password(settings.password)
        passport.wait_after_password()
        passport.handle_webauthn_and_redirect(settings.screenshot_path)

    if not (logged_in := DzenLoggedInPage(driver)).is_on_dzen():
        url = current_page_url(driver)
        saved_html = save_page_html(driver, "dzen_session_not_dzen.html")
        log.warning(
            "Текущий URL не dzen.ru, пропуск создания статьи. Страница: %s%s",
            url,
            f". HTML сохранён: {saved_html}" if saved_html else "",
        )
        return True

    try:
        if logged_in.open_article_editor():
            editor = ArticleEditorPage(driver)
            editor.fill_and_publish(settings.article_title, settings.article_text)
    except Exception as e:
        url = current_page_url(driver)
        saved_html = save_page_html(driver, "dzen_session_error.html")
        log.warning(
            "Меню профиля или создание статьи: %s. Страница: %s%s",
            e,
            url,
            f". HTML сохранён: {saved_html}" if saved_html else "",
        )

    return True
