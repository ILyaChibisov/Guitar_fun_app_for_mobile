# screens/help_screen.py
"""Экран помощи в единой студийной консоли с поддержкой 3 тем (green, dark, light) и пагинацией."""
from io import BytesIO

from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.screen import MDScreen

from config.layout_config import layout_config
from config.logger_config import screen_logger
from help_utils.help_widget import StudioHelpConsole
from state.settings_state import settings_state
from localization.localization import get_text

try:
    from data import load_asset_as_bytes
    HAS_ASSETS = True
except ImportError:
    HAS_ASSETS = False


logger = screen_logger("Help")


class HelpScreen(MDScreen):
    """Экран помощи по модулям приложения без вертикальной прокрутки."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = "help"
        self.current_theme = settings_state.theme
        self.bg_color_inst = None
        self.bg_rect = None
        self.texture = None
        self.console = None

        self.load_background()
        self.init_ui()

        settings_state.add_theme_listener(self._on_theme_changed)
        settings_state.add_language_listener(self._on_language_changed)
        logger.info("HelpScreen создан в студийном дизайне")

    def load_background(self):
        with self.canvas.before:
            self.bg_color_inst = Color(0, 0, 0, 0)
            self.bg_rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_rect, size=self._update_rect)
        try:
            if HAS_ASSETS:
                for name in ("background_jpg", "background", "bg", "BACKGROUND_JPG"):
                    bg_data = load_asset_as_bytes(name)
                    if bg_data:
                        self.texture = CoreImage(BytesIO(bg_data), ext="jpg").texture
                        break
        except Exception as e:
            logger.error(f"Ошибка загрузки фона: {e}")
        self.update_screen_background()

    def _update_rect(self, *args):
        if self.bg_rect:
            self.bg_rect.pos = self.pos
            self.bg_rect.size = self.size

    def update_screen_background(self):
        if not self.bg_color_inst or not self.bg_rect:
            return
        theme_id = settings_state.theme
        if theme_id == "green":
            if self.texture:
                self.bg_rect.texture = self.texture
                self.bg_color_inst.rgba = (1, 1, 1, 1)
            else:
                self.bg_rect.texture = None
                self.bg_color_inst.rgba = (0.1, 0.3, 0.2, 1)
        elif theme_id == "dark":
            self.bg_rect.texture = None
            self.bg_color_inst.rgba = (0.07, 0.07, 0.07, 1)
        elif theme_id == "light":
            self.bg_rect.texture = None
            self.bg_color_inst.rgba = (0.969, 0.976, 0.969, 1)

    def init_ui(self):
        top_offset = layout_config.get_top_padding()
        bottom_offset = layout_config.get_bottom_nav_total_height()
        pad_val = layout_config.get_content_padding()
        side_pad = pad_val[0] if isinstance(pad_val, (list, tuple)) else pad_val

        root_box = MDBoxLayout(
            orientation="vertical",
            size_hint=(1, 1),
            spacing=0,
            padding=[side_pad, top_offset + dp(8), side_pad, bottom_offset + dp(10)],
        )

        self.console = StudioHelpConsole()
        root_box.add_widget(self.console)
        self.add_widget(root_box)

    def _on_theme_changed(self, theme_id):
        self.current_theme = theme_id
        self.refresh_theme_colors()

    def _on_language_changed(self, lang_code):
        self.update_language()

    def update_language(self):
        if self.console:
            self.console.update_language()

    def refresh_theme_colors(self):
        self.update_screen_background()
        if self.console:
            self.console.update_theme_colors()

    def on_enter(self):
        super().on_enter()
        self.current_theme = settings_state.theme
        self.refresh_theme_colors()
        if self.console:
            self.console.reset_to_first_page()

        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.set_custom_title(get_text("help", "Справка"))
            app.top_nav.set_custom_back_callback(self.go_back)

    def go_back(self, instance=None):
        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.clear_custom_back_callback()
        if self.manager:
            from state.previous_screen import previous_screen_state
            target = previous_screen_state.get_previous() or "home"
            if target == self.name or not self.manager.has_screen(target):
                target = "home"
            self.manager.current = target
