"""
Ядро локализации GuitarFans.
Объединяет языковые модули из localization.languages и предоставляет API перевода.
"""
from config.logger_config import get_logger
from state.settings_state import settings_state as settings_manager
from localization.languages import LANGUAGES_MAP

logger = get_logger("Localization")

TRANSLATIONS = LANGUAGES_MAP

def get_text(key, default=None):
    """Возвращает перевод по ключу для текущего языка с фолбэком на en и ru."""
    lang = settings_manager.language
    if lang not in TRANSLATIONS:
        lang = "ru"
    text = TRANSLATIONS[lang].get(key)
    if text is None:
        text = TRANSLATIONS["en"].get(key)
    if text is None:
        text = TRANSLATIONS["ru"].get(key, default if default else key)
    return text

def format_text(key, default=None, **kwargs):
    """Возвращает перевод с подстановкой {placeholder}."""
    text = get_text(key, default)
    try:
        return text.format(**kwargs)
    except Exception:
        return text

def get_available_languages():
    """Список всех 12 поддерживаемых языков."""
    return list(TRANSLATIONS.keys())
