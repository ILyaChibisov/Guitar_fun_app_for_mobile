# songs_utils/button_widget.py
import base64
import io

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Line, Rectangle
from kivy.metrics import dp
from kivy.properties import BooleanProperty, ListProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.widget import Widget

from data.songs import panel_button_assets
from state.settings_state import settings_state as settings_manager


class SongsPanelButton(ButtonBehavior, Widget):
    """Студийный триггер-пэд (MPC / Elektron стиль) с неоновым контуром и HD-иконкой."""

    icon_key = StringProperty("chords")
    action_name = StringProperty("")
    is_active = BooleanProperty(False)
    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.88, 0.28, 1.0])
    custom_glow_color = ListProperty([])

    _textures_loaded = False
    _panel_dark_div = None
    _panel_light_div = None
    _panel_dark_open = None
    _panel_light_open = None

    _well_dark = None
    _up_dark = None
    _down_dark = None
    _well_light = None
    _up_light = None
    _down_light = None
    _icon_textures = {}

    @classmethod
    def _ensure_textures(cls):
        if cls._textures_loaded:
            return

        def _load_b64(b64_str):
            return CoreImage(io.BytesIO(base64.b64decode(b64_str)), ext="png").texture

        cls._panel_dark_div = _load_b64(panel_button_assets.PANEL_DARK_B64)
        cls._panel_light_div = _load_b64(panel_button_assets.PANEL_LIGHT_B64)
        cls._panel_dark_open = _load_b64(panel_button_assets.PANEL_DARK_OPEN_B64)
        cls._panel_light_open = _load_b64(panel_button_assets.PANEL_LIGHT_OPEN_B64)

        cls._well_dark = _load_b64(panel_button_assets.WELL_DARK_B64)
        cls._up_dark = _load_b64(panel_button_assets.KEY_UP_DARK_B64)
        cls._down_dark = _load_b64(panel_button_assets.KEY_DOWN_DARK_B64)

        cls._well_light = _load_b64(panel_button_assets.WELL_LIGHT_B64)
        cls._up_light = _load_b64(panel_button_assets.KEY_UP_LIGHT_B64)
        cls._down_light = _load_b64(panel_button_assets.KEY_DOWN_LIGHT_B64)

        for name, b64_str in panel_button_assets.ICONS_PNG_BASE64.items():
            cls._icon_textures[name] = _load_b64(b64_str)

        cls._textures_loaded = True

    @classmethod
    def get_chassis_texture(cls, theme_id, with_dividers=True):
        cls._ensure_textures()
        is_light = (theme_id == "light")
        if with_dividers:
            return cls._panel_light_div if is_light else cls._panel_dark_div
        return cls._panel_light_open if is_light else cls._panel_dark_open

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

        is_light = settings_manager.theme == "light"
        pressed = self.is_pressed and not self.disabled
        meta = panel_button_assets.DOWN_META if pressed else panel_button_assets.UP_META

        if is_light:
            well_tex = self._well_light
            key_tex = self._down_light if pressed else self._up_light
        else:
            well_tex = self._well_dark
            key_tex = self._down_dark if pressed else self._up_dark

        r, g, b, _ = self._active_glow()
        lit = (pressed or self.is_active) and not self.disabled

        with self.canvas:
            # 1. Гнездо пэда
            Color(1, 1, 1, 0.55 if self.disabled else 1.0)
            Rectangle(texture=well_tex, pos=(bx, by), size=(btn_w, btn_h))

            # 2. Клавиша пэда
            Rectangle(texture=key_tex, pos=(bx, by), size=(btn_w, btn_h))

            # 3. Неоновый контур-световод (Light-Pipe Rim) по периметру клавиши
            rx_n, ry_n, rw_n, rh_n = meta["rim_box_norm"]
            rim_x = bx + rx_n * btn_w
            rim_y = by + ry_n * btn_h
            rim_w = rw_n * btn_w
            rim_h = rh_n * btn_h
            rim_r = meta["rim_radius_norm"] * btn_h

            if self.disabled:
                Color(0.45, 0.48, 0.50, 0.14)
                Line(
                    rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r),
                    width=dp(0.9),
                )
            elif lit:
                # Внешний мягкий ореол световода
                Color(r, g, b, 0.28)
                Line(
                    rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r),
                    width=dp(2.4),
                )
                # Яркая неоновая жила световода
                Color(
                    min(1.0, r + 0.18),
                    min(1.0, g + 0.18),
                    min(1.0, b + 0.18),
                    0.95,
                )
                Line(
                    rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r),
                    width=dp(1.2),
                )
            else:
                # В дежурном режиме — тонкий приглушённый контур цветом функции
                Color(r, g, b, 0.26 if is_light else 0.24)
                Line(
                    rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r),
                    width=dp(1.0),
                )

            # 4. Крупная центральная гравировка иконки
            ico_tex = self._icon_textures.get(self.icon_key)
            if ico_tex is not None:
                icx = bx + btn_w * 0.5
                icy = by + meta["center_y_norm"] * btn_h
                ico_size = round(min(btn_w, btn_h) * 0.52)

                # Фаска / тень гравировки
                if not self.disabled:
                    if is_light:
                        Color(1, 1, 1, 0.70)
                        Rectangle(
                            texture=ico_tex,
                            pos=(round(icx - ico_size * 0.5), round(icy - ico_size * 0.5 - dp(1))),
                            size=(ico_size, ico_size),
                        )
                    else:
                        Color(0, 0, 0, 0.55)
                        Rectangle(
                            texture=ico_tex,
                            pos=(round(icx - ico_size * 0.5), round(icy - ico_size * 0.5 - dp(1.2))),
                            size=(ico_size, ico_size),
                        )

                # Свечение иконки при нажатии / активности
                if lit:
                    Color(r, g, b, 0.26)
                    glow_s = round(ico_size * 1.12)
                    Rectangle(
                        texture=ico_tex,
                        pos=(round(icx - glow_s * 0.5), round(icy - glow_s * 0.5)),
                        size=(glow_s, glow_s),
                    )

                # Основная заливка иконки
                if self.disabled:
                    Color(0.45, 0.48, 0.50, 0.35)
                elif lit:
                    Color(
                        min(1.0, r + 0.22),
                        min(1.0, g + 0.22),
                        min(1.0, b + 0.22),
                        0.98,
                    )
                else:
                    if is_light:
                        Color(0.22, 0.26, 0.24, 0.85)
                    else:
                        Color(0.84, 0.87, 0.90, 0.82)

                Rectangle(
                    texture=ico_tex,
                    pos=(round(icx - ico_size * 0.5), round(icy - ico_size * 0.5)),
                    size=(ico_size, ico_size),
                )