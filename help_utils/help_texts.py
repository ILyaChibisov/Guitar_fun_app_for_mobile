"""
Тексты и структура разделов экрана помощи (HelpScreen).
Легко расширяется добавлением новых словарей в HELP_SECTIONS и поддержкой языков.
"""

HELP_SECTIONS = [
    {
        "id": "about_app",
        "icon": "guitar-pick-outline",
        "avatar": "studio_avatar_1",
        "titles": {
            "ru": "О приложении",
            "en": "About App",
        },
        "bodies": {
            "ru": (
                "Привет, гитарист! Добро пожаловать в GuitarFans — твою карманную "
                "студию и репетиционную базу в одном флаконе.\n\n"
                "Здесь собрано всё, чтобы не искать по разным углам: огромная "
                "библиотека песен с умной сменой тональности и автопрокруткой, "
                "интерактивный атлас аккордов с озвучкой струн, точный тюнер, "
                "метроном и музыкальный словарь.\n\n"
                "Листай разделы стрелками внизу, чтобы познакомиться с возможностями "
                "приложения!"
            ),
            "en": (
                "Hey guitarist! Welcome to GuitarFans — your pocket studio and "
                "rehearsal room all in one place.\n\n"
                "Everything you need is right here: a huge song library with smart "
                "transposition and auto-scroll, an interactive chord atlas with real "
                "string playback, a precision tuner, metronome, and music dictionary.\n\n"
                "Use the arrows below to explore all sections!"
            ),
        },
    },
    {
        "id": "user_agreement",
        "icon": "file-document-outline",
        "avatar": "studio_avatar_2",
        "titles": {
            "ru": "Пользовательское соглашение",
            "en": "User Agreement",
        },
        "bodies": {
            "ru": "Текст раздела «Пользовательское соглашение» будет добавлен позже.",
            "en": "User Agreement text will be added soon.",
        },
    },
    {
        "id": "sections_general",
        "icon": "view-grid-outline",
        "avatar": "studio_avatar_3",
        "titles": {
            "ru": "Разделы: Общее",
            "en": "Sections: Overview",
        },
        "bodies": {
            "ru": "Текст раздела «Разделы: Общее» будет добавлен позже.",
            "en": "Sections Overview text will be added soon.",
        },
    },
    {
        "id": "section_songs",
        "icon": "music-note-eighth",
        "avatar": "studio_avatar_4",
        "titles": {
            "ru": "Раздел: Песни",
            "en": "Section: Songs",
        },
        "bodies": {
            "ru": "Текст раздела «Раздел: Песни» будет добавлен позже.",
            "en": "Songs Section text will be added soon.",
        },
    },
    {
        "id": "section_chords",
        "icon": "guitar-acoustic",
        "avatar": "studio_avatar_5",
        "titles": {
            "ru": "Раздел: Аккорды",
            "en": "Section: Chords",
        },
        "bodies": {
            "ru": "Текст раздела «Раздел: Аккорды» будет добавлен позже.",
            "en": "Chords Section text will be added soon.",
        },
    },
    {
        "id": "section_tuner",
        "icon": "tune-vertical",
        "avatar": "studio_avatar_6",
        "titles": {
            "ru": "Раздел: Тюнер",
            "en": "Section: Tuner",
        },
        "bodies": {
            "ru": "Текст раздела «Раздел: Тюнер» будет добавлен позже.",
            "en": "Tuner Section text will be added soon.",
        },
    },
    {
        "id": "section_metronome",
        "icon": "metronome",
        "avatar": "studio_avatar_7",
        "titles": {
            "ru": "Раздел: Метроном",
            "en": "Section: Metronome",
        },
        "bodies": {
            "ru": "Текст раздела «Раздел: Метроном» будет добавлен позже.",
            "en": "Metronome Section text will be added soon.",
        },
    },
    {
        "id": "section_favorites",
        "icon": "star-outline",
        "avatar": "studio_avatar_8",
        "titles": {
            "ru": "Раздел: Избранное",
            "en": "Section: Favorites",
        },
        "bodies": {
            "ru": "Текст раздела «Раздел: Избранное» будет добавлен позже.",
            "en": "Favorites Section text will be added soon.",
        },
    },
    {
        "id": "section_search",
        "icon": "magnify",
        "avatar": "studio_avatar_1",
        "titles": {
            "ru": "Раздел: Общий поиск",
            "en": "Section: Global Search",
        },
        "bodies": {
            "ru": "Текст раздела «Раздел: Общий поиск» будет добавлен позже.",
            "en": "Global Search Section text will be added soon.",
        },
    },
    {
        "id": "section_dictionary",
        "icon": "book-open-variant",
        "avatar": "studio_avatar_2",
        "titles": {
            "ru": "Раздел: Словарь",
            "en": "Section: Dictionary",
        },
        "bodies": {
            "ru": "Текст раздела «Раздел: Словарь» будет добавлен позже.",
            "en": "Dictionary Section text will be added soon.",
        },
    },
    {
        "id": "song_menu",
        "icon": "playlist-music-outline",
        "avatar": "studio_avatar_3",
        "titles": {
            "ru": "Меню песни",
            "en": "Song Menu",
        },
        "bodies": {
            "ru": "Текст раздела «Меню песни» будет добавлен позже.",
            "en": "Song Menu text will be added soon.",
        },
    },
    {
        "id": "term_menu",
        "icon": "book-information-variant",
        "avatar": "studio_avatar_4",
        "titles": {
            "ru": "Меню термина",
            "en": "Term Menu",
        },
        "bodies": {
            "ru": "Текст раздела «Меню термина» будет добавлен позже.",
            "en": "Term Menu text will be added soon.",
        },
    },
    {
        "id": "subscriptions",
        "icon": "crown-outline",
        "avatar": "studio_avatar_5",
        "titles": {
            "ru": "Подписка и тарифы",
            "en": "Subscriptions & Plans",
        },
        "bodies": {
            "ru": "Текст раздела «Подписка и тарифы» будет добавлен позже.",
            "en": "Subscriptions & Plans text will be added soon.",
        },
    },
    {
        "id": "promo_codes",
        "icon": "ticket-percent-outline",
        "avatar": "studio_avatar_6",
        "titles": {
            "ru": "Промокоды",
            "en": "Promo Codes",
        },
        "bodies": {
            "ru": "Текст раздела «Промокоды» будет добавлен позже.",
            "en": "Promo Codes text will be added soon.",
        },
    },
    {
        "id": "extra_menu",
        "icon": "dots-horizontal-circle-outline",
        "avatar": "studio_avatar_7",
        "titles": {
            "ru": "Дополнительно: меню",
            "en": "Extra Menu",
        },
        "bodies": {
            "ru": "Текст раздела «Дополнительно: меню» будет добавлен позже.",
            "en": "Extra Menu text will be added soon.",
        },
    },
    {
        "id": "feedback",
        "icon": "message-text-outline",
        "avatar": "studio_avatar_8",
        "titles": {
            "ru": "Обратная связь",
            "en": "Feedback",
        },
        "bodies": {
            "ru": "Текст раздела «Обратная связь» будет добавлен позже.",
            "en": "Feedback text will be added soon.",
        },
    },
]


def get_help_sections(lang_code="ru"):
    """Возвращает список разделов с локализованными заголовками и текстами."""
    lang = (lang_code or "ru").lower()
    result = []
    for item in HELP_SECTIONS:
        titles = item.get("titles", {})
        bodies = item.get("bodies", {})
        title = titles.get(lang) or titles.get("ru") or titles.get("en") or item["id"]
        body = bodies.get(lang) or bodies.get("ru") or bodies.get("en") or ""
        result.append({
            "id": item["id"],
            "icon": item.get("icon", "help-circle-outline"),
            "avatar": item.get("avatar", "studio_avatar_1"),
            "title": title,
            "body": body,
        })
    return result
