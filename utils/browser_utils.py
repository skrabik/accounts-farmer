"""Вспомогательные функции для работы с браузером (логирование, отладка)."""

import os


def current_page_url(driver) -> str:
    """Возвращает текущий URL страницы для логов. При ошибке — строка «(URL недоступен)»."""
    try:
        return driver.current_url
    except Exception:
        return "(URL недоступен)"


def save_page_html(driver, filepath: str) -> str | None:
    """
    Сохраняет полный HTML страницы (driver.page_source) в файл.
    Возвращает filepath при успехе, None при ошибке.
    """
    try:
        html = driver.page_source
        if html is None:
            return None
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html)
        return filepath
    except Exception:
        return None
