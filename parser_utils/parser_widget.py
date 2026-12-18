# parser_utils/parser_widget.py
import base64
import io
import re

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.text import Label as CoreLabel
from kivy.graphics import Color, InstructionGroup, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, ListProperty, StringProperty
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.image import Image
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDIcon, MDLabel

from songs_alfa_utils.menu_widget import (
    AlfaArrowPad,
    _draw_crisp_hardware_key,
    draw_songs_bay_rim,
    draw_songs_screws,
)
from state.settings_state import settings_state as settings_manager

try:
    from data.parser import parser_assets
    _ = parser_assets.TRIPLE_META
    _ = parser_assets.DOUBLE_META
except (ImportError, AttributeError):
    from parser_utils.parser_generator import save_parser_assets
    save_parser_assets()
    from data.parser import parser_assets


def get_parser_palette(theme_id):
    if theme_id == "light":
        return {
            "accent": [0.08, 0.58, 0.30, 1.0],
            "text_primary": [0.10, 0.16, 0.13, 1.0],
            "text_secondary": [0.36, 0.44, 0.40, 0.90],
            "well_outer": [0.72, 0.76, 0.78, 1.0],
            "well_bg": [0.87, 0.90, 0.91, 1.0],
            "well_shadow": [0.0, 0.0, 0.0, 0.12],
            "well_line": [0.08, 0.58, 0.30, 0.45],
            "hint": [0.44, 0.50, 0.47, 0.88],
        }
    elif theme_id == "dark":
        return {
            "accent": [1.0, 0.52, 0.04, 1.0],
            "text_primary": [0.96, 0.97, 0.98, 1.0],
            "text_secondary": [0.70, 0.74, 0.78, 0.88],
            "well_outer": [0.18, 0.20, 0.23, 1.0],
            "well_bg": [0.045, 0.055, 0.07, 1.0],
            "well_shadow": [0.0, 0.0, 0.0, 0.55],
            "well_line": [1.0, 0.52, 0.04, 0.42],
            "hint": [0.56, 0.60, 0.64, 0.82],
        }
    return {
        "accent": [0.18, 0.92, 0.40, 1.0],
        "text_primary": [0.94, 0.99, 0.96, 1.0],
        "text_secondary": [0.68, 0.82, 0.74, 0.88],
        "well_outer": [0.16, 0.21, 0.19, 1.0],
        "well_bg": [0.045, 0.070, 0.060, 1.0],
        "well_shadow": [0.0, 0.0, 0.0, 0.55],
        "well_line": [0.18, 0.92, 0.40, 0.42],
        "hint": [0.54, 0.68, 0.60, 0.82],
    }


class ParserTripleRackPanel(MDBoxLayout):
    """Единая рэковая стойка с 3 секциями, векторными винтами и тонкими рамками ниш."""

    _textures = None

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.height = dp(312)
        self.padding = [dp(24), dp(10), dp(24), dp(10)]
        self.spacing = dp(8)

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)

        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

        if ParserTripleRackPanel._textures is None:
            def _load(b64_str):
                return CoreImage(io.BytesIO(base64.b64decode(b64_str)), ext="png", mipmap=True).texture

            ParserTripleRackPanel._textures = (
                _load(parser_assets.TRIPLE_DARK_B64),
                _load(parser_assets.TRIPLE_GREEN_B64),
                _load(parser_assets.TRIPLE_LIGHT_B64),
                parser_assets.TRIPLE_META,
            )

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
        dark_t, green_t, light_t, meta = self._textures
        tex = light_t if theme_id == "light" else (green_t if theme_id == "green" else dark_t)

        side_pad = self.width * (54.0 / 960.0) + dp(4)
        new_pad = [side_pad, dp(10), side_pad, dp(10)]
        if [round(v, 2) for v in self.padding] != [round(v, 2) for v in new_pad]:
            self.padding = new_pad

        with self.canvas.before:
            Color(1, 1, 1, 1)
            Rectangle(texture=tex, pos=self.pos, size=self.size)

        bay_rects = []
        for bx_n, by_n, bw_n, bh_n in meta["bays_norm"]:
            bx = self.x + bx_n * self.width
            by = self.y + by_n * self.height
            bw = bw_n * self.width
            bh = bh_n * self.height
            bay_rects.append((bx, by, bw, bh, dp(9)))

        draw_songs_bay_rim(self._rim_group, bay_rects, theme_id)
        draw_songs_screws(self._screws_group, self.x, self.y, self.width, self.height, theme_id)


