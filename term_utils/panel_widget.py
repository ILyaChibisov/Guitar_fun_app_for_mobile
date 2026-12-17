# term_utils/panel_widget.py
import base64
import io

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp
from kivy.properties import BooleanProperty, ListProperty, NumericProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.widget import Widget

from songs_utils.button_widget import draw_songs_panel_chassis_decor
from state.settings_state import settings_state as settings_manager

try:
    from data.term import term_panel_assets
    _ = term_panel_assets.PANEL_META
except (ImportError, AttributeError):
    from term_utils.panel_generator import save_term_panel_assets
    save_term_panel_assets()
    from data.term import term_panel_assets


def draw_term_panel_chassis_decor(canvas_group, x, y, w, h, theme_id="dark"):
    """Рисует цветную векторную обводку внутренней шахты и 4 круглых винта консоли термина."""
    draw_songs_panel_chassis_decor(canvas_group, x, y, w, h, theme_id=theme_id)


class TermPanelFader(Widget):
    """Студийный фейдер масштаба шрифта для боковой панели словаря."""

    value = NumericProperty(3.0)
    min_value = NumericProperty(0.0)
    max_value = NumericProperty(9.0)
    step = NumericProperty(1.0)
    accent_color = ListProperty([0.22, 0.85, 0.48, 1.0])

    _track_tex = None
    _knob_tex = None

    def __init__(self, min_value=0, max_value=9, value=3, step=1, **kwargs):
        super().__init__(**kwargs)
        self.min_value = float(min_value)
        self.max_value = float(max_value)
        self.value = float(value)
        self.step = float(step)
        self.is_dragging = False
        self._travel_y1 = 0.0
        self._travel_y2 = 1.0

        if TermPanelFader._track_tex is None:
            raw_t = base64.b64decode(term_panel_assets.TRACK_PNG_BASE64)
            TermPanelFader._track_tex = CoreImage(io.BytesIO(raw_t), ext="png", mipmap=True).texture
        if TermPanelFader._knob_tex is None:
            raw_k = base64.b64decode(term_panel_assets.KNOB_PNG_BASE64)
            TermPanelFader._knob_tex = CoreImage(io.BytesIO(raw_k), ext="png", mipmap=True).texture

        self.bind(
            pos=self.update_canvas,
            size=self.update_canvas,
            value=self.update_canvas,
            accent_color=self.update_canvas,
        )

    def _get_percentage(self):
        span = max(1e-6, self.max_value - self.min_value)
        return max(0.0, min(1.0, (self.value - self.min_value) / span))

    def update_canvas(self, *args):
        self.canvas.clear()
        if self.width <= 4 or self.height <= 4:
            return

        tw_src, _ = term_panel_assets.TRACK_SIZE
        kw_src, kh_src = term_panel_assets.KNOB_SIZE
        t_meta = term_panel_assets.TRACK_META
        k_meta = term_panel_assets.KNOB_META

        track_h = self.height
        track_w = min(self.width, dp(46))
        tx = self.center_x - track_w * 0.5
        ty = self.center_y - track_h * 0.5

        sx1_n, sx2_n = t_meta["slot_x_norm"]
        sy1_n, _ = t_meta["slot_y_norm"]
        ty1_n, ty2_n = t_meta["travel_y_norm"]

        slot_x = tx + sx1_n * track_w
        slot_w = (sx2_n - sx1_n) * track_w
        slot_y1 = ty + sy1_n * track_h

        self._travel_y1 = ty + ty1_n * track_h
        self._travel_y2 = ty + ty2_n * track_h

        pct = self._get_percentage()
        knob_center_y = self._travel_y1 + pct * (self._travel_y2 - self._travel_y1)

        scale = track_w / tw_src
        knob_w = kw_src * scale
        knob_h = kh_src * scale
        knob_x = self.center_x - knob_w * 0.5
        knob_y = knob_center_y - k_meta["knob_center_y_norm"] * knob_h

        r, g, b, _ = self.accent_color
        fill_top = max(slot_y1, knob_center_y)
        fill_h = max(0.0, fill_top - slot_y1)
        slot_rad = slot_w * 0.5

        with self.canvas:
            Color(1, 1, 1, 1)
            Rectangle(texture=self._track_tex, pos=(tx, ty), size=(track_w, track_h))

            if fill_h > dp(1.5):
                Color(r, g, b, 0.28)
                RoundedRectangle(
                    pos=(slot_x - dp(1), slot_y1),
                    size=(slot_w + dp(2), fill_h),
                    radius=[slot_rad],
                    segments=16,
                )
                Color(r, g, b, 0.96)
                RoundedRectangle(
                    pos=(slot_x + dp(0.6), slot_y1 + dp(0.6)),
                    size=(max(dp(1.5), slot_w - dp(1.2)), max(dp(1.5), fill_h - dp(0.6))),
                    radius=[slot_rad * 0.85],
                    segments=16,
                )

            Color(1, 1, 1, 1)
            Rectangle(texture=self._knob_tex, pos=(knob_x, knob_y), size=(knob_w, knob_h))

            lx_n, ly_n, lw_n, lh_n = k_meta["led_box_norm"]
            led_x = knob_x + lx_n * knob_w
            led_y = knob_y + ly_n * knob_h
            led_w = lw_n * knob_w
            led_h = lh_n * knob_h

            Color(min(1.0, r + 0.2), min(1.0, g + 0.2), min(1.0, b + 0.2), 1.0)
            RoundedRectangle(
                pos=(led_x, led_y),
                size=(led_w, led_h),
                radius=[dp(1.5)],
                segments=12,
            )

    def _y_to_value(self, touch_y):
        span_px = max(1.0, self._travel_y2 - self._travel_y1)
        pct = max(0.0, min(1.0, (touch_y - self._travel_y1) / span_px))
        raw = self.min_value + pct * (self.max_value - self.min_value)
        stepped = round(raw / self.step) * self.step
        return max(self.min_value, min(self.max_value, stepped))

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            self.is_dragging = True
            self.value = self._y_to_value(touch.y)
            return True
        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        if self.is_dragging:
            self.value = self._y_to_value(touch.y)
            return True
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        if self.is_dragging:
            self.is_dragging = False
            return True
        return super().on_touch_up(touch)


