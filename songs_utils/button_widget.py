# songs_utils/button_widget.py
import base64
import io

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Ellipse, Line, Rectangle
from kivy.metrics import dp
from kivy.properties import BooleanProperty, ListProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.widget import Widget

from data.songs import panel_button_assets
from state.settings_state import settings_state as settings_manager


def draw_songs_panel_chassis_decor(canvas_group, x, y, w, h, theme_id="dark"):
    """
    Рисует тонкую плавную векторную окантовку внутренней шахты боковой консоли
    под цвет темы (зелёный / оранжевый) и 4 круглых студийных винта.
    """
    canvas_group.clear()
    if w <= dp(20) or h <= dp(40):
        return

    meta = getattr(panel_button_assets, "PANEL_META", None)
    if meta and "bay_box_norm" in meta:
        bx_n, by_n, bw_n, bh_n = meta["bay_box_norm"]
        rx = x + bx_n * w
        ry = y + by_n * h
        rw = bw_n * w
        rh = bh_n * h
    else:
        rx = x + w * (24.0 / 180.0)
        rw = w * (142.0 / 180.0)
        ry = y + h * (56.0 / 880.0)
        rh = h * (768.0 / 880.0)

    is_light = (theme_id == "light")
    if is_light:
        rim_col = (0.08, 0.58, 0.30, 0.62)
    elif theme_id == "dark":
        rim_col = (1.0, 0.52, 0.05, 0.58)
    else:
        rim_col = (0.18, 0.92, 0.40, 0.60)

    canvas_group.add(Color(*rim_col))
    canvas_group.add(Line(rounded_rectangle=(rx, ry, rw, rh, dp(10), 24), width=dp(0.95)))

    # 4 круглых винта в верхнем и нижнем полях вертикальной консоли (180x880)
    sx_left = x + w * (34.0 / 180.0)
    sx_right = x + w * (156.0 / 180.0)
    dy = h * (32.0 / 880.0)
    r = dp(3.3)
    rim_r = r + dp(0.6)
    arm = r * 0.55

    positions = (
        (sx_left, y + h - dy),
        (sx_right, y + h - dy),
        (sx_left, y + dy),
        (sx_right, y + dy),
    )

    for sx, sy in positions:
        canvas_group.add(Color(0.45, 0.48, 0.50, 0.85) if is_light else Color(0.03, 0.04, 0.05, 0.96))
        canvas_group.add(Ellipse(pos=(sx - rim_r, sy - rim_r), size=(rim_r * 2, rim_r * 2), segments=18))

        canvas_group.add(Color(0.77, 0.80, 0.83, 1.0) if is_light else Color(0.36, 0.38, 0.41, 1.0))
        canvas_group.add(Ellipse(pos=(sx - r, sy - r), size=(r * 2, r * 2), segments=18))

        canvas_group.add(Color(0.34, 0.36, 0.39, 0.90) if is_light else Color(0.08, 0.09, 0.11, 0.94))
        canvas_group.add(Line(points=[sx - arm, sy, sx + arm, sy], width=dp(0.6), cap="none"))
        canvas_group.add(Line(points=[sx, sy - arm, sx, sy + arm], width=dp(0.6), cap="none"))


