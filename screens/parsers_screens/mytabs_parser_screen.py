# screens/parsers_screens/mytabs_parser_screen.py
"""
Экран управления парсером MyTabs в едином студийном рэковом стиле GuitarFans.
"""
import re

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel

from api import parser_client
from api.client import api
from config.layout_config import layout_config
from config.logger_config import screen_logger
from parser_utils.parser_widget import (
    ParserLetterRangeSelector,
    ParserTripleRackPanel,
    StudioParserInput,
    StudioParserPad,
    StudioParserStatsRow,
    StudioRecentSongCard,
    get_parser_palette,
)
from state.settings_state import settings_state
from utils.notifications import notify
from .base_parser_screen import BaseParserScreen

logger = screen_logger('MyTabsParserScreen')

MYTABS_LETTERS = [
    '0-9', 'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M',
    'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z',
    'А', 'Б', 'В', 'Г', 'Д', 'Е', 'Ё', 'Ж', 'З', 'И', 'Й', 'К', 'Л', 'М',
    'Н', 'О', 'П', 'Р', 'С', 'Т', 'У', 'Ф', 'Х', 'Ц', 'Ч', 'Ш', 'Щ',
    'Ы', 'Э', 'Ю', 'Я',
]

LETTER_TO_PAGE_MYTABS = {letter: idx for idx, letter in enumerate(MYTABS_LETTERS)}


