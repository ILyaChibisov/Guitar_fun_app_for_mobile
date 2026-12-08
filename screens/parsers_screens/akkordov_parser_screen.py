# screens/parsers_screens/akkordov_parser_screen.py
"""
Экран управления парсером Akkordov.Net в едином студийном рэковом стиле GuitarFans.
"""
import re

from kivy.clock import Clock
from kivy.graphics import Color, Line, RoundedRectangle
from kivy.metrics import dp, sp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.scrollview import MDScrollView

from api import parser_client
from api.client import api
from config.layout_config import layout_config
from config.logger_config import screen_logger
from parser_utils.parser_widget import (
    ParserLetterRangeSelector,
    ParserTripleRackPanel,
    StudioParserPad,
    StudioParserStatsRow,
    StudioRecentSongCard,
    get_parser_palette,
)
from state.settings_state import settings_state
from utils.notifications import notify
from .base_parser_screen import BaseParserScreen

logger = screen_logger('AkkordovParserScreen')

# Точное соответствие индексам /letter/0 .. /letter/55 на akkordov.net
INDEX_TO_LETTER = {
    0: "А", 1: "Б", 2: "В", 3: "Г", 4: "Д", 5: "Е", 6: "Ж", 7: "З",
    8: "И", 9: "К", 10: "Л", 11: "М", 12: "Н", 13: "О", 14: "П", 15: "Р",
    16: "С", 17: "Т", 18: "У", 19: "Ф", 20: "Х", 21: "Ц", 22: "Ч", 23: "Ш",
    24: "Щ", 25: "Э", 26: "Ю", 27: "Я", 28: "#", 29: "0/9",
    30: "A", 31: "B", 32: "C", 33: "D", 34: "E", 35: "F", 36: "G", 37: "H",
    38: "I", 39: "J", 40: "K", 41: "L", 42: "M", 43: "N", 44: "O", 45: "P",
    46: "Q", 47: "R", 48: "S", 49: "T", 50: "U", 51: "V", 52: "W", 53: "X",
    54: "Y", 55: "Z",
}
LETTER_TO_INDEX = {v: k for k, v in INDEX_TO_LETTER.items()}
ALL_LETTERS = [INDEX_TO_LETTER[i] for i in range(56)]


class TestSongResultCard(MDBoxLayout):
    """Прокручиваемая карточка с чистым контентом тестовой песни или текстом ошибки"""

    def __init__(self, **kwargs):
        super().__init__(
            orientation='vertical',
            size_hint=(1, 1),
            padding=[dp(12), dp(10), dp(12), dp(10)],
            **kwargs,
        )
        with self.canvas.before:
            self._bg_col = Color(0.05, 0.08, 0.07, 0.96)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(14)])
            self._bd_col = Color(0.18, 0.92, 0.40, 0.75)
            self._bd_line = Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, dp(14)),
                width=dp(1.2),
            )

        self.bind(pos=self._sync_canvas, size=self._sync_canvas)

        self.scroll = MDScrollView(
            size_hint=(1, 1),
            do_scroll_x=False,
            bar_color=[0.55, 0.65, 0.60, 0.45],
            bar_width=dp(3),
        )
        self.body_label = MDLabel(
            text="",
            font_size=sp(12.5),
            theme_text_color="Custom",
            size_hint_y=None,
            adaptive_height=True,
        )
        self.scroll.add_widget(self.body_label)
        self.add_widget(self.scroll)
        self.update_theme_colors()

    def _sync_canvas(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._bd_line.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(14))

    def update_theme_colors(self):
        pal = get_parser_palette(settings_state.theme)
        self._bg_col.rgba = pal["well_bg"]
        self.body_label.text_color = pal["text_primary"]

    def show_song(self, data: dict):
        pal = get_parser_palette(settings_state.theme)
        self._bg_col.rgba = pal["well_bg"]
        self._bd_col.rgba = pal["accent"]
        self.body_label.text_color = pal["text_primary"]
        self.body_label.text = data.get("content", "")
        self.scroll.scroll_y = 1.0

    def show_error(self, data: dict):
        pal = get_parser_palette(settings_state.theme)
        err_col = [0.95, 0.34, 0.36, 1.0]
        self._bg_col.rgba = pal["well_bg"]
        self._bd_col.rgba = err_col

        err_type = str(data.get("error_type", "error")).upper()
        page = data.get("page", "?")
        url = data.get("url", "—")
        details = data.get("error", "Неизвестная ошибка парсинга")

        text = f"Ошибка ({err_type}) • Буква #{page}\nURL: {url}\n\n{details}"
        extra_content = data.get("content", "")
        if extra_content:
            text = f"{text}\n\n{extra_content}"

        self.body_label.text_color = (
            [0.98, 0.65, 0.65, 1.0] if settings_state.theme != "light" else [0.68, 0.14, 0.16, 1.0]
        )
        self.body_label.text = text
        self.scroll.scroll_y = 1.0


