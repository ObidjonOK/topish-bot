"""Translation registry — loads all locales and provides t()."""
from __future__ import annotations

from app.config import settings
from app.locales import en, ru, uz

LANGS = {
    "uz": uz.TEXTS,
    "ru": ru.TEXTS,
    "en": en.TEXTS,
}


def t(key: str, lang: str | None = None, **fmt) -> str:
    lang = (lang or settings.default_lang) if (lang or "") in LANGS else settings.default_lang
    table = LANGS.get(lang, LANGS["uz"])
    text = table.get(key) or LANGS["uz"].get(key) or key
    if fmt:
        try:
            return text.format(**fmt)
        except Exception:
            return text
    return text
