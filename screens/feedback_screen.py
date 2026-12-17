# screens/feedback_screen.py
"""Экран обратной связи (чат поддержки) в едином студийном стиле GuitarFans."""
from io import BytesIO

from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout

from config.layout_config import layout_config
from config.logger_config import screen_logger
from feedback_utils.feedback_widget import StudioFeedbackConsole, StudioFeedbackEmailRack
from localization.localization import get_text
from screens.base_screen import BaseScreen
from state.settings_state import settings_state

logger = screen_logger("Feedback")

try:
    from data import load_asset_as_bytes
    HAS_ASSETS = True
except ImportError:
    HAS_ASSETS = False

    def load_asset_as_bytes(name):
        return None


class FeedbackScreen(BaseScreen):
    """Экран обратной связи: отдельная панель почты сверху + студийный чат ниже."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = "feedback"
        self.bg_color_inst = None
        self.bg_rect = None
        self.bg_texture = None

        self.load_background()
        self.init_ui()
        settings_state.add_theme_listener(self._on_theme_changed)

        logger.info("Экран обратной связи создан")

    def load_background(self):
        with self.canvas.before:
            self.bg_color_inst = Color(0, 0, 0, 0)
            self.bg_rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_bg, size=self._update_bg)

        try:
            if HAS_ASSETS:
                for name in ("background_jpg", "background", "bg", "BACKGROUND_JPG"):
                    bg_data = load_asset_as_bytes(name)
                    if bg_data:
                        self.bg_texture = CoreImage(BytesIO(bg_data), ext="jpg").texture
                        break
        except Exception as e:
            logger.error(f"Ошибка загрузки фона FeedbackScreen: {e}")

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
            padding=[side_pad, top_offset + dp(8), side_pad, bot_offset + dp(10)],
            spacing=dp(8),
        )

        # 1. Отдельная верхняя рэковая панель с почтой для связи
        self.email_rack = StudioFeedbackEmailRack()
        root_box.add_widget(self.email_rack)

        # 2. Основная консоль чата поддержки
        self.console = StudioFeedbackConsole(size_hint=(1, 1))
        root_box.add_widget(self.console)

        self.add_widget(root_box)

    def on_enter(self):
        super().on_enter()
        self.update_screen_background()
        if hasattr(self, "email_rack"):
            self.email_rack.update_theme_colors()
        if hasattr(self, "console"):
            self.console.update_theme_colors()

        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.set_custom_title(get_text("feedback", "Обратная связь"))
            app.top_nav.set_custom_back_callback(self.go_back)

    def go_back(self, instance=None):
        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.clear_custom_back_callback()
        if hasattr(self, "manager") and self.manager:
            from state.previous_screen import previous_screen_state
            target = previous_screen_state.get_previous() or "home"
            if target == self.name or not self.manager.has_screen(target):
                target = "home"
            self.manager.current = target