class ParserRackPanel(MDBoxLayout):
    """Одиночный рэковый контейнер с векторными винтами и тонкой рамкой (для карточки последней песни)."""

    _tex_cache = {}

    def __init__(self, kind="song", **kwargs):
        super().__init__(**kwargs)
        self.kind = kind
        self.orientation = "vertical"
        self.size_hint = (1, None)

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)

        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

        if not ParserRackPanel._tex_cache:
            def _load(b64_str):
                return CoreImage(io.BytesIO(base64.b64decode(b64_str)), ext="png", mipmap=True).texture

            ParserRackPanel._tex_cache = {
                "song": (
                    _load(parser_assets.SONG_DARK_B64),
                    _load(parser_assets.SONG_GREEN_B64),
                    _load(parser_assets.SONG_LIGHT_B64),
                    parser_assets.SONG_META,
                ),
            }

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
        dark_t, green_t, light_t, meta = self._tex_cache[self.kind]
        tex = light_t if theme_id == "light" else (green_t if theme_id == "green" else dark_t)

        bx_n, by_n, bw_n, bh_n = meta["bay_box_norm"]
        bx = self.x + bx_n * self.width
        by = self.y + by_n * self.height
        bw = bw_n * self.width
        bh = bh_n * self.height

        with self.canvas.before:
            Color(1, 1, 1, 1)
            Rectangle(texture=tex, pos=self.pos, size=self.size)

        draw_songs_bay_rim(self._rim_group, [(bx, by, bw, bh, dp(8))], theme_id)
        draw_songs_screws(self._screws_group, self.x, self.y, self.width, self.height, theme_id)


class StudioParserInput(MDBoxLayout):
    """Полностью векторное утопленное поле ввода поддомена без пустых зазоров в углах."""

    def __init__(self, hint_text="", text="", icon_name="web", **kwargs):
        super().__init__(**kwargs)
        self.orientation = "horizontal"
        self.size_hint = (1, None)
        self.height = dp(42)
        self.padding = [dp(12), dp(2), dp(10), dp(2)]
        self.spacing = dp(8)

        with self.canvas.before:
            self._outer_col = Color(0.16, 0.21, 0.19, 1.0)
            self._outer_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(10)], segments=32)

            self._bg_col = Color(0.045, 0.070, 0.060, 1.0)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(8.5)], segments=32)

            self._sh_col = Color(0.0, 0.0, 0.0, 0.55)
            self._sh_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(7)], segments=24)

        with self.canvas.after:
            self._line_col = Color(0.18, 0.92, 0.40, 0.45)
            self._line_rect = Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, dp(9.25), 32),
                width=dp(0.95),
            )
        self.bind(pos=self._sync_canvas, size=self._sync_canvas)

        ico_box = AnchorLayout(anchor_x="center", anchor_y="center", size_hint=(None, 1), width=dp(22))
        self.icon_w = MDIcon(
            icon=icon_name,
            font_size=sp(18),
            halign="center",
            valign="middle",
            theme_text_color="Custom",
        )
        ico_box.add_widget(self.icon_w)
        self.add_widget(ico_box)

        self.text_input = TextInput(
            text=text,
            hint_text=hint_text,
            multiline=False,
            size_hint=(1, 1),
            font_size=sp(14.5),
            background_color=[0, 0, 0, 0],
            background_normal="",
            background_active="",
            padding=[dp(2), dp(8), dp(2), dp(8)],
            write_tab=False,
            use_bubble=False,
            use_handles=False,
        )
        self.text_input.bind(
            focus=self._on_focus,
            height=self._center_text,
            line_height=self._center_text,
        )
        self.add_widget(self.text_input)
        self.update_theme_colors()

    @property
    def text(self):
        return self.text_input.text

    @text.setter
    def text(self, val):
        self.text_input.text = val

    def _center_text(self, *args):
        pad_y = max(0.0, (self.text_input.height - self.text_input.line_height) * 0.5)
        self.text_input.padding = [dp(2), pad_y, dp(2), pad_y]

    def _sync_canvas(self, *args):
        x, y, w, h = self.x, self.y, self.width, self.height
        if w <= dp(6) or h <= dp(6):
            return

        r_out = dp(10)
        pad = dp(1.5)
        r_in = max(dp(4), r_out - pad)

        self._outer_rect.pos = (x, y)
        self._outer_rect.size = (w, h)
        self._outer_rect.radius = [r_out]

        self._bg_rect.pos = (x + pad, y + pad)
        self._bg_rect.size = (w - pad * 2, h - pad * 2)
        self._bg_rect.radius = [r_in]

        sh_h = min(dp(4), (h - pad * 2) * 0.14)
        self._sh_rect.pos = (x + pad + dp(1), y + h - pad - sh_h)
        self._sh_rect.size = (max(dp(4), w - (pad + dp(1)) * 2), sh_h)
        self._sh_rect.radius = [r_in, r_in, dp(2), dp(2)]

        rim_off = pad * 0.5
        self._line_rect.rounded_rectangle = (
            x + rim_off,
            y + rim_off,
            w - rim_off * 2,
            h - rim_off * 2,
            r_out - rim_off,
            32,
        )
        self._center_text()

    def _on_focus(self, inst, focused):
        pal = get_parser_palette(settings_manager.theme)
        r, g, b, _ = pal["accent"]
        if focused:
            self._line_col.rgba = (r, g, b, 0.92)
            self._line_rect.width = dp(1.2)
            self.icon_w.text_color = pal["accent"]
        else:
            self._line_col.rgba = pal["well_line"]
            self._line_rect.width = dp(0.95)
            self.icon_w.text_color = pal["text_secondary"]

    def update_theme_colors(self):
        pal = get_parser_palette(settings_manager.theme)
        self._outer_col.rgba = pal["well_outer"]
        self._bg_col.rgba = pal["well_bg"]
        self._sh_col.rgba = pal["well_shadow"]
        self.text_input.foreground_color = pal["text_primary"]
        self.text_input.hint_text_color = pal["hint"]
        self.text_input.cursor_color = pal["accent"]
        self._on_focus(self.text_input, self.text_input.focus)


