# promo_utils/promo_widget.py
import base64
import io

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.text import Label as CoreLabel
from kivy.graphics import Color, InstructionGroup, Line, Rectangle
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, ListProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDIconButton
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDIcon

from songs_alfa_utils.menu_widget import (
    _draw_crisp_hardware_key,
    draw_songs_bay_rim,
    draw_songs_screws,
)
from state.settings_state import settings_state as settings_manager

try:
    from data.promo import promo_assets
    if getattr(promo_assets, "PANEL_RATIO", "") != "960x520_v2":
        raise ImportError("Outdated promo_assets ratio")
except ImportError:
    from promo_utils.promo_generator import save_promo_assets
    save_promo_assets()
    from data.promo import promo_assets


def get_promo_theme_palette(theme_id):
    """Единая палитра промокода под все 3 темы (green, dark, light)."""
    if theme_id == "light":
        return {
            "accent": [0.08, 0.58, 0.30, 1.0],
            "text_primary": [0.10, 0.16, 0.13, 1.0],
            "text_secondary": [0.32, 0.40, 0.36, 0.94],
            "hint": [0.42, 0.48, 0.45, 0.90],
        }
    elif theme_id == "dark":
        return {
            "accent": [1.0, 0.52, 0.04, 1.0],
            "text_primary": [0.96, 0.97, 0.98, 1.0],
            "text_secondary": [0.70, 0.74, 0.78, 0.88],
            "hint": [0.56, 0.60, 0.64, 0.82],
        }
    return {
        "accent": [0.18, 0.92, 0.40, 1.0],
        "text_primary": [0.94, 0.99, 0.96, 1.0],
        "text_secondary": [0.68, 0.82, 0.74, 0.88],
        "hint": [0.54, 0.68, 0.60, 0.82],
    }