class AkkordovParserScreen(BaseParserScreen):
    """Экран управления парсером Akkordov.Net."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = 'akkordov_parser'
        self.update_event = None
        self.is_on_screen = False
        self.last_song = None
        self._is_testing = False
        self._test_status_mode = None

        self.triple_panel = None
        self.letter_range = None
        self.start_btn = None
        self.stop_btn = None
        self.test_btn = None
        self.reset_btn = None
        self.stats_box = None
        self.recent_card = None
        self.status_label = None
        self.result_container = None
        self.test_card = None

        self.init_ui()
        logger.info('Экран парсера Akkordov.Net создан в студийном дизайне')

    def init_ui(self):
        pad_val = layout_config.get_content_padding()
        side_pad = pad_val[0] if isinstance(pad_val, (list, tuple)) else pad_val

        content = MDBoxLayout(
            orientation='vertical',
            spacing=dp(8),
            size_hint=(1, 1),
            padding=[side_pad, dp(8), side_pad, dp(10)],
        )

        self.triple_panel = ParserTripleRackPanel()

        sec1 = MDBoxLayout(
            orientation='vertical',
            size_hint=(1, None),
            height=dp(96),
            padding=[dp(4), dp(6), dp(4), dp(6)],
            spacing=dp(6),
        )
        self.letter_range = ParserLetterRangeSelector(letters=ALL_LETTERS)
        sec1.add_widget(self.letter_range)
        self.triple_panel.add_widget(sec1)

        sec2 = MDBoxLayout(
            orientation='horizontal',
            size_hint=(1, None),
            height=dp(66),
            padding=[dp(4), dp(4), dp(4), dp(4)],
            spacing=dp(6),
        )
        self.start_btn = StudioParserPad(role="start", on_release=self.start_parser)
        self.stop_btn = StudioParserPad(role="stop", on_release=self.stop_parser, disabled=True)
        self.test_btn = StudioParserPad(role="test", on_release=self.test_parser)
        self.reset_btn = StudioParserPad(role="reset", on_release=self.reset_parser)
        sec2.add_widget(self.start_btn)
        sec2.add_widget(self.stop_btn)
        sec2.add_widget(self.test_btn)
        sec2.add_widget(self.reset_btn)
        self.triple_panel.add_widget(sec2)

        self.stats_box = StudioParserStatsRow()
        self.triple_panel.add_widget(self.stats_box)

        content.add_widget(self.triple_panel)

        self.recent_card = StudioRecentSongCard(on_click=self._on_recent_song_click)
        self.recent_card.opacity = 0
        self.recent_card.height = 0
        content.add_widget(self.recent_card)

        self.status_label = MDLabel(
            text="Готов к работе",
            halign="center",
            valign="middle",
            size_hint_y=None,
            height=dp(22),
            font_size=sp(12.5),
            bold=True,
            theme_text_color="Custom",
        )
        content.add_widget(self.status_label)

        self.result_container = MDBoxLayout(orientation='vertical', size_hint=(1, 1))
        content.add_widget(self.result_container)

        self.build_ui(content, scroll=False)
        self.update_theme_colors()

    def _hide_test_card(self):
        self._test_status_mode = None
        if self.test_card is not None:
            self.result_container.clear_widgets()
            self.test_card = None

    def _show_test_card(self) -> TestSongResultCard:
        if self.test_card is None:
            self.test_card = TestSongResultCard()
            self.result_container.add_widget(self.test_card)
        return self.test_card

    def update_theme_colors(self):
        pal = get_parser_palette(settings_state.theme)
        if self.triple_panel:
            self.triple_panel.update_theme_colors()
        if self.letter_range:
            self.letter_range.update_theme_colors()
        if self.start_btn:
            self.start_btn.update_theme_colors()
        if self.stop_btn:
            self.stop_btn.update_theme_colors()
        if self.test_btn:
            self.test_btn.update_theme_colors()
        if self.reset_btn:
            self.reset_btn.update_theme_colors()
        if self.stats_box:
            self.stats_box.update_theme_colors()
        if self.recent_card:
            self.recent_card.update_theme_colors()
        if self.test_card:
            self.test_card.update_theme_colors()
        if self.status_label:
            if self._test_status_mode == "passed":
                self.status_label.text_color = pal["accent"]
            elif self._test_status_mode == "failed":
                self.status_label.text_color = [0.95, 0.34, 0.36, 1.0]
            else:
                self.status_label.text_color = pal["text_secondary"]

    def _get_index_from_letter(self, letter: str) -> int:
        return LETTER_TO_INDEX.get(letter, 0)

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
            result = parser_client.get_akkordov_parser_status_sync()
            if result and result.get('success'):
                data = result.get('data', result)
                is_running = data.get('is_running', False)
                pal = get_parser_palette(settings_state.theme)

                if is_running:
                    self._test_status_mode = None
                    self.start_btn.disabled = True
                    self.stop_btn.disabled = False
                    self.test_btn.disabled = True
                    self.reset_btn.disabled = True
                    self.status_label.text = "ПАРСЕР АКТИВЕН"
                    self.status_label.text_color = pal["accent"]
                else:
                    self.start_btn.disabled = self._is_testing
                    self.stop_btn.disabled = True
                    self.test_btn.disabled = self._is_testing
                    self.reset_btn.disabled = self._is_testing
                    if self._is_testing:
                        self.status_label.text = "ТЕСТОВЫЙ ПАРСИНГ..."
                        self.status_label.text_color = [0.24, 0.72, 0.98, 1.0]
                    elif self._test_status_mode == "passed":
                        self.status_label.text = "ТЕСТ ПРОЙДЕН"
                        self.status_label.text_color = pal["accent"]
                    elif self._test_status_mode == "failed":
                        self.status_label.text = "ТЕСТ НЕ ПРОЙДЕН"
                        self.status_label.text_color = [0.95, 0.34, 0.36, 1.0]
                    else:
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
                if last_song and last_song.get('filename') and self.test_card is None:
                    self.recent_card.opacity = 1
                    self.recent_card.height = dp(60)
                    song_key = (
                        last_song.get('song_id'),
                        last_song.get('filename'),
                        last_song.get('status'),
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
        self._hide_test_card()
        try:
            start_letter = self.letter_range.get_start_letter()
            end_letter = self.letter_range.get_end_letter()
            start_idx = self._get_index_from_letter(start_letter)
            end_idx = self._get_index_from_letter(end_letter)
            result = parser_client.start_akkordov_parser_sync(start_idx, end_idx)
            if result and result.get('success'):
                notify.success(f"Парсер Akkordov.Net запущен ({start_letter} — {end_letter})")
                self.last_song = None
                self.recent_card.opacity = 0
                self.recent_card.height = 0
                self._fetch_status()
            else:
                msg = result.get('message', 'Ошибка') if result else 'Ошибка соединения'
                notify.error(f"Ошибка: {msg}")
        except Exception as e:
            logger.error(f"Ошибка запуска Akkordov: {e}")
            notify.error(f"Ошибка: {e}")

    def stop_parser(self, *args):
        self._hide_test_card()
        try:
            result = parser_client.stop_akkordov_parser_sync()
            if result and result.get('success'):
                notify.info("Парсер Akkordov.Net остановлен")
                self._fetch_status()
        except Exception as e:
            logger.error(f"Ошибка остановки Akkordov: {e}")
            notify.error(f"Ошибка: {e}")

    def test_parser(self, *args):
        import threading

        self._hide_test_card()
        self.recent_card.opacity = 0
        self.recent_card.height = 0

        start_letter = self.letter_range.get_start_letter()
        end_letter = self.letter_range.get_end_letter()
        start_idx = self._get_index_from_letter(start_letter)
        end_idx = self._get_index_from_letter(end_letter)

        self._is_testing = True
        self.test_btn.disabled = True
        self.test_btn.set_label_text("...")
        self.start_btn.disabled = True
        self.reset_btn.disabled = True
        pal = get_parser_palette(settings_state.theme)
        self.status_label.text = "ТЕСТОВЫЙ ПАРСИНГ..."
        self.status_label.text_color = [0.24, 0.72, 0.98, 1.0]

        def _finish_test_ui(passed: bool):
            self._is_testing = False
            self._test_status_mode = "passed" if passed else "failed"
            self.test_btn.disabled = False
            self.test_btn.set_label_text("ТЕСТ")
            self.start_btn.disabled = False
            self.reset_btn.disabled = False
            if passed:
                self.status_label.text = "ТЕСТ ПРОЙДЕН"
                self.status_label.text_color = pal["accent"]
            else:
                self.status_label.text = "ТЕСТ НЕ ПРОЙДЕН"
                self.status_label.text_color = [0.95, 0.34, 0.36, 1.0]

        def _worker():
            result = parser_client.test_akkordov_parser_sync(
                start_page=start_idx,
                end_page=end_idx,
            )

            def _apply_result(dt):
                card = self._show_test_card()
                if isinstance(result, dict) and result.get("success"):
                    _finish_test_ui(True)
                    card.show_song(result)
                else:
                    _finish_test_ui(False)
                    if isinstance(result, dict):
                        if "error" not in result and "detail" in result:
                            err_payload = {
                                "error_type": "server_error",
                                "page": start_idx,
                                "error": str(result["detail"]),
                            }
                        else:
                            err_payload = result
                    else:
                        err_payload = {
                            "error_type": "client_error",
                            "page": start_idx,
                            "error": str(result) if result else "Пустой ответ сервера",
                        }
                    card.show_error(err_payload)

            Clock.schedule_once(_apply_result, 0)

        threading.Thread(target=_worker, daemon=True).start()

    def reset_parser(self, *args):
        self._hide_test_card()
        self.last_song = None
        self.recent_card.opacity = 0
        self.recent_card.height = 0
        try:
            result = parser_client.reset_akkordov_parser_sync()
            if result and result.get('success'):
                self.stats_box.update_stats(total=0, new=0, dup=0, err=0)
                notify.info("Статистика и состояние парсера Akkordov.Net сброшены")
                self._fetch_status()
            else:
                msg = result.get('message') or result.get('error') or 'Не удалось сбросить'
                notify.warning(msg)
        except Exception as e:
            logger.error(f"Ошибка сброса Akkordov: {e}")
            notify.error(f"Ошибка: {e}")

    def on_enter(self):
        super().on_enter()
        self.is_on_screen = True
        self.update_theme_colors()
        self.start_auto_update()

    def on_leave(self):
        self.is_on_screen = False
        self._hide_test_card()
        self.stop_auto_update()
        return super().on_leave()