class _RangeLetterKey(ButtonBehavior, Widget):
    """Клавиша буквы в ленте выбора диапазона ОТ — ДО."""

    btn_text = StringProperty("")
    state_mode = StringProperty("none")
    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.92, 0.40, 1.0])

    def __init__(self, text, on_press=None, **kwargs):
        super().__init__(**kwargs)
        self.btn_text = text
        self.on_press_callback = on_press
        self.size_hint = (None, 1)
        self.width = max(dp(42), len(text) * dp(10.5) + dp(18))
        self.bind(
            pos=self.update_canvas,
            size=self.update_canvas,
            btn_text=self.update_canvas,
            state_mode=self.update_canvas,
            is_pressed=self.update_canvas,
            accent_color=self.update_canvas,
        )
        self.update_theme_colors()

    def update_theme_colors(self):
        pal = get_parser_palette(settings_manager.theme)
        self.accent_color = pal["accent"]
        self.update_canvas()

    def on_press(self):
        Clock.unschedule(self._reset_press)
        self.is_pressed = True

    def on_release(self):
        Clock.schedule_once(self._reset_press, 0.14)
        if self.on_press_callback:
            self.on_press_callback(self.btn_text)

    def _reset_press(self, dt):
        self.is_pressed = False

    def update_canvas(self, *args):
        self.canvas.clear()
        if self.width <= 4 or self.height <= 4:
            return
        is_light = settings_manager.theme == "light"
        c = list(self.accent_color)
        r, g, b = float(c[0]), float(c[1]), float(c[2])
        bx = round(self.x + dp(0.5))
        by = round(self.y + dp(1.0))
        bw = round(self.width - dp(1.0))
        bh = round(self.height - dp(2.0))

        if self.state_mode == "edge" or self.is_pressed:
            kx, ky, kw, kh = _draw_crisp_hardware_key(
                self.canvas,
                bx,
                by,
                bw,
                bh,
                radius=dp(8),
                is_light=is_light,
                pressed=self.is_pressed,
                r=r,
                g=g,
                b=b,
                lit_rim=True,
            )
            txt_col = (
                (0.06, 0.48, 0.24, 1.0)
                if is_light
                else (min(1.0, r + 0.28), min(1.0, g + 0.28), min(1.0, b + 0.28), 1.0)
            )
        elif self.state_mode == "inside":
            kx, ky, kw, kh = bx, by, bw, bh
            with self.canvas:
                Color(r, g, b, 0.16 if not is_light else 0.18)
                RoundedRectangle(pos=(kx, ky), size=(kw, kh), radius=[dp(7)], segments=32)
            txt_col = (
                (0.06, 0.48, 0.24, 0.95)
                if is_light
                else (min(1.0, r + 0.22), min(1.0, g + 0.22), min(1.0, b + 0.22), 0.95)
            )
        else:
            kx, ky, kw, kh = bx, by, bw, bh
            txt_col = (0.20, 0.24, 0.22, 0.88) if is_light else (0.82, 0.86, 0.88, 0.82)

        with self.canvas:
            lbl = CoreLabel(text=self.btn_text, font_size=sp(14.5), bold=True, color=txt_col)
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


