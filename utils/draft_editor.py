"""Ввод текста в редакторы вроде Draft.js (посимвольно)."""

import time


def send_keys_char_by_char(element, text: str, delay: float = 0.03) -> None:
    """Ввод текста посимвольно для полей на базе Draft.js."""
    for ch in text:
        element.send_keys(ch)
        time.sleep(delay)
