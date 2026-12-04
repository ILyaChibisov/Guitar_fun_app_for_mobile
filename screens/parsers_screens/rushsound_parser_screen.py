# screens/parsers_screens/rushsound_parser_screen.py
"""
Экран управления парсером Rush-Sound.ru в едином студийном рэковом стиле GuitarFans.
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
    StudioParserPad,
    StudioParserStatsRow,
    StudioRecentSongCard,
    TestSongResultCard,
    get_parser_palette,
)
from state.settings_state import settings_state
from utils.notifications import notify
from .base_parser_screen import BaseParserScreen

logger = screen_logger('RushSoundParserScreen')

RUSH_SOUND_LETTERS = [str(i) for i in range(56)]
LETTER_TO_INDEX = {letter: idx for idx, letter in enumerate(RUSH_SOUND_LETTERS)}


class RushSoundParserScreen(BaseParserScreen):
    """Экран управления парсером RUSH-SOUND.RU."""

    def __init__(self, **kwargs):
        kwargs.setdefault("name", "rushsound_parser")
        super().__init__(**kwargs)
        self.update_event = None
        self.is_on_screen = False
        self.last_song = None
        self._is_testing = False
        self._test_status_mode = None  # None | 'passed' | 'failed'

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
        logger.info('Экран RushSound парсера создан в студийном дизайне')

    def init_ui(self):
        pad_val = layout_config.get_content_padding()
        side_pad = pad_val[0] if isinstance(pad_val, (list, tuple)) else pad_val

        content = MDBoxLayout(
            orientation='vertical',
            spacing=dp(8),
            size_hint=(1, 1),
            padding=[side_pad, dp(8), side_pad, dp(10)],
        )

        # Объединённая рэковая стойка:
        # 1) Выбор интервала цифр (0 — 55)
        # 2) 4 триггер-пэда управления (Play / Stop / Тест / Сброс)
        # 3) LED-табло статистики (ВСЕГО | НОВЫЕ | ПОВТОР | ОШИБКИ)
        self.triple_panel = ParserTripleRackPanel()

        # Ниша 1: лента цифр 0 — 55
        sec1 = MDBoxLayout(
            orientation='vertical',
            size_hint=(1, None),
            height=dp(138),
            padding=[dp(4), dp(22), dp(4), dp(22)],
        )
        self.letter_range = ParserLetterRangeSelector(letters=RUSH_SOUND_LETTERS)
        sec1.add_widget(self.letter_range)
        self.triple_panel.add_widget(sec1)

        # Ниша 2: 4 аппаратных триггер-пэда в ряд (Play / Stop / Тест / Сброс)
        sec2 = MDBoxLayout(
            orientation='horizontal',
            size_hint=(1, None),
            height=dp(66),
            padding=[dp(4), dp(4), dp(4), dp(4)],
            spacing=dp(6),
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
        self.test_btn = StudioParserPad(
            role="test",
            on_release=self.test_parser,
        )
        self.reset_btn = StudioParserPad(
            role="reset",
            on_release=self.reset_parser,
        )
        sec2.add_widget(self.start_btn)
        sec2.add_widget(self.stop_btn)
        sec2.add_widget(self.test_btn)
        sec2.add_widget(self.reset_btn)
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
            text="ПАРСЕР ОСТАНОВЛЕН",
            halign="center",
            valign="middle",
            size_hint_y=None,
            height=dp(22),
            font_size=sp(12.5),
            bold=True,
            theme_text_color="Custom",
        )
        content.add_widget(self.status_label)

        # 6. Контейнер под карточкой парсера — растягивается до самого BottomNav с отступом снизу
        self.result_container = MDBoxLayout(
            orientation='vertical',
            size_hint=(1, 1),
        )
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

    def _get_page_from_letter(self, letter):
        return LETTER_TO_INDEX.get(letter, 0)

    def _is_real_song(self, filename, status):
        if status not in ('new', 'loaded', 'duplicate', 'error'):
            return False
        if not filename:
            return False
        service_patterns = [
            'Цифра:', 'Обработка', 'Найдено', 'Запуск',
            'Завершение', 'Получение', 'Поиск файлов', 'Удаление файлов'
        ]
        filename_lower = filename.lower()
        for pattern in service_patterns:
            if pattern.lower() in filename_lower:
                return False
        if ' - ' in filename or filename.endswith('.txt'):
            return len(filename) > 5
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
            result = parser_client.get_rushsound_parser_status_sync()
            if isinstance(result, dict):
                data = result.get('data', result)
                is_running = bool(data.get('is_running', False))
                current_letter = data.get('current_letter', 0)
                current_letter_name = (
                    RUSH_SOUND_LETTERS[current_letter]
                    if 0 <= current_letter < len(RUSH_SOUND_LETTERS)
                    else '?'
                )
                pal = get_parser_palette(settings_state.theme)

                if is_running:
                    self._test_status_mode = None
                    self.start_btn.disabled = True
                    self.stop_btn.disabled = False
                    self.test_btn.disabled = True
                    self.reset_btn.disabled = True
                    self.status_label.text = f"ПАРСЕР АКТИВЕН • ИНТЕРВАЛ {current_letter_name}"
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
                        self.status_label.text = data.get("status_message") or "ПАРСЕР ОСТАНОВЛЕН"
                        self.status_label.text_color = pal["text_secondary"]

                stats = data.get('stats') or {}
                self.stats_box.update_stats(
                    total=stats.get('total_songs', stats.get('total', 0)),
                    new=stats.get('new_songs', stats.get('loaded', 0)),
                    dup=stats.get('duplicates', 0),
                    err=stats.get('errors', 0),
                )

                last_song = data.get('last_song')
                song_name = (
                    (last_song.get('filename') or last_song.get('title'))
                    if isinstance(last_song, dict)
                    else None
                )
                raw_status = last_song.get('status', 'unknown') if isinstance(last_song, dict) else 'unknown'
                if song_name and self._is_real_song(song_name, raw_status) and self.test_card is None:
                    badge_status = 'new' if raw_status == 'loaded' else raw_status
                    self.recent_card.opacity = 1
                    self.recent_card.height = dp(64)
                    song_key = (
                        last_song.get('song_id'),
                        song_name,
                        badge_status,
                    )
                    if self.last_song != song_key:
                        self.last_song = song_key
                        self.recent_card.update_song({
                            'filename': song_name,
                            'status': badge_status,
                            'song_id': last_song.get('song_id'),
                            'url': last_song.get('url'),
                        })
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
        clean_name = re.sub(r"\sподбор\d+\s$", "", raw_name, flags=re.IGNORECASE).strip()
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
            start_page = self._get_page_from_letter(start_letter)
            end_page = self._get_page_from_letter(end_letter)
            if start_page > end_page:
                notify.error("Начальная цифра не может быть позже конечной")
                return
            result = parser_client.start_rushsound_parser_sync(start_page, end_page)
            if isinstance(result, dict) and result.get('success', result.get('started', False)):
                notify.success(f"Парсер RushSound запущен (цифры {start_letter} — {end_letter})")
                self.last_song = None
                self.recent_card.opacity = 0
                self.recent_card.height = 0
                self._fetch_status()
            else:
                msg = result.get('message', 'Ошибка') if isinstance(result, dict) else 'Ошибка соединения'
                notify.error(f"Ошибка: {msg}")
        except Exception as e:
            logger.error(f"Ошибка запуска RushSound: {e}")
            notify.error(f"Ошибка: {e}")

    def stop_parser(self, *args):
        self._hide_test_card()
        try:
            result = parser_client.stop_rushsound_parser_sync()
            if isinstance(result, dict) and result.get('success', result.get('stopped', False)):
                notify.info("Парсер RushSound остановлен")
                self._fetch_status()
        except Exception as e:
            logger.error(f"Ошибка остановки RushSound: {e}")
            notify.error(f"Ошибка: {e}")

    def test_parser(self, *args):
        self._hide_test_card()
        self.recent_card.opacity = 0
        self.recent_card.height = 0
        start_letter = self.letter_range.get_start_letter()
        end_letter = self.letter_range.get_end_letter()
        start_page = self._get_page_from_letter(start_letter)
        end_page = self._get_page_from_letter(end_letter)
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

        def _on_ok(result):
            card = self._show_test_card()
            if isinstance(result, dict) and result.get("success"):
                _finish_test_ui(True)
                card.show_song(result)
            else:
                _finish_test_ui(False)
                err_payload = (
                    result
                    if isinstance(result, dict)
                    else {"error": str(result), "url": "https://rush-sound.ru"}
                )
                card.show_error(err_payload)

        def _on_fail(req, err):
            _finish_test_ui(False)
            card = self._show_test_card()
            card.show_error({
                "error_type": "api_unreachable",
                "page": start_page,
                "url": "https://rush-sound.ru",
                "error": f"Сервер API недоступен или вернул ошибку: {err}",
            })

        if hasattr(parser_client, "test_rushsound_parser"):
            parser_client.test_rushsound_parser(
                start_page=start_page,
                end_page=end_page,
                on_success=_on_ok,
                on_failure=_on_fail,
            )
        else:
            url = f"{parser_client._api.config.API_BASE_URL}/parsers/rushsound/test"
            parser_client._request(
                url=url,
                method="POST",
                data={"start_page": start_page, "end_page": end_page},
                on_success=_on_ok,
                on_failure=_on_fail,
            )

    def reset_parser(self, *args):
        self._hide_test_card()
        self.last_song = None
        self.recent_card.opacity = 0
        self.recent_card.height = 0
        try:
            if hasattr(parser_client, "reset_rushsound_parser_sync"):
                result = parser_client.reset_rushsound_parser_sync()
            else:
                url = f"{parser_client._api.config.API_BASE_URL}/parsers/rushsound/reset"
                resp = parser_client._api.session.post(url, headers=parser_client._get_headers(), timeout=15)
                result = resp.json()
            if isinstance(result, dict) and result.get('success', result.get('reset', True)):
                self.stats_box.update_stats(total=0, new=0, dup=0, err=0)
                notify.info("Статистика и состояние парсера RushSound сброшены")
                self._fetch_status()
            else:
                msg = result.get('message') or result.get('error') or 'Не удалось сбросить'
                notify.warning(msg)
        except Exception as e:
            logger.error(f"Ошибка сброса RushSound: {e}")
            notify.error(f"Ошибка: {e}")

    def on_enter(self):
        super().on_enter()
        self.is_on_screen = True
        self.update_theme_colors()
        self._fetch_status()
        self.start_auto_update()

    def on_leave(self):
        self.is_on_screen = False
        self._hide_test_card()
        self.stop_auto_update()
        return super().on_leave()