class ParserLetterRangeSelector(MDBoxLayout):
    """Горизонтальное меню выбора диапазона букв (выбираем 2 буквы — ОТ и ДО определяются автоматически)."""

    def __init__(self, letters, on_range_changed=None, **kwargs):
        super().__init__(**kwargs)
        self.letters = list(letters)
        self.on_range_changed = on_range_changed
        self.start_idx = 0
        self.end_idx = 0
        self._awaiting_second = False
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.height = dp(74)
        self.spacing = dp(5)

        header = MDBoxLayout(orientation="horizontal", size_hint=(1, None), height=dp(21), spacing=dp(6))
        self.range_icon = MDIcon(
            icon="alphabetical",
            font_size=sp(17),
            halign="center",
            valign="middle",
            size_hint=(None, 1),
            width=dp(20),
            theme_text_color="Custom",
        )
        self.range_label = MDLabel(
            text="",
            font_size=sp(13),
            bold=True,
            valign="middle",
            theme_text_color="Custom",
        )
        header.add_widget(self.range_icon)
        header.add_widget(self.range_label)
        self.add_widget(header)

        self.strip = MDBoxLayout(
            orientation="horizontal",
            size_hint=(1, None),
            height=dp(46),
            padding=[dp(4), dp(4), dp(4), dp(4)],
            spacing=dp(4),
        )
        with self.strip.canvas.before:
            self._strip_bg = Color(0.05, 0.08, 0.07, 0.96)
            self._strip_rect = RoundedRectangle(pos=self.strip.pos, size=self.strip.size, radius=[dp(10)], segments=32)
        with self.strip.canvas.after:
            self._strip_line_col = Color(0.25, 0.45, 0.34, 0.55)
            self._strip_line = Line(
                rounded_rectangle=(self.strip.x, self.strip.y, self.strip.width, self.strip.height, dp(10), 32),
                width=dp(0.95),
            )
        self.strip.bind(pos=self._sync_strip, size=self._sync_strip)

        self.left_arrow = AlfaArrowPad(direction="left", on_release=lambda: self.scroll_by(-1))
        self.right_arrow = AlfaArrowPad(direction="right", on_release=lambda: self.scroll_by(1))
        self.scroll = ScrollView(
            size_hint=(1, 1),
            do_scroll_x=True,
            do_scroll_y=False,
            bar_width=0,
            bar_color=[0, 0, 0, 0],
            bar_inactive_color=[0, 0, 0, 0],
        )
        self.container = MDBoxLayout(
            orientation="horizontal",
            size_hint_x=None,
            spacing=dp(4),
            padding=[dp(2), 0, dp(2), 0],
        )
        self.container.bind(minimum_width=self.container.setter("width"))

        self.buttons = []
        for ch in self.letters:
            btn = _RangeLetterKey(text=ch, on_press=self._on_letter_clicked)
            self.buttons.append(btn)
            self.container.add_widget(btn)

        self.scroll.add_widget(self.container)
        self.strip.add_widget(self.left_arrow)
        self.strip.add_widget(self.scroll)
        self.strip.add_widget(self.right_arrow)
        self.add_widget(self.strip)

        self._refresh_visual_state()
        self.update_theme_colors()

    def _sync_strip(self, *args):
        self._strip_rect.pos = self.strip.pos
        self._strip_rect.size = self.strip.size
        self._strip_line.rounded_rectangle = (
            self.strip.x, self.strip.y, self.strip.width, self.strip.height, dp(10), 32
        )

    def scroll_by(self, direction):
        new_scroll = max(0.0, min(1.0, self.scroll.scroll_x + direction * 0.22))
        Animation(scroll_x=new_scroll, duration=0.2, t="out_quad").start(self.scroll)

    def _on_letter_clicked(self, letter):
        if letter not in self.letters:
            return
        idx = self.letters.index(letter)
        if not self._awaiting_second:
            self.start_idx = idx
            self.end_idx = idx
            self._awaiting_second = True
            self._refresh_visual_state()
        else:
            lo = min(self.start_idx, idx)
            hi = max(self.start_idx, idx)
            self.start_idx = lo
            self.end_idx = hi
            self._awaiting_second = False
            self._refresh_visual_state()
            if self.on_range_changed:
                self.on_range_changed(self.get_start_letter(), self.get_end_letter())

    def _refresh_visual_state(self):
        for i, btn in enumerate(self.buttons):
            if i == self.start_idx or i == self.end_idx:
                btn.state_mode = "edge"
            elif self.start_idx < i < self.end_idx:
                btn.state_mode = "inside"
            else:
                btn.state_mode = "none"
        s_let = self.get_start_letter()
        e_let = self.get_end_letter()
        if self._awaiting_second:
            self.range_label.text = f"Диапазон: {s_let} → выберите вторую букву"
        else:
            self.range_label.text = f"Диапазон: {s_let} — {e_let}"

    def get_start_letter(self):
        return self.letters[self.start_idx]

    def get_end_letter(self):
        return self.letters[self.end_idx]

    def update_theme_colors(self):
        pal = get_parser_palette(settings_manager.theme)
        self.range_icon.text_color = pal["accent"]
        self.range_label.text_color = pal["text_primary"]
        self._strip_bg.rgba = pal["well_bg"]
        self._strip_line_col.rgba = pal["well_line"]
        self.left_arrow.update_theme_colors()
        self.right_arrow.update_theme_colors()
        for btn in self.buttons:
            btn.update_theme_colors()


