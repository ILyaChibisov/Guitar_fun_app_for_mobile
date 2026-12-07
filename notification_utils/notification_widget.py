# notification_utils/notification_widget.py
import base64
import io

from kivy.core.image import Image as CoreImage
from kivy.core.window import Window
from kivy.graphics import Color, Line, Rectangle
from kivy.metrics import dp, sp
from kivy.properties import ListProperty, StringProperty
from kivy.uix.floatlayout import FloatLayout
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivymd.app import MDApp
from config.layout_config import layout_config
from state.settings_state import settings_state as settings_manager

try:
    from data.notifications import notification_assets
    HAS_NOTIF_ASSETS = True
except ImportError:
    HAS_NOTIF_ASSETS = False


class StudioToastBanner(FloatLayout):
    """Всплывающая плашка уведомления в студийном рэковом стиле."""

    message = StringProperty("")
    led_color = ListProperty([0.18, 0.92, 0.42, 1.0])

    _panel_dark_tex = None
    _panel_light_tex = None
    _panel_green_tex = None

    def __init__(self, message="", led_color=(0.18, 0.92, 0.42, 1.0), **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (None, None)
        self.opacity = 0.0
        self.led_color = list(led_color)

        if HAS_NOTIF_ASSETS and StudioToastBanner._panel_dark_tex is None:
            StudioToastBanner._panel_dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(notification_assets.PANEL_DARK_B64)), ext="png"
            ).texture
            StudioToastBanner._panel_green_tex = CoreImage(
                io.BytesIO(base64.b64decode(notification_assets.PANEL_GREEN_B64)), ext="png"
            ).texture
            StudioToastBanner._panel_light_tex = CoreImage(
                io.BytesIO(base64.b64decode(notification_assets.PANEL_LIGHT_B64)), ext="png"
            ).texture

        content = MDBoxLayout(
            orientation="horizontal",
            size_hint=(1, 1),
            pos_hint={"x": 0, "y": 0},
            padding=[dp(26), dp(8), dp(26), dp(8)],
        )

        self.text_label = MDLabel(
            text=message,
            font_size=sp(13.5),
            bold=True,
            halign="center",
            valign="middle",
            theme_text_color="Custom",
            text_color=[1, 1, 1, 1],
            size_hint=(1, 1),
        )

        content.add_widget(self.text_label)
        self.add_widget(content)

        self.bind(pos=self._redraw, size=self._redraw, led_color=self._redraw)

        self._apply_theme_text()
        self._compute_layout(message)
        self._redraw()

    def _apply_theme_text(self):
        is_light = settings_manager.theme == "light"
        self.text_label.text_color = [0.10, 0.14, 0.12, 0.96] if is_light else [0.96, 0.98, 0.97, 0.98]

    def _compute_layout(self, message):
        max_w = min(dp(420), Window.width - dp(24))
        inner_max_w = max(dp(160), max_w - dp(64))

        self.text_label.text = message
        self.text_label.text_size = (inner_max_w, None)
        self.text_label.texture_update()

        tex_w, tex_h = self.text_label.texture_size
        width = max(dp(230), min(max_w, tex_w + dp(68)))
        height = max(dp(50), tex_h + dp(24))

        self.size = (width, height)
        self.text_label.text_size = (width - dp(56), height - dp(16))

        bottom_offset = layout_config.get_bottom_nav_height()
        app = MDApp.get_running_app()
        if app and hasattr(app, 'bottom_nav') and app.bottom_nav:
            if app.bottom_nav.opacity > 0 and app.bottom_nav.height > 0:
                bottom_offset = max(bottom_offset, app.bottom_nav.top)

        self.pos = (
            (Window.width - width) * 0.5,
            bottom_offset + dp(12),
        )

    def _redraw(self, *args):
        self.canvas.before.clear()
        self.canvas.after.clear()
        if self.width <= 4 or self.height <= 4:
            return

        theme_id = settings_manager.theme
        is_light = theme_id == "light"
        r, g, b, _ = self.led_color

        if HAS_NOTIF_ASSETS and self._panel_dark_tex is not None:
            if is_light:
                panel_tex = self._panel_light_tex
            elif theme_id == "green":
                panel_tex = self._panel_green_tex
            else:
                panel_tex = self._panel_dark_tex

            meta = notification_assets.PANEL_META
            rx_n, ry_n, rw_n, rh_n = meta["rim_box_norm"]
            rim_x = self.x + rx_n * self.width
            rim_y = self.y + ry_n * self.height
            rim_w = rw_n * self.width
            rim_h = rh_n * self.height
            rim_r = meta["rim_radius_norm"] * self.height

            with self.canvas.before:
                Color(1, 1, 1, 1)
                Rectangle(texture=panel_tex, pos=self.pos, size=self.size)
                Color(r, g, b, 0.10)
                Rectangle(pos=(rim_x, rim_y), size=(rim_w, rim_h))

            with self.canvas.after:
                Color(r, g, b, 0.40)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r), width=dp(2.0))
                Color(min(1.0, r + 0.20), min(1.0, g + 0.20), min(1.0, b + 0.20), 0.90)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r), width=dp(1.1))
        else:
            bg = (0.86, 0.88, 0.90, 0.98) if is_light else (0.12, 0.14, 0.17, 0.98)
            with self.canvas.before:
                Color(*bg)
                Rectangle(pos=self.pos, size=self.size)
            with self.canvas.after:
                Color(r, g, b, 0.85)
                Line(rectangle=(self.x, self.y, self.width, self.height), width=dp(1.3))
