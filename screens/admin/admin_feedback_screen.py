# screens/admin/admin_feedback_screen.py
"""
Экран админской поддержки (чаты с пользователями) в едином студийном стиле GuitarFans.
Возврат стрелкой «Назад» в админку работает аналогично AdminPromoScreen.
"""
from io import BytesIO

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
    """Экран обращений пользователей (индивидуальные чаты с ответами администратора)."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = "admin_feedback"
        self.bg_color_inst = None
        self.bg_rect = None
        self.bg_texture = None

        self.load_background()
        self.init_ui()
        settings_state.add_theme_listener(self._on_theme_changed)

        logger.info("AdminFeedbackScreen создан")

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
            logger.error(f"Ошибка загрузки фона AdminFeedbackScreen: {e}")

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
            padding=[side_pad, top_offset + dp(8), side_pad, bot_offset + dp(10)],
            spacing=dp(8),
        )

        # 1. Верхняя рэковая панель выбора диалога с пользователем
        self.dialog_rack = StudioAdminDialogRack(
            on_dialog_changed=self._on_dialog_selected,
            on_refresh=self.load_dialogs,
        )
        root_box.add_widget(self.dialog_rack)

        # 2. Основная консоль переписки с выбранным пользователем
        self.chat_console = StudioAdminChatConsole(
            on_send_reply=self._on_send_reply,
        )
        root_box.add_widget(self.chat_console)

        self.add_widget(root_box)

    def _on_dialog_selected(self, dialog):
        self.chat_console.load_dialog(dialog)
        if dialog and int(dialog.get("unread", 0) or 0) > 0:
            self.dialog_rack.mark_current_read()

    def _on_send_reply(self, dialog, text):
        # Заготовка под отправку ответа администратора на сервер
        notify.info("Ответ добавлен (подключение к серверу будет добавлено позже)")

    def load_dialogs(self):
        """Заготовка загрузки списка чатов пользователей (пока демонстрационные диалоги)."""
        demo_dialogs = [
            {
                "user_id": 101,
                "username": "AlexGuitar",
                "tag": "PRO",
                "unread": 1,
                "messages": [
                    {
                        "sender": "user",
                        "text": "Здравствуйте! Подскажите, можно ли добавить автопрокрутку с сохранением скорости для каждой песни?",
                        "timestamp": "14:20",
                    },
                ],
            },
            {
                "user_id": 204,
                "username": "Marina_K",
                "tag": "Базовый",
                "unread": 0,
                "messages": [
                    {
                        "sender": "user",
                        "text": "Добрый день! Активировала промокод, подписка успешно продлилась. Спасибо!",
                        "timestamp": "Вчера",
                    },
                    {
                        "sender": "admin",
                        "text": "Рады помочь! Приятной игры на гитаре!",
                        "timestamp": "Вчера",
                    },
                ],
            },
        ]
        current = self.dialog_rack.get_current_dialog()
        keep_id = current.get("user_id") if current else None
        self.dialog_rack.set_dialogs(demo_dialogs, keep_user_id=keep_id)

    def on_enter(self):
        super().on_enter()
        self.update_screen_background()
        if not api.is_admin():
            notify.error("Доступ только для администратора")
            if self.manager and self.manager.has_screen("home"):
                self.manager.current = "home"
            return

        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.set_custom_title("Обращения")
            app.top_nav.set_custom_back_callback(self.go_back)

        self.load_dialogs()

    def go_back(self, instance=None):
        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.clear_custom_back_callback()
        if self.manager and self.manager.has_screen("admin"):
            self.manager.current = "admin"