class StudioParserPad(ButtonBehavior, Widget):
    """Студийный триггер-пэд (MPC / Elektron стиль как в метрономе) для Play / Stop / Test / Reset парсера."""

    role = StringProperty("start")
    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.88, 0.28, 1.0])
    label_text = StringProperty("")

    _textures_loaded = False
    _well_dark = None
    _up_dark = None
    _down_dark = None
    _well_light = None
    _up_light = None
    _down_light = None
    _icon_textures = {}

    def __init__(self, role="start", on_release=None, label_text="", **kwargs):
        super().__init__(**kwargs)
        self.role = role
        self._callback = on_release
        self.size_hint = (1, 1)
        if label_text:
            self.label_text = label_text
        elif role == "test":
            self.label_text = "ТЕСТ"
        elif role == "reset":
            self.label_text = "СБРОС"

        if not StudioParserPad._textures_loaded:
            def _load_b64(b64_str):
                return CoreImage(io.BytesIO(base64.b64decode(b64_str)), ext="png", mipmap=True).texture

            StudioParserPad._well_dark = _load_b64(parser_assets.WELL_DARK_B64)
            StudioParserPad._up_dark = _load_b64(parser_assets.KEY_UP_DARK_B64)
            StudioParserPad._down_dark = _load_b64(parser_assets.KEY_DOWN_DARK_B64)
            StudioParserPad._well_light = _load_b64(parser_assets.WELL_LIGHT_B64)
            StudioParserPad._up_light = _load_b64(parser_assets.KEY_UP_LIGHT_B64)
            StudioParserPad._down_light = _load_b64(parser_assets.KEY_DOWN_LIGHT_B64)
            StudioParserPad._icon_textures = {
                "start": _load_b64(parser_assets.PLAY_ICON_B64),
                "stop": _load_b64(parser_assets.STOP_ICON_B64),
            }
            StudioParserPad._textures_loaded = True

        self.bind(
            pos=self.update_canvas,
            size=self.update_canvas,
            role=self.update_canvas,
            is_pressed=self.update_canvas,
            disabled=self.update_canvas,
            accent_color=self.update_canvas,
            label_text=self.update_canvas,
        )
        self.update_theme_colors()

    def set_label_text(self, text: str):
        self.label_text = text

    def update_theme_colors(self):
        if self.role == "stop":
            self.accent_color = [0.95, 0.30, 0.30, 1.0]
        elif self.role == "test":
            self.accent_color = [0.24, 0.72, 0.98, 1.0]
        elif self.role == "reset":
            self.accent_color = [0.96, 0.70, 0.18, 1.0]
        else:
            pal = get_parser_palette(settings_manager.theme)
            self.accent_color = pal["accent"]
        self.update_canvas()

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
            self._callback(self)

    def _reset_press_state(self, dt):
        self.is_pressed = False

    def update_canvas(self, *args):
        self.canvas.clear()
        if self.width <= 4 or self.height <= 4:
            return
        bw_src, bh_src = parser_assets.PAD_SIZE
        aspect = bw_src / bh_src
        btn_h = self.height * 0.96
        if self.width < btn_h * aspect * 0.9:
            btn_w = self.width * 0.98
        else:
            btn_w = min(self.width * 0.96, btn_h * aspect)
            btn_h = btn_w / aspect
        bx = round(self.center_x - btn_w * 0.5)
        by = round(self.center_y - btn_h * 0.5)
        btn_w = round(btn_w)
        btn_h = round(btn_h)

        is_light = settings_manager.theme == "light"
        active = not self.disabled
        pressed = self.is_pressed and active
        meta = parser_assets.PAD_DOWN_META if pressed else parser_assets.PAD_UP_META

        if is_light:
            well_tex = self._well_light
            key_tex = self._down_light if pressed else self._up_light
        else:
            well_tex = self._well_dark
            key_tex = self._down_dark if pressed else self._up_dark

        c = self.accent_color
        r, g, b = float(c[0]), float(c[1]), float(c[2])

        with self.canvas:
            Color(1, 1, 1, 1 if active else 0.72)
            Rectangle(texture=well_tex, pos=(bx, by), size=(btn_w, btn_h))
            Color(1, 1, 1, 1 if active else 0.55)
            Rectangle(texture=key_tex, pos=(bx, by), size=(btn_w, btn_h))

            rx_n, ry_n, rw_n, rh_n = meta["rim_box_norm"]
            rim_x = bx + rx_n * btn_w
            rim_y = by + ry_n * btn_h
            rim_w = rw_n * btn_w
            rim_h = rh_n * btn_h
            rim_r = meta["rim_radius_norm"] * btn_h

            if pressed:
                Color(r, g, b, 0.32)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 32), width=dp(2.6))
                Color(min(1.0, r + 0.18), min(1.0, g + 0.18), min(1.0, b + 0.18), 0.96)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 32), width=dp(1.25))
            elif active:
                Color(r, g, b, 0.55 if not is_light else 0.65)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 32), width=dp(1.2))
            else:
                Color(0.45, 0.48, 0.50, 0.16)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 32), width=dp(1.0))

            icx = bx + btn_w * 0.5
            icy = by + meta["center_y_norm"] * btn_h

            ico_tex = self._icon_textures.get(self.role)
            if ico_tex is not None:
                ico_size = round(min(btn_w, btn_h) * 0.54)
                if is_light:
                    Color(1, 1, 1, 0.70 if active else 0.30)
                else:
                    Color(0, 0, 0, 0.55 if active else 0.30)
                Rectangle(
                    texture=ico_tex,
                    pos=(round(icx - ico_size * 0.5), round(icy - ico_size * 0.5 - dp(1.1))),
                    size=(ico_size, ico_size),
                )
                if active:
                    Color(r, g, b, 0.30 if pressed else 0.22)
                    glow_s = round(ico_size * 1.14)
                    Rectangle(
                        texture=ico_tex,
                        pos=(round(icx - glow_s * 0.5), round(icy - glow_s * 0.5)),
                        size=(glow_s, glow_s),
                    )
                    Color(
                        min(1.0, r + 0.24),
                        min(1.0, g + 0.24),
                        min(1.0, b + 0.24),
                        0.98,
                    )
                else:
                    Color(0.32, 0.36, 0.34, 0.35) if is_light else Color(0.75, 0.78, 0.82, 0.28)
                Rectangle(
                    texture=ico_tex,
                    pos=(round(icx - ico_size * 0.5), round(icy - ico_size * 0.5)),
                    size=(ico_size, ico_size),
                )
            elif self.label_text:
                if active:
                    txt_col = (
                        (0.08, 0.38, 0.62, 1.0)
                        if (is_light and self.role == "test")
                        else (0.58, 0.38, 0.04, 1.0)
                        if is_light
                        else (min(1.0, r + 0.24), min(1.0, g + 0.24), min(1.0, b + 0.24), 0.98)
                    )
                else:
                    txt_col = (0.32, 0.36, 0.34, 0.35) if is_light else (0.75, 0.78, 0.82, 0.28)
                lbl = CoreLabel(text=self.label_text, font_size=sp(12.5), bold=True, color=txt_col)
                lbl.refresh()
                tex = lbl.texture
                if tex:
                    Color(1, 1, 1, 1)
                    Rectangle(
                        texture=tex,
                        pos=(round(icx - tex.width * 0.5), round(icy - tex.height * 0.5)),
                        size=tex.size,
                    )


