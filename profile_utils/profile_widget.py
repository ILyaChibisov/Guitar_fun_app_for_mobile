# profile_utils/profile_widget.py
import base64
import io

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.text import Label as CoreLabel
from kivy.graphics import Color, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, ListProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDIcon, MDLabel

from songs_alfa_utils.menu_widget import _draw_crisp_hardware_key
from state.settings_state import settings_state as settings_manager

try:
    from data.profile import profile_assets
    if not hasattr(profile_assets, "PROFILE_RACK_META"):
        raise ImportError("Old profile_assets format")
except ImportError:
    from profile_utils.profile_generator import save_profile_assets
    save_profile_assets()
    import importlib
    from data.profile import profile_assets
    importlib.reload(profile_assets)


def get_profile_palette(theme_id):
    if theme_id == "light":
        return {
            "accent": [0.08, 0.58, 0.30, 1.0],
            "text_primary": [0.10, 0.16, 0.13, 1.0],
            "text_secondary": [0.34, 0.42, 0.38, 0.92],
            "well_bg": [0.87, 0.90, 0.89, 1.0],
            "well_line": [0.42, 0.54, 0.48, 0.58],
            "well_focus": [0.08, 0.58, 0.30, 0.95],
            "cell_bg": [0.89, 0.92, 0.91, 0.95],
            "cell_line": [0.48, 0.58, 0.53, 0.42],
            "divider": [0.10, 0.52, 0.28, 0.26],
            "hint_color": [0.45, 0.52, 0.49, 0.85],
            "danger": [0.85, 0.22, 0.22, 1.0],
            "warning": [0.90, 0.48, 0.08, 1.0],
            "success": [0.08, 0.62, 0.32, 1.0],
        }
    elif theme_id == "dark":
        return {
            "accent": [1.0, 0.52, 0.04, 1.0],
            "text_primary": [0.96, 0.97, 0.98, 1.0],
            "text_secondary": [0.66, 0.70, 0.75, 0.88],
            "well_bg": [0.05, 0.06, 0.08, 0.96],
            "well_line": [0.30, 0.34, 0.39, 0.55],
            "well_focus": [1.0, 0.52, 0.04, 0.95],
            "cell_bg": [0.07, 0.08, 0.11, 0.92],
            "cell_line": [0.26, 0.30, 0.35, 0.48],
            "divider": [1.0, 0.52, 0.04, 0.22],
            "hint_color": [0.50, 0.54, 0.60, 0.85],
            "danger": [0.96, 0.30, 0.30, 1.0],
            "warning": [1.0, 0.62, 0.12, 1.0],
            "success": [0.22, 0.84, 0.42, 1.0],
        }
    return {
        "accent": [0.18, 0.92, 0.40, 1.0],
        "text_primary": [0.94, 0.99, 0.96, 1.0],
        "text_secondary": [0.64, 0.80, 0.72, 0.88],
        "well_bg": [0.04, 0.07, 0.06, 0.96],
        "well_line": [0.20, 0.44, 0.32, 0.58],
        "well_focus": [0.18, 0.92, 0.40, 0.95],
        "cell_bg": [0.06, 0.10, 0.08, 0.92],
        "cell_line": [0.18, 0.38, 0.28, 0.48],
        "divider": [0.18, 0.92, 0.40, 0.22],
        "hint_color": [0.46, 0.64, 0.55, 0.85],
        "danger": [0.96, 0.32, 0.32, 1.0],
        "warning": [1.0, 0.64, 0.14, 1.0],
        "success": [0.18, 0.92, 0.40, 1.0],
    }


