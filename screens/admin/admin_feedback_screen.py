# screens/admin/admin_feedback_screen.py
"""
Экран чата обратной связи для администратора.
Любой администратор видит все обращения пользователей и отвечает от общего имени «Администратор».
"""
from datetime import datetime
from io import BytesIO

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout

from admin_feedback_utils.admin_feedback_widget import (
    StudioAdminChatConsole,
    StudioAdminDialogRack,
)
from api.client import api
from api.feedback_client import feedback_client
from config.layout_config import layout_config
from config.logger_config import screen_logger
from screens.base_screen import BaseScreen
from state.settings_state import settings_state
from utils.notifications import notify

logger = screen_logger("AdminFeedback")

try:
    from data import load_asset_as_bytes
    HAS_ASSETS = True
except ImportError:
    HAS_ASSETS = False

    def load_asset_as_bytes(name):
        return None


class AdminFeedbackScreen(BaseScreen):
    """Экран ответов администратора на обращения пользователей с авто-обновлением."""

    POLL_INTERVAL = 3.0

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = "admin_feedback"
        self._manage_padding_manually = True

        self._dialogs = []
        self._dialogs_signature = None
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
        if hasattr(self, "dialog_rack"):
            self.dialog_rack.update_theme_colors()
        if hasattr(self, "chat_console"):
            self.chat_console.update_theme_colors()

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

        self.dialog_rack = StudioAdminDialogRack(
            on_dialog_changed=self._on_dialog_changed,
            on_refresh=self._manual_refresh,
        )
        root_box.add_widget(self.dialog_rack)

        self.chat_console = StudioAdminChatConsole(on_send_reply=self._on_send_reply)
        root_box.add_widget(self.chat_console)

        self.add_widget(root_box)

    def _manual_refresh(self):
        self._dialogs_signature = None
        self._fetch_dialogs()

    def _fetch_dialogs(self, *args):
        if not api.is_admin() or self._is_fetching:
            return
        self._is_fetching = True

        def _on_ok(res):
            self._is_fetching = False
            dialogs = res.get("dialogs") or []
            for d in dialogs:
                if not d.get("tag") and d.get("email"):
                    d["tag"] = d["email"]

            sig = tuple(
                (
                    d.get("user_id"),
                    d.get("unread"),
                    tuple((m.get("id"), m.get("sender"), m.get("text")) for m in d.get("messages", [])),
                )
                for d in dialogs
            )
            if sig == self._dialogs_signature:
                return

            self._dialogs_signature = sig
            cur_dlg = self.dialog_rack.get_current_dialog()
            keep_uid = cur_dlg.get("user_id") if cur_dlg else None

            self._dialogs = dialogs
            self.dialog_rack.set_dialogs(self._dialogs, keep_user_id=keep_uid)

        def _on_err(err):
            self._is_fetching = False
            logger.warning(f"Не удалось обновить обращения: {err}")

        feedback_client.get_admin_dialogs(on_success=_on_ok, on_failure=_on_err)

    def _start_polling(self):
        self._stop_polling()
        self._poll_event = Clock.schedule_interval(self._fetch_dialogs, self.POLL_INTERVAL)

    def _stop_polling(self):
        if self._poll_event:
            self._poll_event.cancel()
            self._poll_event = None

    def _on_dialog_changed(self, dialog: dict):
        self.chat_console.load_dialog(dialog)
        if dialog and int(dialog.get("unread", 0) or 0) > 0:
            uid = dialog.get("user_id")
            self.dialog_rack.mark_current_read()
            if uid:
                feedback_client.mark_dialog_read(uid)

    def _on_send_reply(self, dialog: dict, text: str):
        if not dialog or self._is_sending:
            return
        uid = dialog.get("user_id")
        if not uid:
            return

        self._is_sending = True
        ts = datetime.now().strftime("%d.%m %H:%M")
        self.chat_console.append_reply(text, timestamp=ts)

        def _on_ok(res):
            self._is_sending = False
            self._dialogs_signature = None
            self._fetch_dialogs()

        def _on_err(err):
            self._is_sending = False
            notify.error(err)
            self._dialogs_signature = None
            self._fetch_dialogs()

        feedback_client.reply_to_user(user_id=uid, text=text, on_success=_on_ok, on_failure=_on_err)

    def on_pre_enter(self):
        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.set_custom_title("Обращения")

    def on_enter(self):
        super().on_enter()
        if not api.is_admin():
            notify.error("Доступ только для администратора")
            if self.manager and self.manager.has_screen("home"):
                self.manager.current = "home"
            return

        self.update_screen_background()
        if hasattr(self, "dialog_rack"):
            self.dialog_rack.update_theme_colors()
        if hasattr(self, "chat_console"):
            self.chat_console.update_theme_colors()

        self._dialogs_signature = None
        self._fetch_dialogs()
        self._start_polling()

        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.set_custom_title("Обращения")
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
        if self.manager and self.manager.has_screen("admin"):
            self.manager.current = "admin"