class _StatCell(MDBoxLayout):
    """Ячейка LED-счётчика внутри нижней ниши дисплея статистики."""

    def __init__(self, title, color, **kwargs):
        super().__init__(**kwargs)
        self.cell_color = color
        self.orientation = "vertical"
        self.size_hint = (1, 1)
        self.padding = [dp(2), dp(4), dp(2), dp(5)]
        self.spacing = dp(1)

        with self.canvas.before:
            self._bar_col = Color(color[0], color[1], color[2], 0.85)
            self._bar_rect = RoundedRectangle(pos=self.pos, size=(dp(24), dp(2.5)), radius=[dp(1.2)], segments=16)
        self.bind(pos=self._sync, size=self._sync)

        self.val_label = MDLabel(
            text="0",
            font_size=sp(20),
            bold=True,
            halign="center",
            valign="middle",
            size_hint_y=0.62,
            theme_text_color="Custom",
            text_color=[color[0], color[1], color[2], 1.0],
        )
        self.title_label = MDLabel(
            text=title,
            font_size=sp(8.8),
            bold=True,
            halign="center",
            valign="middle",
            size_hint_y=0.38,
            theme_text_color="Custom",
        )
        self.title_label.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], val[1])))

        self.add_widget(self.val_label)
        self.add_widget(self.title_label)
        self.update_theme_colors()

    def _sync(self, *args):
        bar_w = max(dp(18), self.width * 0.56)
        self._bar_rect.pos = (self.center_x - bar_w * 0.5, self.y + dp(1))
        self._bar_rect.size = (bar_w, dp(2.5))

    def set_value(self, val):
        self.val_label.text = str(val)

    def update_theme_colors(self):
        pal = get_parser_palette(settings_manager.theme)
        self.title_label.text_color = pal["text_secondary"]


