# screens/feedback_screen.py
"""
Экран чата обратной связи / поддержки для пользователя.
Подключён к серверу через feedback_client с живым обновлением (polling каждые 3 сек).
"""
from datetime import datetime
from io import BytesIO

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout

from api.client import api
from api.feedback_client import feedback_client
from config.layout_config import layout_config
from config.logger_config import screen_logger
from feedback_utils.feedback_widget import (
    SUPPORT_EMAIL,
    StudioFeedbackConsole,
    StudioFeedbackEmailRack,
)
from localization.localization import get_text
from screens.base_screen import BaseScreen
from state.settings_state import settings_state
from utils.notifications import notify

logger = screen_logger("Feedback")

try:
    from data import load_asset_as_bytes
    HAS_ASSETS = True
except ImportError:
    HAS_ASSETS = False

    def load_asset_as_bytes(name):
        return None


class FeedbackScreen(BaseScreen):
    """Экран обратной связи с почтой поддержки и живым чатом."""

    POLL_INTERVAL = 3.0

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = "feedback"
        self._manage_padding_manually = True

        self._messages = []
        self._last_msg_signature = None
        self._poll_event = None
        self._is_fetching = False
        self._is_sending = False

        self.bg_color_inst = None
        self.bg_rect = None
        self.bg_texture = None

        self.load_background()
        self.init_ui()
        settings_state.add_theme_listener(self._on_theme_changed)

    def load_background(self):
        with self.canvas.before:
            self.bg_color_inst = Color(0, 0, 0, 0)
            self.bg_rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_bg, size=self._update_bg)

        try:
            if HAS_ASSETS:
                for name in ("background_jpg", "background", "bg", "BACKGROUND_JPG"):
                    data = load_asset_as_bytes(name)
                    if data:
                        self.bg_texture = CoreImage(BytesIO(data), ext="jpg").texture
                        break
        except Exception as e:
            logger.error(f"Ошибка загрузки фона: {e}")

        self.update_screen_background()

    def _update_bg(self, *args):
        if self.bg_rect:
            self.bg_rect.pos = self.pos
            self.bg_rect.size = self.size

    def update_screen_background(self):
        if not self.bg_color_inst or not self.bg_rect:
            return
        theme_id = settings_state.theme
        if theme_id == "green":
            if self.bg_texture:
                self.bg_rect.texture = self.bg_texture
                self.bg_color_inst.rgba = (1, 1, 1, 1)
            else:
                self.bg_rect.texture = None
                self.bg_color_inst.rgba = (0.10, 0.30, 0.20, 1)
        elif theme_id == "dark":
            self.bg_rect.texture = None
            self.bg_color_inst.rgba = (0.07, 0.07, 0.07, 1)
        else:
            self.bg_rect.texture = None
            self.bg_color_inst.rgba = (0.969, 0.976, 0.969, 1)

    def _on_theme_changed(self, theme_id):
        self.update_screen_background()
        if hasattr(self, "email_rack"):
            self.email_rack.update_theme_colors()
        if hasattr(self, "console"):
            self.console.update_theme_colors()

    def init_ui(self):
        top_offset = layout_config.get_top_padding()
        bot_offset = layout_config.get_bottom_nav_total_height()
        raw_pad = layout_config.get_content_padding()
        side_pad = raw_pad[0] if isinstance(raw_pad, (list, tuple)) else raw_pad

        root_box = MDBoxLayout(
            orientation="vertical",
            size_hint=(1, 1),
            spacing=dp(8),
            padding=[side_pad, top_offset + dp(8), side_pad, bot_offset + dp(10)],
        )

        self.email_rack = StudioFeedbackEmailRack(email=SUPPORT_EMAIL)
        root_box.add_widget(self.email_rack)

        self.console = StudioFeedbackConsole(on_send_message=self._on_send_message)
        root_box.add_widget(self.console)

        self.add_widget(root_box)

    def _default_welcome(self) -> list:
        return [
            {
                "id": 0,
                "sender": "admin",
                "text": "Здравствуйте! Напишите сюда ваш вопрос, идею или сообщение об ошибке — администратор ответит в этом чате.",
                "time": datetime.now().strftime("%H:%M"),
            }
        ]

    def _fetch_messages(self, *args):
        if not api.is_authenticated():
            self.console.set_messages(self._default_welcome())
            return
        if self._is_fetching:
            return
        self._is_fetching = True

        def _on_ok(res):
            self._is_fetching = False
            server_msgs = res.get("messages") or []
            display_msgs = server_msgs if server_msgs else self._default_welcome()
            sig = tuple((m.get("id"), m.get("sender"), m.get("text")) for m in display_msgs)
            if sig != self._last_msg_signature:
                self._last_msg_signature = sig
                self._messages = list(server_msgs)
                self.console.set_messages(display_msgs)

        def _on_err(err):
            self._is_fetching = False
            if self._last_msg_signature is None:
                self.console.set_messages(self._default_welcome())

        feedback_client.get_messages(mark_read=True, on_success=_on_ok, on_failure=_on_err)

    def _start_polling(self):
        self._stop_polling()
        self._poll_event = Clock.schedule_interval(self._fetch_messages, self.POLL_INTERVAL)

    def _stop_polling(self):
        if self._poll_event:
            self._poll_event.cancel()
            self._poll_event = None

    def _on_send_message(self, text: str):
        clean_text = (text or "").strip()
        if not clean_text or self._is_sending:
            return

        if not api.is_authenticated():
            notify.error("Войдите в аккаунт, чтобы написать в поддержку")
            return

        self._is_sending = True
        optimistic = {
            "id": -1,
            "sender": "user",
            "text": clean_text,
            "time": datetime.now().strftime("%d.%m %H:%M"),
        }
        self.console.set_messages(self._messages + [optimistic])

        def _on_ok(res):
            self._is_sending = False
            saved_msg = res.get("message")
            if saved_msg:
                self._messages.append(saved_msg)
                self._last_msg_signature = tuple(
                    (m.get("id"), m.get("sender"), m.get("text")) for m in self._messages
                )
                self.console.set_messages(self._messages)
            else:
                self._fetch_messages()

        def _on_err(err):
            self._is_sending = False
            notify.error(err)
            self._fetch_messages()

        feedback_client.send_message(clean_text, on_success=_on_ok, on_failure=_on_err)

    def update_language(self):
        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.set_custom_title(get_text("feedback", "Обратная связь"))

    def on_pre_enter(self):
        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.set_custom_title(get_text("feedback", "Обратная связь"))

    def on_enter(self):
        super().on_enter()
        self.update_screen_background()
        if hasattr(self, "email_rack"):
            self.email_rack.update_theme_colors()
        if hasattr(self, "console"):
            self.console.update_theme_colors()

        self._last_msg_signature = None
        self._fetch_messages()
        self._start_polling()

        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.set_custom_title(get_text("feedback", "Обратная связь"))
            app.top_nav.set_custom_back_callback(self.go_back)

    def on_leave(self):
        self._stop_polling()
        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.clear_custom_back_callback()
        super().on_leave()

    def go_back(self, instance=None):
        self._stop_polling()
        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.clear_custom_back_callback()
        if self.manager and self.manager.has_screen("home"):
            self.manager.current = "home"