class TermPanelButton(ButtonBehavior, Widget):
    """Студийный триггер-пэд (галочка подтверждения) без чёрной обводки, с неоновым световодом."""

    is_active = BooleanProperty(False)
    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.22, 0.88, 0.48, 1.0])

    _textures_loaded = False
    _panel_dark = None
    _panel_green = None
    _panel_light = None
    _well_dark = None
    _up_dark = None
    _down_dark = None
    _well_green = None
    _up_green = None
    _down_green = None
    _well_light = None
    _up_light = None
    _down_light = None
    _back_icon = None

    @classmethod
    def _ensure_textures(cls):
        if cls._textures_loaded:
            return

        def _load(b64_str):
            return CoreImage(io.BytesIO(base64.b64decode(b64_str)), ext="png", mipmap=True).texture

        cls._panel_dark = _load(term_panel_assets.PANEL_DARK_B64)
        cls._panel_green = _load(getattr(term_panel_assets, "PANEL_GREEN_B64", term_panel_assets.PANEL_DARK_B64))
        cls._panel_light = _load(term_panel_assets.PANEL_LIGHT_B64)

        cls._well_dark = _load(term_panel_assets.WELL_DARK_B64)
        cls._up_dark = _load(term_panel_assets.KEY_UP_DARK_B64)
        cls._down_dark = _load(term_panel_assets.KEY_DOWN_DARK_B64)

        cls._well_green = _load(getattr(term_panel_assets, "WELL_GREEN_B64", term_panel_assets.WELL_DARK_B64))
        cls._up_green = _load(getattr(term_panel_assets, "KEY_UP_GREEN_B64", term_panel_assets.KEY_UP_DARK_B64))
        cls._down_green = _load(getattr(term_panel_assets, "KEY_DOWN_GREEN_B64", term_panel_assets.KEY_DOWN_DARK_B64))

        cls._well_light = _load(term_panel_assets.WELL_LIGHT_B64)
        cls._up_light = _load(term_panel_assets.KEY_UP_LIGHT_B64)
        cls._down_light = _load(term_panel_assets.KEY_DOWN_LIGHT_B64)

        cls._back_icon = _load(term_panel_assets.BACK_ICON_B64)
        cls._textures_loaded = True

    @classmethod
    def get_chassis_texture(cls, theme_id):
        cls._ensure_textures()
        if theme_id == "light":
            return cls._panel_light
        if theme_id == "green":
            return cls._panel_green
        return cls._panel_dark

    def __init__(self, on_click=None, **kwargs):
        super().__init__(**kwargs)
        self._callback = on_click
        if "size_hint" not in kwargs and "size_hint_y" not in kwargs:
            self.size_hint = (1, 1)

        self._ensure_textures()
        self.bind(
            pos=self.update_canvas,
            size=self.update_canvas,
            is_active=self.update_canvas,
            is_pressed=self.update_canvas,
            accent_color=self.update_canvas,
        )
        self.update_theme_colors()

    def update_theme_colors(self):
        self.accent_color = [0.22, 0.88, 0.48, 1.0]
        self.update_canvas()

    def on_press(self):
        Clock.unschedule(self._reset_press)
        self.is_pressed = True

    def on_release(self):
        Clock.schedule_once(self._reset_press, 0.14)
        if self._callback:
            self._callback()

    def _reset_press(self, dt):
        self.is_pressed = False

    def update_canvas(self, *args):
        self.canvas.clear()
        if self.width <= 4 or self.height <= 4:
            return

        bw_src, bh_src = term_panel_assets.BUTTON_SIZE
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
        pressed = self.is_pressed
        meta = term_panel_assets.DOWN_META if pressed else term_panel_assets.UP_META

        if is_light:
            key_tex = self._down_light if pressed else self._up_light
        elif theme_id == "green":
            key_tex = self._down_green if pressed else self._up_green
        else:
            key_tex = self._down_dark if pressed else self._up_dark

        r, g, b, _ = self.accent_color
        lit = pressed or self.is_active

        with self.canvas:
            # 1. Клавиша пэда (без чёрной внешней обводки, как в аккордах и песнях)
            Color(1, 1, 1, 1)
            Rectangle(texture=key_tex, pos=(bx, by), size=(btn_w, btn_h))

            # 2. Неоновый контур-световод по периметру клавиши
            rx_n, ry_n, rw_n, rh_n = meta["rim_box_norm"]
            rim_x = bx + rx_n * btn_w
            rim_y = by + ry_n * btn_h
            rim_w = rw_n * btn_w
            rim_h = rh_n * btn_h
            rim_r = meta["rim_radius_norm"] * btn_h

            if lit:
                Color(r, g, b, 0.28)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 24), width=dp(2.4))
                Color(min(1.0, r + 0.18), min(1.0, g + 0.18), min(1.0, b + 0.18), 0.95)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 24), width=dp(1.2))
            else:
                Color(r, g, b, 0.26 if is_light else 0.24)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 24), width=dp(1.0))

            # 3. Центральная гравировка иконки
            if self._back_icon is not None:
                icx = bx + btn_w * 0.5
                icy = by + meta["center_y_norm"] * btn_h
                ico_size = round(min(btn_w, btn_h) * 0.52)

                if is_light:
                    Color(1, 1, 1, 0.70)
                else:
                    Color(0, 0, 0, 0.55)
                Rectangle(
                    texture=self._back_icon,
                    pos=(round(icx - ico_size * 0.5), round(icy - ico_size * 0.5 - dp(1.1))),
                    size=(ico_size, ico_size),
                )

                if lit:
                    Color(r, g, b, 0.26)
                    glow_s = round(ico_size * 1.12)
                    Rectangle(
                        texture=self._back_icon,
                        pos=(round(icx - glow_s * 0.5), round(icy - glow_s * 0.5)),
                        size=(glow_s, glow_s),
                    )
                    Color(min(1.0, r + 0.22), min(1.0, g + 0.22), min(1.0, b + 0.22), 0.98)
                else:
                    Color(0.22, 0.26, 0.24, 0.85) if is_light else Color(0.84, 0.87, 0.90, 0.82)

                Rectangle(
                    texture=self._back_icon,
                    pos=(round(icx - ico_size * 0.5), round(icy - ico_size * 0.5)),
                    size=(ico_size, ico_size),
                )