class StudioPromoPanel(MDBoxLayout):
    """Студийная рэковая карточка экрана промокода с векторными винтами и тонкой рамкой ниши."""

    _dark_tex = None
    _green_tex = None
    _light_tex = None

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.padding = [dp(28), dp(22), dp(28), dp(22)]
        self.spacing = dp(12)

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)

        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

        if StudioPromoPanel._dark_tex is None:
            StudioPromoPanel._dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(promo_assets.PANEL_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioPromoPanel._green_tex = CoreImage(
                io.BytesIO(base64.b64decode(promo_assets.PANEL_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioPromoPanel._light_tex = CoreImage(
                io.BytesIO(base64.b64decode(promo_assets.PANEL_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        self.bind(pos=self._redraw, size=self._redraw)
        self.update_theme_colors()

    def update_theme_colors(self):
        self._redraw()

    def _redraw(self, *args):
        self.canvas.before.clear()
        self._rim_group.clear()
        self._screws_group.clear()

        if self.width <= 10 or self.height <= 10:
            return

        theme_id = settings_manager.theme
        if theme_id == "light":
            tex = self._light_tex
        elif theme_id == "green":
            tex = self._green_tex
        else:
            tex = self._dark_tex

        with self.canvas.before:
            Color(1, 1, 1, 1)
            Rectangle(texture=tex, pos=self.pos, size=self.size)

        # Координаты внутренней ниши (960x520: стойки по 54px, отступы сверху/снизу 26px)
        bay_x = self.x + self.width * (54.0 / 960.0)
        bay_w = self.width * (852.0 / 960.0)
        bay_y = self.y + self.height * (26.0 / 520.0)
        bay_h = self.height * (468.0 / 520.0)

        draw_songs_bay_rim(self._rim_group, [(bay_x, bay_y, bay_w, bay_h, dp(9))], theme_id)
        draw_songs_screws(self._screws_group, self.x, self.y, self.width, self.height, theme_id)


class StudioPromoInput(FloatLayout):
    """Утопленное рэковое поле ввода промокода с плавной векторной рамкой."""

    _in_dark_tex = None
    _in_green_tex = None
    _in_light_tex = None

    def __init__(self, hint_text="Например: GUITAR20", on_validate=None, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (1, None)
        self.height = dp(50)

        if StudioPromoInput._in_dark_tex is None:
            StudioPromoInput._in_dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(promo_assets.INPUT_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioPromoInput._in_green_tex = CoreImage(
                io.BytesIO(base64.b64decode(promo_assets.INPUT_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioPromoInput._in_light_tex = CoreImage(
                io.BytesIO(base64.b64decode(promo_assets.INPUT_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        with self.canvas.before:
            Color(1, 1, 1, 1)
            self._well_rect = Rectangle(
                texture=self._in_dark_tex,
                pos=self.pos,
                size=self.size,
            )

        with self.canvas.after:
            self._border_col = Color(0.18, 0.92, 0.40, 0.45)
            self._border_line = Line(
                rounded_rectangle=(self.x + dp(2), self.y + dp(2), self.width - dp(4), self.height - dp(4), dp(9), 64),
                width=dp(0.9),
            )

        self.inner_box = MDBoxLayout(
            orientation="horizontal",
            size_hint=(1, 1),
            pos_hint={"x": 0, "y": 0},
            padding=[dp(14), dp(4), dp(8), dp(4)],
            spacing=dp(10),
        )

        self.icon_widget = MDIcon(
            icon="tag-outline",
            font_size=sp(20),
            halign="center",
            valign="middle",
            size_hint=(None, 1),
            width=dp(24),
            theme_text_color="Custom",
        )

        self.text_input = TextInput(
            hint_text=hint_text,
            multiline=False,
            size_hint=(1, 1),
            font_size=sp(15.5),
            background_color=[0, 0, 0, 0],
            background_normal="",
            background_active="",
            padding=[0, dp(10), 0, dp(10)],
            write_tab=False,
            use_bubble=False,
            use_handles=False,
            allow_copy=True,
        )
        if on_validate:
            self.text_input.bind(on_text_validate=on_validate)
        self.text_input.bind(
            text=self._on_text_change,
            focus=self._on_focus_change,
            height=self._center_text,
            line_height=self._center_text,
        )

        self.clear_wrapper = MDCard(
            size_hint=(None, None),
            size=(dp(28), dp(28)),
            radius=[dp(14)] * 4,
            md_bg_color=[0, 0, 0, 0],
            elevation=0,
            pos_hint={"center_y": 0.5},
            opacity=0,
            disabled=True,
        )
        self.clear_btn = MDIconButton(
            icon="close-circle-outline",
            size_hint=(1, 1),
            theme_icon_color="Custom",
            md_bg_color=[0, 0, 0, 0],
            on_release=self._on_clear_pressed,
            ripple_scale=0,
        )
        self.clear_wrapper.add_widget(self.clear_btn)

        self.inner_box.add_widget(self.icon_widget)
        self.inner_box.add_widget(self.text_input)
        self.inner_box.add_widget(self.clear_wrapper)
        self.add_widget(self.inner_box)

        self.bind(pos=self._sync_canvas, size=self._sync_canvas)
        self.update_theme_colors()

    @property
    def text(self):
        return self.text_input.text

    @text.setter
    def text(self, val):
        self.text_input.text = val

    @property
    def hint_text(self):
        return self.text_input.hint_text

    @hint_text.setter
    def hint_text(self, val):
        self.text_input.hint_text = val

    @property
    def focus(self):
        return self.text_input.focus

    @focus.setter
    def focus(self, val):
        self.text_input.focus = val

    def _center_text(self, *args):
        pad_y = max(0.0, (self.text_input.height - self.text_input.line_height) * 0.5)
        self.text_input.padding = [0, pad_y, 0, pad_y]

    def _sync_canvas(self, *args):
        self._well_rect.pos = self.pos
        self._well_rect.size = self.size
        inset = dp(2)
        self._border_line.rounded_rectangle = (
            self.x + inset,
            self.y + inset,
            max(dp(4), self.width - inset * 2),
            max(dp(4), self.height - inset * 2),
            dp(9),
            64,
        )
        self._center_text()

    def _on_text_change(self, inst, val):
        if val.strip():
            self.clear_wrapper.opacity = 1
            self.clear_wrapper.disabled = False
        else:
            self.clear_wrapper.opacity = 0
            self.clear_wrapper.disabled = True

    def _on_clear_pressed(self, *args):
        self.text_input.text = ""
        self.clear_wrapper.opacity = 0
        self.clear_wrapper.disabled = True
        self.text_input.focus = True

    def _on_focus_change(self, inst, focused):
        pal = get_promo_theme_palette(settings_manager.theme)
        r, g, b, _ = pal["accent"]
        if focused:
            self._border_col.rgba = (r, g, b, 0.88)
            self._border_line.width = dp(1.2)
            self.icon_widget.text_color = pal["accent"]
        else:
            self._border_col.rgba = (r, g, b, 0.45)
            self._border_line.width = dp(0.85)
            self.icon_widget.text_color = pal["text_secondary"]

    def update_theme_colors(self):
        theme_id = settings_manager.theme
        pal = get_promo_theme_palette(theme_id)
        if theme_id == "light":
            self._well_rect.texture = self._in_light_tex
        elif theme_id == "green":
            self._well_rect.texture = self._in_green_tex
        else:
            self._well_rect.texture = self._in_dark_tex
        self.text_input.foreground_color = pal["text_primary"]
        self.text_input.hint_text_color = pal["hint"]
        self.text_input.cursor_color = pal["accent"]
        self.clear_btn.icon_color = pal["accent"]
        self._on_focus_change(self.text_input, self.text_input.focus)


class StudioPromoActionButton(ButtonBehavior, Widget):
    """Аппаратная металлическая кнопка активации промокода."""

    text = StringProperty("Активировать")
    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.92, 0.40, 1.0])

    def __init__(self, text="Активировать", on_release=None, **kwargs):
        super().__init__(**kwargs)
        self.text = text
        self._callback = on_release
        self.size_hint = (1, None)
        self.height = dp(50)

        self.bind(
            pos=self.update_canvas,
            size=self.update_canvas,
            text=self.update_canvas,
            is_pressed=self.update_canvas,
            accent_color=self.update_canvas,
            disabled=self.update_canvas,
        )
        self.update_theme_colors()

    def update_theme_colors(self):
        pal = get_promo_theme_palette(settings_manager.theme)
        self.accent_color = pal["accent"]
        self.update_canvas()

    def on_press(self):
        if self.disabled:
            return
        Clock.unschedule(self._reset_press)
        self.is_pressed = True

    def on_release(self):
        if self.disabled:
            return
        Clock.schedule_once(self._reset_press, 0.14)
        if self._callback:
            self._callback(self)

    def _reset_press(self, dt):
        self.is_pressed = False

    def update_canvas(self, *args):
        self.canvas.clear()
        if self.width <= 4 or self.height <= 4:
            return

        is_light = settings_manager.theme == "light"
        c = list(self.accent_color)
        r, g, b = float(c[0]), float(c[1]), float(c[2])

        kx, ky, kw, kh = _draw_crisp_hardware_key(
            self.canvas,
            self.x,
            self.y,
            self.width,
            self.height,
            radius=dp(11),
            is_light=is_light,
            pressed=self.is_pressed,
            r=r,
            g=g,
            b=b,
            lit_rim=not self.disabled,
        )

        with self.canvas:
            alpha = 0.45 if self.disabled else 1.0
            txt_col = (
                (0.06, 0.50, 0.24, alpha)
                if is_light
                else (min(1.0, r + 0.28), min(1.0, g + 0.28), min(1.0, b + 0.28), alpha)
            )
            lbl = CoreLabel(text=self.text, font_size=sp(15.5), bold=True, color=txt_col)
            lbl.refresh()
            tex = lbl.texture
            if tex:
                tcx = kx + kw * 0.5
                tcy = ky + kh * 0.5
                Color(1, 1, 1, 1)
                Rectangle(
                    texture=tex,
                    pos=(round(tcx - tex.width * 0.5), round(tcy - tex.height * 0.5)),
                    size=tex.size,
                )