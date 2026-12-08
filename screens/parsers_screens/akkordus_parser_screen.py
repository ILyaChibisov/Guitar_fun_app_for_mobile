# screens/parsers_screens/akkordus_parser_screen.py
"""
Экран управления парсером Akkordus.Ru в едином студийном рэковом стиле GuitarFans.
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
    ParserDoubleRackPanel,
    StudioParserPad,
    StudioParserStatsRow,
    StudioRecentSongCard,
    TestSongResultCard,
    get_parser_palette,
)
from state.settings_state import settings_state
from utils.notifications import notify
from .base_parser_screen import BaseParserScreen

logger = screen_logger("AkkordusParserScreen")


class AkkordusParserScreen(BaseParserScreen):
    """Экран управления парсером AKKORDUS.RU."""

    def __init__(self, **kwargs):
        kwargs.setdefault("name", "akkordus_parser")
        super().__init__(**kwargs)
        self.update_event = None
        self.is_on_screen = False
        self.last_song = None
        self._is_testing = False
        self._test_status_mode = None  # None | 'passed' | 'failed'

        self.double_panel = None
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
        logger.info("Экран Akkordus парсера создан в студийном дизайне")

    def init_ui(self):
        pad_val = layout_config.get_content_padding()
        side_pad = pad_val[0] if isinstance(pad_val, (list, tuple)) else pad_val

        content = MDBoxLayout(
            orientation="vertical",
            spacing=dp(8),
            size_hint=(1, 1),
            padding=[side_pad, dp(8), side_pad, dp(10)],
        )

        # Двойная рэковая стойка:
        # 1) 4 триггер-пэда управления (Play / Stop / Тест / Сброс)
        # 2) LED-табло статистики (ВСЕГО | НОВЫЕ | ПОВТОР | ОШИБКИ)
        self.double_panel = ParserDoubleRackPanel()
        self.double_panel.height = dp(166)

        sec1 = MDBoxLayout(
            orientation="horizontal",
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
        sec1.add_widget(self.start_btn)
        sec1.add_widget(self.stop_btn)
        sec1.add_widget(self.test_btn)
        sec1.add_widget(self.reset_btn)
        self.double_panel.add_widget(sec1)

        self.stats_box = StudioParserStatsRow()
        self.double_panel.add_widget(self.stats_box)

        content.add_widget(self.double_panel)

        # Кликабельная карточка последней загруженной песни (скрыта до появления первой песни)
        self.recent_card = StudioRecentSongCard(on_click=self._on_recent_song_click)
        self.recent_card.opacity = 0
        self.recent_card.height = 0
        content.add_widget(self.recent_card)

        # Строка статуса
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

        # Контейнер под карточкой парсера — растягивается до самого BottomNav с отступом снизу
        self.result_container = MDBoxLayout(
            orientation="vertical",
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
        if self.double_panel:
            self.double_panel.update_theme_colors()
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

    # ============ ОПРОС СТАТУСА ============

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
            result = parser_client.get_akkordus_parser_status_sync()
            if isinstance(result, dict):
                data = result.get("data", result)
                is_running = bool(data.get("is_running", False))
                pal = get_parser_palette(settings_state.theme)

                if is_running:
                    self._test_status_mode = None
                    self.start_btn.disabled = True
                    self.stop_btn.disabled = False
                    self.test_btn.disabled = True
                    self.reset_btn.disabled = True
                    self.status_label.text = data.get("status_message") or "ПАРСЕР АКТИВЕН"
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

                stats = data.get("stats") or {}
                total_val = stats.get("total", stats.get("total_songs", 0))
                new_val = stats.get("loaded", stats.get("new_songs", 0))
                dup_val = stats.get("duplicates", 0)
                err_val = stats.get("errors", 0)
                self.stats_box.update_stats(
                    total=total_val,
                    new=new_val,
                    dup=dup_val,
                    err=err_val,
                )

                last_song = data.get("last_song")
                song_name = (
                    (last_song.get("title") or last_song.get("filename"))
                    if isinstance(last_song, dict)
                    else None
                )
                if song_name and self.test_card is None:
                    raw_status = last_song.get("status", "loaded")
                    badge_status = "new" if raw_status == "loaded" else raw_status
                    self.recent_card.opacity = 1
                    self.recent_card.height = dp(60)
                    song_key = (
                        last_song.get("song_id"),
                        song_name,
                        badge_status,
                    )
                    if self.last_song != song_key:
                        self.last_song = song_key
                        self.recent_card.update_song({
                            "filename": song_name,
                            "status": badge_status,
                            "song_id": last_song.get("song_id"),
                            "url": last_song.get("url"),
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
        clean_name = re.sub(r"\s*подбор\d+\s*$", "", raw_name, flags=re.IGNORECASE).strip()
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

    # ============ ДЕЙСТВИЯ КНОПОК ============

    def start_parser(self, *args):
        self._hide_test_card()
        try:
            result = parser_client.start_akkordus_parser_sync(start_group=0, end_group=999999)
            if isinstance(result, dict) and result.get("started", result.get("success", False)):
                notify.success("Парсер Akkordus.Ru запущен")
                self.last_song = None
                self.recent_card.opacity = 0
                self.recent_card.height = 0
                self._fetch_status()
            else:
                msg = result.get("message", "Ошибка") if isinstance(result, dict) else "Ошибка соединения"
                notify.error(f"Ошибка: {msg}")
        except Exception as e:
            logger.error(f"Ошибка запуска Akkordus: {e}")
            notify.error(f"Ошибка: {e}")

    def stop_parser(self, *args):
        self._hide_test_card()
        try:
            result = parser_client.stop_akkordus_parser_sync()
            if isinstance(result, dict) and result.get("stopped", result.get("success", False)):
                notify.info("Парсер Akkordus.Ru остановлен")
                self._fetch_status()
        except Exception as e:
            logger.error(f"Ошибка остановки Akkordus: {e}")
            notify.error(f"Ошибка: {e}")

    def test_parser(self, *args):
        self._hide_test_card()
        self.recent_card.opacity = 0
        self.recent_card.height = 0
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

        timeout_ev = Clock.schedule_once(
            lambda dt: _on_fail("Таймаут ожидания ответа от сервера (35 сек)"),
            35.0,
        )

        def _on_ok(result):
            timeout_ev.cancel()
            card = self._show_test_card()
            if isinstance(result, dict) and result.get("success"):
                _finish_test_ui(True)
                card.show_song(result)
            else:
                _finish_test_ui(False)
                if isinstance(result, dict):
                    card.show_error({
                        "error_type": result.get("error_type") or result.get("error") or "test_failed",
                        "page": result.get("page", 1),
                        "url": result.get("url") or "https://akkordus.ru",
                        "error": result.get("error") or result.get("message") or "Не удалось спарсить тестовую песню",
                    })
                else:
                    card.show_error({"error": str(result), "url": "https://akkordus.ru"})

        def _on_fail(*err_args):
            timeout_ev.cancel()
            err_text = err_args[-1] if err_args else "Неизвестная сетевая ошибка"
            _finish_test_ui(False)
            card = self._show_test_card()
            card.show_error({
                "error_type": "api_unreachable",
                "page": 1,
                "url": "https://akkordus.ru",
                "error": f"Сервер API недоступен или вернул ошибку: {err_text}",
            })

        parser_client.test_akkordus_parser(
            on_success=_on_ok,
            on_failure=_on_fail,
        )

    def reset_parser(self, *args):
        self._hide_test_card()
        self.last_song = None
        self.recent_card.opacity = 0
        self.recent_card.height = 0
        try:
            result = parser_client.reset_akkordus_parser_sync()
            if isinstance(result, dict) and result.get("reset", result.get("success", False)):
                self.stats_box.update_stats(total=0, new=0, dup=0, err=0)
                notify.info("Статистика и состояние парсера Akkordus.Ru сброшены")
                self._fetch_status()
            else:
                msg = result.get("message") or "Не удалось сбросить" if isinstance(result, dict) else "Ошибка"
                notify.warning(msg)
        except Exception as e:
            logger.error(f"Ошибка сброса Akkordus: {e}")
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