class StudioProfileRackBox(MDBoxLayout):
    """Отдельный рэковый модуль с металлической рамкой и 4 винтами (preset: TOP | MID | BOT)."""

    _tex_cache = {}

    def __init__(self, preset="TOP", **kwargs):
        super().__init__(**kwargs)
        self.preset = preset.upper()
        self.orientation = "vertical"
        self.padding = [dp(17), dp(10), dp(17), dp(10)]
        self.spacing = dp(6)

        self._ensure_textures()
        self.bind(pos=self._redraw, size=self._redraw)
        self.update_theme_colors()

    @classmethod
    def _ensure_textures(cls):
        if cls._tex_cache:
            return
        for p in ("TOP", "MID", "BOT"):
            for th in ("DARK", "GREEN", "LIGHT"):
                attr = f"PANEL_{p}_{th}_B64"
                b64_data = getattr(profile_assets, attr, None)
                if b64_data:
                    cls._tex_cache[(p, th.lower())] = CoreImage(
                        io.BytesIO(base64.b64decode(b64_data)), ext="png"
                    ).texture

    def update_theme_colors(self):
        self._redraw()

    def _redraw(self, *args):
        self.canvas.before.clear()
        self.canvas.after.clear()
        if self.width <= 10 or self.height <= 10:
            return

        theme_id = settings_manager.theme
        if theme_id not in ("light", "green", "dark"):
            theme_id = "dark"
        pal = get_profile_palette(theme_id)
        tex = self._tex_cache.get((self.preset, theme_id))
        if not tex:
            return

        meta = profile_assets.PROFILE_RACK_META.get(self.preset, profile_assets.PROFILE_PANEL_META)
        bx_n, by_n, bw_n, bh_n = meta["bay_box_norm"]
        bx = self.x + bx_n * self.width
        by = self.y + by_n * self.height
        bw = bw_n * self.width
        bh = bh_n * self.height
        br = meta["bay_radius_norm"] * self.height
        r, g, b, _ = pal["accent"]

        with self.canvas.before:
            Color(1, 1, 1, 1)
            Rectangle(texture=tex, pos=self.pos, size=self.size)

        with self.canvas.after:
            Color(r, g, b, 0.28 if theme_id != "light" else 0.36)
            Line(rounded_rectangle=(bx, by, bw, bh, br), width=dp(1.05))


class StudioProfileConsole(StudioProfileRackBox):
    """Обратная совместимость с прежним именем."""

    def __init__(self, **kwargs):
        super().__init__(preset="TOP", **kwargs)