class SongsPanelButton(ButtonBehavior, Widget):
    """Студийный триггер-пэд (MPC / Elektron стиль как в аккордах и метрономе) с неоновым контуром."""

    icon_key = StringProperty("chords")
    action_name = StringProperty("")
    is_active = BooleanProperty(False)
    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.88, 0.28, 1.0])
    custom_glow_color = ListProperty([])

    _textures_loaded = False
    _panel_dark_div = None
    _panel_green_div = None
    _panel_light_div = None
    _panel_dark_open = None
    _panel_green_open = None
    _panel_light_open = None

    _well_dark = None
    _up_dark = None
    _down_dark = None
    _well_green = None
    _up_green = None
    _down_green = None
    _well_light = None
    _up_light = None
    _down_light = None
    _icon_textures = {}

    @classmethod
    def _ensure_textures(cls):
        if cls._textures_loaded:
            return

        def _load_b64(b64_str):
            return CoreImage(io.BytesIO(base64.b64decode(b64_str)), ext="png", mipmap=True).texture

        cls._panel_dark_div = _load_b64(panel_button_assets.PANEL_DARK_B64)
        cls._panel_green_div = _load_b64(getattr(panel_button_assets, "PANEL_GREEN_B64", panel_button_assets.PANEL_DARK_B64))
        cls._panel_light_div = _load_b64(panel_button_assets.PANEL_LIGHT_B64)

        cls._panel_dark_open = _load_b64(panel_button_assets.PANEL_DARK_OPEN_B64)
        cls._panel_green_open = _load_b64(getattr(panel_button_assets, "PANEL_GREEN_OPEN_B64", panel_button_assets.PANEL_DARK_OPEN_B64))
        cls._panel_light_open = _load_b64(panel_button_assets.PANEL_LIGHT_OPEN_B64)

        cls._well_dark = _load_b64(panel_button_assets.WELL_DARK_B64)
        cls._up_dark = _load_b64(panel_button_assets.KEY_UP_DARK_B64)
        cls._down_dark = _load_b64(panel_button_assets.KEY_DOWN_DARK_B64)

        cls._well_green = _load_b64(getattr(panel_button_assets, "WELL_GREEN_B64", panel_button_assets.WELL_DARK_B64))
        cls._up_green = _load_b64(getattr(panel_button_assets, "KEY_UP_GREEN_B64", panel_button_assets.KEY_UP_DARK_B64))
        cls._down_green = _load_b64(getattr(panel_button_assets, "KEY_DOWN_GREEN_B64", panel_button_assets.KEY_DOWN_DARK_B64))

        cls._well_light = _load_b64(panel_button_assets.WELL_LIGHT_B64)
        cls._up_light = _load_b64(panel_button_assets.KEY_UP_LIGHT_B64)
        cls._down_light = _load_b64(panel_button_assets.KEY_DOWN_LIGHT_B64)

        for name, b64_str in panel_button_assets.ICONS_PNG_BASE64.items():
            cls._icon_textures[name] = _load_b64(b64_str)

        cls._textures_loaded = True

    @classmethod
    def get_chassis_texture(cls, theme_id, with_dividers=True):
        cls._ensure_textures()
        if with_dividers:
            if theme_id == "light":
                return cls._panel_light_div
            if theme_id == "green":
                return cls._panel_green_div
            return cls._panel_dark_div
        if theme_id == "light":
            return cls._panel_light_open
        if theme_id == "green":
            return cls._panel_green_open
        return cls._panel_dark_open

    def __init__(self, icon_key="chords", on_click=None, action_name=None, **kwargs):
        super().__init__(**kwargs)
        self.icon_key = icon_key
        self.action_name = action_name or icon_key
        self._callback = on_click
        if "size_hint" not in kwargs and "size_hint_y" not in kwargs:
            self.size_hint = (1, 1)

        self._ensure_textures()

        self.bind(
            pos=self.update_canvas,
            size=self.update_canvas,
            icon_key=self.update_canvas,
            is_active=self.update_canvas,
            is_pressed=self.update_canvas,
            accent_color=self.update_canvas,
            custom_glow_color=self.update_canvas,
            disabled=self.update_canvas,
        )
        self.update_theme_colors()

    @staticmethod
    def _get_theme_glow(theme_id):
        if theme_id == "light":
            return [0.08, 0.58, 0.30, 1.0]
        elif theme_id == "dark":
            return [1.0, 0.50, 0.0, 1.0]
        return [0.18, 0.88, 0.28, 1.0]

    def update_theme_colors(self):
        self.accent_color = self._get_theme_glow(settings_manager.theme)
        self.update_canvas()

    def set_theme(self, theme_id):
        self.accent_color = self._get_theme_glow(theme_id)
        self.update_canvas()

    def set_icon_key(self, icon_key):
        self.icon_key = icon_key

    def set_led(self, color, active=False):
        self.custom_glow_color = list(color) if color else []
        self.is_active = bool(active)

    def _active_glow(self):
        if self.custom_glow_color and len(self.custom_glow_color) >= 3:
            c = self.custom_glow_color
            return [float(c[0]), float(c[1]), float(c[2]), 1.0]
        c = self.accent_color
        return [float(c[0]), float(c[1]), float(c[2]), 1.0]

    def on_press(self):
        if self.disabled:
            return
        Clock.unschedule(self._reset_press_state)
        self.is_pressed = True

    def on_release(self):
        if self.disabled:
            return
        Clock.schedule_once(self._reset_press_state, 0.14)
        if self._callback:
            self._callback()

    def _reset_press_state(self, dt):
        self.is_pressed = False

    def update_canvas(self, *args):
        self.canvas.clear()
        if self.width <= 4 or self.height <= 4:
            return

        bw_src, bh_src = panel_button_assets.BUTTON_SIZE
        aspect = bw_src / bh_src

        btn_h = self.height * 0.96
        btn_w = btn_h * aspect
        if btn_w > self.width * 0.96:
            btn_w = self.width * 0.96
            btn_h = btn_w / aspect

        bx = round(self.center_x - btn_w * 0.5)
        by = round(self.center_y - btn_h * 0.5)
        btn_w = round(btn_w)
        btn_h = round(btn_h)

        theme_id = settings_manager.theme
        is_light = (theme_id == "light")
        pressed = self.is_pressed and not self.disabled
        meta = panel_button_assets.DOWN_META if pressed else panel_button_assets.UP_META

        if is_light:
            key_tex = self._down_light if pressed else self._up_light
        elif theme_id == "green":
            key_tex = self._down_green if pressed else self._up_green
        else:
            key_tex = self._down_dark if pressed else self._up_dark

        r, g, b, _ = self._active_glow()
        lit = (pressed or self.is_active) and not self.disabled

        with self.canvas:
            # 1. Клавиша пэда (без лишней чёрной обводки, как в аккордах и метрономе)
            Color(1, 1, 1, 0.55 if self.disabled else 1.0)
            Rectangle(texture=key_tex, pos=(bx, by), size=(btn_w, btn_h))

            # 2. Неоновый контур-световод по периметру клавиши
            rx_n, ry_n, rw_n, rh_n = meta["rim_box_norm"]
            rim_x = bx + rx_n * btn_w
            rim_y = by + ry_n * btn_h
            rim_w = rw_n * btn_w
            rim_h = rh_n * btn_h
            rim_r = meta["rim_radius_norm"] * btn_h

            if self.disabled:
                Color(0.45, 0.48, 0.50, 0.14)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 24), width=dp(0.9))
            elif lit:
                Color(r, g, b, 0.28)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 24), width=dp(2.4))
                Color(min(1.0, r + 0.18), min(1.0, g + 0.18), min(1.0, b + 0.18), 0.95)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 24), width=dp(1.2))
            else:
                Color(r, g, b, 0.24 if is_light else 0.20)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 24), width=dp(1.0))

            # 3. Крупная центральная гравировка иконки
            ico_tex = self._icon_textures.get(self.icon_key)
            if ico_tex is not None:
                icx = bx + btn_w * 0.5
                icy = by + meta["center_y_norm"] * btn_h
                ico_size = round(min(btn_w, btn_h) * 0.56)

                if not self.disabled:
                    if is_light:
                        Color(1, 1, 1, 0.70)
                    else:
                        Color(0, 0, 0, 0.55)
                    Rectangle(
                        texture=ico_tex,
                        pos=(round(icx - ico_size * 0.5), round(icy - ico_size * 0.5 - dp(1.1))),
                        size=(ico_size, ico_size),
                    )

                if lit:
                    Color(r, g, b, 0.26)
                    glow_s = round(ico_size * 1.12)
                    Rectangle(
                        texture=ico_tex,
                        pos=(round(icx - glow_s * 0.5), round(icy - glow_s * 0.5)),
                        size=(glow_s, glow_s),
                    )

                if self.disabled:
                    Color(0.45, 0.48, 0.50, 0.35)
                elif lit:
                    Color(min(1.0, r + 0.22), min(1.0, g + 0.22), min(1.0, b + 0.22), 0.98)
                else:
                    if is_light:
                        Color(0.22, 0.26, 0.24, 0.85)
                    else:
                        Color(0.84, 0.87, 0.90, 0.84)

                Rectangle(
                    texture=ico_tex,
                    pos=(round(icx - ico_size * 0.5), round(icy - ico_size * 0.5)),
                    size=(ico_size, ico_size),
                )