class StudioParserStatsRow(MDBoxLayout):
    """Ряд из 4 ячеек статистики, встраиваемый в нижнюю нишу тройной стойки."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "horizontal"
        self.size_hint = (1, None)
        self.height = dp(68)
        self.spacing = dp(4)

        self.total_cell = _StatCell("ВСЕГО", [0.35, 0.72, 0.96])
        self.new_cell = _StatCell("НОВЫЕ", [0.22, 0.88, 0.44])
        self.dup_cell = _StatCell("ПОВТОР", [0.96, 0.68, 0.16])
        self.err_cell = _StatCell("ОШИБКИ", [0.95, 0.34, 0.34])

        for cell in (self.total_cell, self.new_cell, self.dup_cell, self.err_cell):
            self.add_widget(cell)

    def update_stats(self, total=0, new=0, dup=0, err=0):
        self.total_cell.set_value(total)
        self.new_cell.set_value(new)
        self.dup_cell.set_value(dup)
        self.err_cell.set_value(err)

    def update_theme_colors(self):
        for cell in (self.total_cell, self.new_cell, self.dup_cell, self.err_cell):
            cell.update_theme_colors()


class StudioRecentSongCard(ButtonBehavior, ParserRackPanel):
    """Кликабельная студийная карточка последней обработанной песни (исполнитель сверху, песня снизу)."""

    _smile_tex = None
    _badge_textures = {}

    def __init__(self, on_click=None, **kwargs):
        super().__init__(kind="song", **kwargs)
        self.on_click_callback = on_click
        self.song_data = None
        self.height = dp(60)
        self.orientation = "horizontal"
        self.padding = [dp(24), dp(4), dp(24), dp(4)]
        self.spacing = dp(8)

        if StudioRecentSongCard._smile_tex is None:
            def _load(b64_str):
                return CoreImage(io.BytesIO(base64.b64decode(b64_str)), ext="png", mipmap=True).texture

            StudioRecentSongCard._smile_tex = _load(parser_assets.SMILE_ICON_B64)
            StudioRecentSongCard._badge_textures = {
                "new": _load(parser_assets.BADGE_NEW_B64),
                "duplicate": _load(parser_assets.BADGE_DUP_B64),
                "error": _load(parser_assets.BADGE_ERR_B64),
            }

        smile_holder = AnchorLayout(anchor_x="center", anchor_y="center", size_hint=(None, 1), width=dp(40))
        self.smile_img = Image(
            texture=self._smile_tex,
            size_hint=(None, None),
            size=(dp(36), dp(36)),
            allow_stretch=True,
            keep_ratio=True,
        )
        smile_holder.add_widget(self.smile_img)

        text_layout = MDBoxLayout(
            orientation="vertical",
            size_hint_x=1,
            size_hint_y=None,
            height=dp(42),
            spacing=dp(2),
            pos_hint={"center_y": 0.5},
            padding=[0, 0, 0, 0],
        )
        self.artist_label = MDLabel(
            text="Ожидание запуска...",
            font_size=sp(15),
            size_hint_y=None,
            height=dp(22),
            theme_text_color="Custom",
            bold=True,
            valign="middle",
            halign="center",
            shorten=True,
            shorten_from="right",
        )
        self.title_label = MDLabel(
            text="",
            font_size=sp(12),
            size_hint_y=None,
            height=dp(18),
            theme_text_color="Custom",
            valign="middle",
            halign="center",
            shorten=True,
            shorten_from="right",
        )
        self.artist_label.bind(width=lambda inst, val: setattr(inst, "text_size", (val, inst.height)))
        self.title_label.bind(width=lambda inst, val: setattr(inst, "text_size", (val, inst.height)))
        text_layout.add_widget(self.artist_label)
        text_layout.add_widget(self.title_label)

        badge_holder = AnchorLayout(anchor_x="center", anchor_y="center", size_hint=(None, 1), width=dp(40))
        self.status_smile_img = Image(
            texture=self._badge_textures["new"],
            size_hint=(None, None),
            size=(dp(34), dp(34)),
            allow_stretch=True,
            keep_ratio=True,
        )
        badge_holder.add_widget(self.status_smile_img)

        self.add_widget(smile_holder)
        self.add_widget(text_layout)
        self.add_widget(badge_holder)
        self.update_theme_colors()

    @staticmethod
    def _get_song_text_palette(theme_id):
        if theme_id == "light":
            return {
                "artist": [0.06, 0.54, 0.28, 1.0],
                "title": [0.22, 0.28, 0.25, 1.0],
            }
        elif theme_id == "dark":
            return {
                "artist": [1.0, 0.62, 0.14, 1.0],
                "title": [0.80, 0.83, 0.86, 0.88],
            }
        return {
            "artist": [1.0, 1.0, 1.0, 1.0],
            "title": [0.84, 0.92, 0.88, 0.88],
        }

    def on_release(self):
        if self.song_data and self.on_click_callback:
            self.on_click_callback(self.song_data)

    def update_song(self, song_data):
        self.song_data = song_data or None
        if not song_data or not song_data.get("filename"):
            self.artist_label.text = "Нет загруженных песен"
            self.title_label.text = ""
            self.status_smile_img.texture = self._badge_textures["new"]
            return
        raw_name = song_data.get("filename", "").replace(".txt", "")
        clean_name = re.sub(r"\sподбор\d+\s$", "", raw_name, flags=re.IGNORECASE).strip()
        artist = song_data.get("artist", "").strip()
        title = song_data.get("title", "").strip()
        if not artist and not title:
            if " - " in clean_name:
                artist, title = [p.strip() for p in clean_name.split(" - ", 1)]
            else:
                artist, title = "", clean_name
        if artist:
            self.artist_label.text = artist
            self.title_label.text = title
        else:
            self.artist_label.text = title or clean_name
            self.title_label.text = ""
        status = song_data.get("status", "new")
        if status in self._badge_textures:
            self.status_smile_img.texture = self._badge_textures[status]
        else:
            self.status_smile_img.texture = self._badge_textures["new"]

    def update_theme_colors(self):
        super().update_theme_colors()
        if hasattr(self, "artist_label") and hasattr(self, "title_label"):
            pal = self._get_song_text_palette(settings_manager.theme)
            self.artist_label.text_color = pal["artist"]
            self.title_label.text_color = pal["title"]


class TestSongResultCard(MDBoxLayout):
    """Прокручиваемая карточка с чистым контентом тестовой песни или текстом ошибки (до BottomNav)"""

    def __init__(self, **kwargs):
        super().__init__(
            orientation='vertical',
            size_hint=(1, 1),
            padding=[dp(12), dp(10), dp(12), dp(10)],
            **kwargs,
        )
        with self.canvas.before:
            self._bg_col = Color(0.05, 0.08, 0.07, 0.96)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(14)], segments=32)
            self._bd_col = Color(0.18, 0.92, 0.40, 0.75)
            self._bd_line = Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, dp(14), 32),
                width=dp(1.0),
            )
        self.bind(pos=self._sync_canvas, size=self._sync_canvas)

        self.scroll = ScrollView(
            size_hint=(1, 1),
            do_scroll_x=False,
            bar_color=[0.55, 0.65, 0.60, 0.45],
            bar_width=dp(3),
        )
        self.body_label = MDLabel(
            text="",
            font_size=sp(12.5),
            theme_text_color="Custom",
            size_hint_y=None,
            adaptive_height=True,
        )
        self.scroll.add_widget(self.body_label)
        self.add_widget(self.scroll)
        self.update_theme_colors()

    def _sync_canvas(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._bd_line.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(14), 32)

    def update_theme_colors(self):
        pal = get_parser_palette(settings_manager.theme)
        self._bg_col.rgba = pal["well_bg"]
        self.body_label.text_color = pal["text_primary"]

    def show_song(self, data: dict):
        pal = get_parser_palette(settings_manager.theme)
        self._bg_col.rgba = pal["well_bg"]
        self._bd_col.rgba = pal["accent"]
        self.body_label.text_color = pal["text_primary"]
        self.body_label.text = data.get("content", "")
        self.scroll.scroll_y = 1.0

    def show_error(self, data: dict):
        pal = get_parser_palette(settings_manager.theme)
        err_col = [0.95, 0.34, 0.36, 1.0]
        self._bg_col.rgba = pal["well_bg"]
        self._bd_col.rgba = err_col
        err_type = str(data.get("error_type", "error")).upper()
        page = data.get("page", "?")
        url = data.get("url", "—")
        details = data.get("error", "Неизвестная ошибка парсинга")
        text = f"Ошибка ({err_type}) • Стр. #{page}\nURL: {url}\n\n{details}"
        extra_content = data.get("content", "")
        if extra_content:
            text = f"{text}\n\n{extra_content}"
        self.body_label.text_color = (
            [0.98, 0.65, 0.65, 1.0] if settings_manager.theme != "light" else [0.68, 0.14, 0.16, 1.0]
        )
        self.body_label.text = text
        self.scroll.scroll_y = 1.0


class ParserDoubleRackPanel(MDBoxLayout):
    """2-секционная рэковая стойка: пэды запуска и LED-статистика (без выбора диапазона)."""

    _textures = None

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.height = dp(162)
        self.padding = [dp(24), dp(10), dp(24), dp(10)]
        self.spacing = dp(8)

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)
        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

        if ParserDoubleRackPanel._textures is None:
            def _load(b64_str):
                return CoreImage(io.BytesIO(base64.b64decode(b64_str)), ext="png", mipmap=True).texture

            ParserDoubleRackPanel._textures = (
                _load(parser_assets.DOUBLE_DARK_B64),
                _load(parser_assets.DOUBLE_GREEN_B64),
                _load(parser_assets.DOUBLE_LIGHT_B64),
                parser_assets.DOUBLE_META,
            )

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
        dark_t, green_t, light_t, meta = self._textures
        tex = light_t if theme_id == "light" else (green_t if theme_id == "green" else dark_t)

        side_pad = self.width * (54.0 / 960.0) + dp(4)
        new_pad = [side_pad, dp(10), side_pad, dp(10)]
        if [round(v, 2) for v in self.padding] != [round(v, 2) for v in new_pad]:
            self.padding = new_pad

        with self.canvas.before:
            Color(1, 1, 1, 1)
            Rectangle(texture=tex, pos=self.pos, size=self.size)

        bay_rects = []
        for bx_n, by_n, bw_n, bh_n in meta["bays_norm"]:
            bx = self.x + bx_n * self.width
            by = self.y + by_n * self.height
            bw = bw_n * self.width
            bh = bh_n * self.height
            bay_rects.append((bx, by, bw, bh, dp(9)))

        draw_songs_bay_rim(self._rim_group, bay_rects, theme_id)
        draw_songs_screws(self._screws_group, self.x, self.y, self.width, self.height, theme_id)