class StudioProfileDivider(Widget):
    """Неоновый разделитель секций внутри рэкового блока."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (1, None)
        self.height = dp(2)
        self.bind(pos=self._redraw, size=self._redraw)

    def _redraw(self, *args):
        self.canvas.clear()
        if self.width <= 10:
            return
        pal = get_profile_palette(settings_manager.theme)
        r, g, b, a = pal["divider"]
        with self.canvas:
            Color(r, g, b, a)
            Line(points=[self.x + dp(2), self.center_y, self.right - dp(2), self.center_y], width=dp(1.0))


class StudioProfileMetaCell(MDBoxLayout):
    """Компактная аппаратная ячейка для отображения даты / статуса в сетке 2x2."""

    def __init__(self, title_text, value_text="—", icon_name="", **kwargs):
        super().__init__(**kwargs)
        self.orientation = "horizontal"
        self.size_hint = (1, 1)
        self.padding = [dp(8), dp(4), dp(8), dp(4)]
        self.spacing = dp(6)

        with self.canvas.before:
            self._bg_col = Color(0.06, 0.09, 0.08, 0.92)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(9)])
        with self.canvas.after:
            self._line_col = Color(0.25, 0.35, 0.30, 0.45)
            self._line = Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, dp(9)),
                width=dp(1.0),
            )
        self.bind(pos=self._sync_bg, size=self._sync_bg)

        self.icon_w = MDIcon(
            icon=icon_name,
            font_size=sp(16),
            halign="center",
            valign="middle",
            size_hint=(None, 1),
            width=dp(20),
            theme_text_color="Custom",
        )
        text_col = MDBoxLayout(orientation="vertical", size_hint=(1, 1), spacing=dp(1))
        self.title_lbl = MDLabel(
            text=title_text,
            font_size=sp(10),
            valign="bottom",
            size_hint_y=0.45,
            shorten=True,
            shorten_from="right",
            theme_text_color="Custom",
        )
        self.value_lbl = MDLabel(
            text=value_text,
            font_size=sp(11),
            bold=True,
            valign="top",
            size_hint_y=0.55,
            shorten=True,
            shorten_from="right",
            theme_text_color="Custom",
        )
        text_col.add_widget(self.title_lbl)
        text_col.add_widget(self.value_lbl)

        self.add_widget(self.icon_w)
        self.add_widget(text_col)
        self.update_theme_colors()

    def _sync_bg(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._line.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(9))

    def set_value(self, text, value_color=None):
        self.value_lbl.text = text
        if value_color is not None:
            self.value_lbl.text_color = value_color
        else:
            pal = get_profile_palette(settings_manager.theme)
            self.value_lbl.text_color = pal["text_primary"]

    def set_title(self, text):
        self.title_lbl.text = text

    def update_theme_colors(self):
        pal = get_profile_palette(settings_manager.theme)
        self._bg_col.rgba = pal["cell_bg"]
        self._line_col.rgba = pal["cell_line"]
        self.icon_w.text_color = pal["accent"]
        self.title_lbl.text_color = pal["text_secondary"]
        self.value_lbl.text_color = pal["text_primary"]


class StudioProfileInputWell(MDBoxLayout):
    """Утопленный аппаратный слот ввода с вертикальной центровкой текста."""

    def __init__(self, icon_name, hint_text="", password=False, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "horizontal"
        self.size_hint = (1, 1)
        self.padding = [dp(7), 0, dp(5), 0]
        self.spacing = dp(5)
        self._is_password = password

        with self.canvas.before:
            self._bg_col = Color(0.05, 0.08, 0.07, 0.96)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(9)])
        with self.canvas.after:
            self._line_col = Color(0.25, 0.40, 0.34, 0.55)
            self._line = Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, dp(9)),
                width=dp(1.05),
            )
        self.bind(pos=self._sync_bg, size=self._sync_bg)

        self.icon_w = MDIcon(
            icon=icon_name,
            font_size=sp(15),
            halign="center",
            valign="middle",
            size_hint=(None, 1),
            width=dp(18),
            theme_text_color="Custom",
        )

        self.text_input = TextInput(
            hint_text=hint_text,
            password=password,
            multiline=False,
            font_size=sp(11.5),
            background_normal="",
            background_active="",
            background_color=[0, 0, 0, 0],
            padding=[dp(1), dp(6), dp(1), dp(6)],
            size_hint=(1, 1),
            write_tab=False,
        )
        self.text_input.bind(focus=self._on_focus, height=self._center_input_padding)
        self.add_widget(self.icon_w)
        self.add_widget(self.text_input)
        self.eye_btn = None
        if password:
            self.eye_btn = _EyeToggleButton(on_toggle=self._toggle_password)
            self.add_widget(self.eye_btn)
        self.update_theme_colors()

    def _center_input_padding(self, instance, h):
        v_pad = max(dp(2), (h - instance.line_height) * 0.5)
        instance.padding = [dp(1), v_pad, dp(1), v_pad]

    def _sync_bg(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._line.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(9))

    def _on_focus(self, instance, focused):
        pal = get_profile_palette(settings_manager.theme)
        self._line_col.rgba = pal["well_focus"] if focused else pal["well_line"]

    def _toggle_password(self):
        self.text_input.password = not self.text_input.password
        if self.eye_btn:
            self.eye_btn.icon_w.icon = "eye-off-outline" if self.text_input.password else "eye-outline"

    @property
    def text(self):
        return self.text_input.text

    @text.setter
    def text(self, val):
        self.text_input.text = val

    def update_theme_colors(self):
        pal = get_profile_palette(settings_manager.theme)
        self._bg_col.rgba = pal["well_bg"]
        self._line_col.rgba = pal["well_focus"] if self.text_input.focus else pal["well_line"]
        self.icon_w.text_color = pal["accent"]
        self.text_input.foreground_color = pal["text_primary"]
        self.text_input.hint_text_color = pal["hint_color"]
        self.text_input.cursor_color = pal["accent"]
        if self.eye_btn:
            self.eye_btn.icon_w.text_color = pal["text_secondary"]


class _EyeToggleButton(ButtonBehavior, MDBoxLayout):
    def __init__(self, on_toggle=None, **kwargs):
        super().__init__(**kwargs)
        self.on_toggle = on_toggle
        self.size_hint = (None, 1)
        self.width = dp(20)
        self.icon_w = MDIcon(
            icon="eye-off-outline",
            font_size=sp(14),
            halign="center",
            valign="middle",
            theme_text_color="Custom",
        )
        self.add_widget(self.icon_w)

    def on_release(self):
        if self.on_toggle:
            self.on_toggle()


class StudioProfileHardwareButton(ButtonBehavior, Widget):
    """Аппаратная клавиша в стиле рэковой консоли с неоновой подсветкой."""

    text = StringProperty("")
    icon_name = StringProperty("")
    variant = StringProperty("accent")
    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.92, 0.40, 1.0])

    def __init__(self, text="", icon_name="", variant="accent", on_release=None, **kwargs):
        super().__init__(**kwargs)
        self.text = text
        self.icon_name = icon_name
        self.variant = variant
        self._on_release_cb = on_release
        self.size_hint = (1, 1)
        self.bind(
            pos=self._redraw,
            size=self._redraw,
            text=self._redraw,
            is_pressed=self._redraw,
            accent_color=self._redraw,
        )
        self.update_theme_colors()

    def on_press(self):
        Clock.unschedule(self._reset_press)
        self.is_pressed = True

    def on_release(self):
        Clock.schedule_once(self._reset_press, 0.14)
        if self._on_release_cb:
            self._on_release_cb()

    def _reset_press(self, dt):
        self.is_pressed = False

    def update_theme_colors(self):
        pal = get_profile_palette(settings_manager.theme)
        if self.variant == "danger":
            self.accent_color = pal["danger"]
        elif self.variant == "neutral":
            self.accent_color = pal["text_secondary"]
        else:
            self.accent_color = pal["accent"]
        self._redraw()

    def _redraw(self, *args):
        self.canvas.clear()
        if self.width <= 6 or self.height <= 6:
            return
        is_light = settings_manager.theme == "light"
        c = list(self.accent_color)
        r, g, b = float(c[0]), float(c[1]), float(c[2])
        lit = self.variant in ("accent", "danger")
        kx, ky, kw, kh = _draw_crisp_hardware_key(
            self.canvas,
            self.x,
            self.y,
            self.width,
            self.height,
            radius=dp(10),
            is_light=is_light,
            pressed=self.is_pressed,
            r=r,
            g=g,
            b=b,
            lit_rim=lit,
        )
        if self.variant == "danger":
            txt_col = (0.82, 0.16, 0.16, 1.0) if is_light else (1.0, 0.46, 0.46, 1.0)
        elif self.variant == "neutral":
            txt_col = (0.24, 0.30, 0.27, 0.92) if is_light else (0.82, 0.86, 0.90, 0.90)
        else:
            txt_col = (
                (0.06, 0.48, 0.24, 1.0)
                if is_light
                else (min(1.0, r + 0.26), min(1.0, g + 0.26), min(1.0, b + 0.26), 1.0)
            )
        lbl = CoreLabel(text=self.text, font_size=sp(11.5), bold=True, color=txt_col)
        lbl.refresh()
        tex = lbl.texture
        if tex:
            with self.canvas:
                Color(1, 1, 1, 1)
                Rectangle(
                    texture=tex,
                    pos=(round(kx + (kw - tex.width) * 0.5), round(ky + (kh - tex.height) * 0.5)),
                    size=tex.size,
                )