class MyTabsParserScreen(BaseParserScreen):
    """Экран управления парсером MyTabs."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = 'mytabs_parser'
        self.update_event = None
        self.is_on_screen = False
        self.last_song = None

        self.triple_panel = None
        self.subdomain_field = None
        self.letter_range = None
        self.start_btn = None
        self.stop_btn = None
        self.stats_box = None
        self.recent_card = None
        self.status_label = None

        self.init_ui()
        logger.info('Экран MyTabs парсера создан в студийном дизайне')

    def init_ui(self):
        pad_val = layout_config.get_content_padding()
        side_pad = pad_val[0] if isinstance(pad_val, (list, tuple)) else pad_val

        content = MDBoxLayout(
            orientation='vertical',
            spacing=dp(10),
            size_hint_y=None,
            adaptive_height=True,
            padding=[side_pad, dp(8), side_pad, dp(12)],
        )

        # Объединённая тройная рэковая стойка:
        # 1) Настройки (поддомен + диапазон букв)
        # 2) Триггер-пэды управления (Play / Stop)
        # 3) LED-табло статистики (ВСЕГО | НОВЫЕ | ПОВТОР | ОШИБКИ)
        self.triple_panel = ParserTripleRackPanel()

        # Ниша 1: настройки
        sec1 = MDBoxLayout(
            orientation='vertical',
            size_hint=(1, None),
            height=dp(138),
            padding=[dp(4), dp(6), dp(4), dp(6)],
            spacing=dp(6),
        )
        self.subdomain_field = StudioParserInput(
            hint_text="Поддомен (mytabs)",
            text="mytabs",
            icon_name="web",
        )
        self.letter_range = ParserLetterRangeSelector(letters=MYTABS_LETTERS)
        sec1.add_widget(self.subdomain_field)
        sec1.add_widget(self.letter_range)
        self.triple_panel.add_widget(sec1)

        # Ниша 2: два аппаратных триггер-пэда Play / Stop
        sec2 = MDBoxLayout(
            orientation='horizontal',
            size_hint=(1, None),
            height=dp(66),
            padding=[dp(4), dp(4), dp(4), dp(4)],
            spacing=dp(12),
        )
        self.start_btn = StudioParserPad(
            role="start",
            on_release=self.start_parser,
        )
        self.stop_btn = StudioParserPad(
            role="stop",
            on_release=self.stop_parser,
            disabled=True,
        )
        sec2.add_widget(self.start_btn)
        sec2.add_widget(self.stop_btn)
        self.triple_panel.add_widget(sec2)

        # Ниша 3: единое LED-окно статистики
        self.stats_box = StudioParserStatsRow()
        self.triple_panel.add_widget(self.stats_box)

        content.add_widget(self.triple_panel)

        # 4. Кликабельная карточка последней загруженной песни
        self.recent_card = StudioRecentSongCard(on_click=self._on_recent_song_click)
        self.recent_card.opacity = 0
        self.recent_card.height = 0
        content.add_widget(self.recent_card)

        # 5. Строка статуса
        self.status_label = MDLabel(
            text="Готов к работе",
            halign="center",
            valign="middle",
            size_hint_y=None,
            height=dp(26),
            font_size=sp(12.5),
            bold=True,
            theme_text_color="Custom",
        )
        content.add_widget(self.status_label)

        self.build_ui(content, scroll=True)
        self.update_theme_colors()

    def update_theme_colors(self):
        pal = get_parser_palette(settings_state.theme)
        if self.triple_panel:
            self.triple_panel.update_theme_colors()
        if self.subdomain_field:
            self.subdomain_field.update_theme_colors()
        if self.letter_range:
            self.letter_range.update_theme_colors()
        if self.start_btn:
            self.start_btn.update_theme_colors()
        if self.stop_btn:
            self.stop_btn.update_theme_colors()
        if self.stats_box:
            self.stats_box.update_theme_colors()
        if self.recent_card:
            self.recent_card.update_theme_colors()
        if self.status_label:
            self.status_label.text_color = pal["text_secondary"]

    def _get_page_from_letter(self, letter):
        return LETTER_TO_PAGE_MYTABS.get(letter, 0)

    def _is_real_song(self, filename, status):
        if status not in ('new', 'duplicate', 'error'):
            return False
        if not filename:
            return False
        service_patterns = (
            'Буква:', 'Группа:', 'Цифра:', 'Обработка',
            'Найдено', 'Запуск', 'Завершение', 'Получение',
            'Поиск файлов', 'Удаление файлов', 'Список скачанных',
        )
        filename_lower = filename.lower()
        for pattern in service_patterns:
            if pattern.lower() in filename_lower:
                return False
        if (' - ' in filename or filename.endswith('.txt')) and len(filename) > 5:
            return True
        return False

    def start_auto_update(self):
        if not self.is_on_screen:
            return
        if self.update_event:
            self.update_event.cancel()
        self.update_event = Clock.schedule_interval(self._check_status_loop, 2)

    def stop_auto_update(self):
        if self.update_event:
            self.update_event.cancel()
            self.update_event = None

    def _check_status_loop(self, dt):
        if not self.is_on_screen:
            return
        self._fetch_status()

    def _fetch_status(self):
        try:
            result = parser_client.get_mytabs_parser_status_sync()
            if result and result.get('success'):
                data = result.get('data', result)
                is_running = data.get('is_running', False)
                is_paused = data.get('is_paused', False)
                pal = get_parser_palette(settings_state.theme)

                if is_running and not is_paused:
                    self.start_btn.disabled = True
                    self.stop_btn.disabled = False
                    self.status_label.text = "ПАРСЕР АКТИВЕН"
                    self.status_label.text_color = pal["accent"]
                elif is_running and is_paused:
                    self.start_btn.disabled = True
                    self.stop_btn.disabled = False
                    self.status_label.text = "ПАРСЕР НА ПАУЗЕ"
                    self.status_label.text_color = [0.96, 0.68, 0.16, 1]
                else:
                    self.start_btn.disabled = False
                    self.stop_btn.disabled = True
                    self.status_label.text = "ПАРСЕР ОСТАНОВЛЕН"
                    self.status_label.text_color = pal["text_secondary"]

                stats = data.get('stats', {})
                self.stats_box.update_stats(
                    total=stats.get('total_songs', 0),
                    new=stats.get('new_songs', 0),
                    dup=stats.get('duplicates', 0),
                    err=stats.get('errors', 0),
                )

                last_song = data.get('last_song', {})
                filename = last_song.get('filename', '') if last_song else ''
                status = last_song.get('status', 'unknown') if last_song else 'unknown'

                if last_song and self._is_real_song(filename, status):
                    self.recent_card.opacity = 1
                    self.recent_card.height = dp(64)
                    song_key = (
                        last_song.get('song_id'),
                        filename,
                        status,
                    )
                    if self.last_song != song_key:
                        self.last_song = song_key
                        self.recent_card.update_song(last_song)
                elif self.recent_card.height != 0:
                    self.recent_card.opacity = 0
                    self.recent_card.height = 0
                    self.last_song = None
        except Exception as e:
            logger.debug(f"Error in _fetch_status: {e}")

    def _on_recent_song_click(self, song_data):
        if not song_data:
            return

        raw_name = song_data.get("filename", "").replace(".txt", "")
        clean_name = re.sub(r"\s*\(подбор\d+\)\s*$", "", raw_name, flags=re.IGNORECASE).strip()
        if " - " in clean_name:
            artist, title = [p.strip() for p in clean_name.split(" - ", 1)]
        else:
            artist, title = "", clean_name

        song_id = song_data.get("song_id")
        if not song_id and clean_name:
            res = api.search_songs_sync(clean_name, limit=10)
            results = res.get("results", []) if isinstance(res, dict) else []
            for r in results:
                if r.get("artist", "").lower() == artist.lower() and r.get("title", "").lower() == title.lower():
                    song_id = r.get("song_id")
                    break
            if not song_id and results:
                song_id = results[0].get("song_id")

        if not song_id:
            if song_data.get("status") == "error":
                notify.warning("Песня загрузилась с ошибкой и отсутствует в базе")
            else:
                notify.warning("Песня пока не найдена в базе")
            return

        if self.manager and self.manager.has_screen("parser_song_detail"):
            scr = self.manager.get_screen("parser_song_detail")
            scr.set_return_screen(self.name)
            if hasattr(scr, "prepare_clean_screen"):
                scr.prepare_clean_screen(song_id, artist, title)
            scr.set_song(song_id, artist, title)
            self.manager.current = "parser_song_detail"

    def start_parser(self, *args):
        try:
            start_letter = self.letter_range.get_start_letter()
            end_letter = self.letter_range.get_end_letter()
            start_page = self._get_page_from_letter(start_letter)
            end_page = self._get_page_from_letter(end_letter)
            subdomain = self.subdomain_field.text.strip()

            if not subdomain:
                notify.error("Введите поддомен (mytabs)")
                return

            result = parser_client.start_mytabs_parser_sync(start_page, end_page, subdomain)
            if result and result.get('success'):
                notify.success(f"Парсер MyTabs запущен (буквы {start_letter} — {end_letter})")
                self.last_song = None
                self.recent_card.opacity = 0
                self.recent_card.height = 0
                self._fetch_status()
            else:
                msg = result.get('message', 'Ошибка') if result else 'Ошибка соединения'
                notify.error(f"Ошибка: {msg}")
        except Exception as e:
            logger.error(f"Ошибка: {e}")
            notify.error(f"Ошибка: {e}")

    def stop_parser(self, *args):
        try:
            result = parser_client.stop_mytabs_parser_sync()
            if result and result.get('success'):
                notify.info("Парсер MyTabs остановлен")
                self._fetch_status()
        except Exception as e:
            logger.error(f"Ошибка: {e}")
            notify.error(f"Ошибка: {e}")

    def on_enter(self):
        super().on_enter()
        self.is_on_screen = True
        self.update_theme_colors()
        self.start_auto_update()

    def on_leave(self):
        self.is_on_screen = False
        self.stop_auto_update()
        return super().on_leave()