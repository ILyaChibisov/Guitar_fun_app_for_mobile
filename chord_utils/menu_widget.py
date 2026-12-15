# chord_utils/menu_widget.py
import base64
import io

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.text import Label as CoreLabel
from kivy.graphics import Color, Ellipse, InstructionGroup, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, ListProperty, StringProperty
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDIconButton
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel

from localization.localization import get_text
from songs_alfa_utils.menu_widget import AlfaArrowPad, _draw_crisp_hardware_key
from state.settings_state import settings_state as settings_manager

try:
    from data.chords import menu_assets
except ImportError:
    from chord_utils.menu_generator import save_chords_menu_assets
    save_chords_menu_assets()
    from data.chords import menu_assets


def draw_chords_screws(canvas_group, x, y, w, h, theme_id="dark"):
    """Рисует 4 студийных винта, масштабируемых соизмеримо ширине стойки (включая режим оверлея)."""
    canvas_group.clear()
    if w <= dp(40) or h <= dp(24):
        return

    dx = w * (30.0 / 960.0)
    # В портрете r ≈ dp(3.3), в широком альбомном оверлее плавно увеличивается до dp(5.5)
    r = max(dp(3.3), min(dp(5.5), dx * 0.31))
    dy = min(max(dp(12.5), r * 3.6), h * 0.24)
    is_light = (theme_id == "light")

    positions = [
        (x + dx, y + h - dy),
        (x + w - dx, y + h - dy),
        (x + dx, y + dy),
        (x + w - dx, y + dy),
    ]

    rim_pad = r * 0.20
    ring_w = max(dp(0.45), r * 0.14)
    slot_w = max(dp(0.6), r * 0.19)
    arm = r * 0.55

    for sx, sy in positions:
        canvas_group.add(Color(0.45, 0.48, 0.50, 0.85) if is_light else Color(0.03, 0.04, 0.05, 0.96))
        canvas_group.add(Ellipse(pos=(sx - r - rim_pad, sy - r - rim_pad), size=((r + rim_pad) * 2, (r + rim_pad) * 2)))

        canvas_group.add(Color(0.77, 0.80, 0.83, 1.0) if is_light else Color(0.36, 0.38, 0.41, 1.0))
        canvas_group.add(Ellipse(pos=(sx - r, sy - r), size=(r * 2, r * 2)))

        canvas_group.add(Color(0.96, 0.97, 0.98, 0.78) if is_light else Color(0.60, 0.63, 0.67, 0.55))
        canvas_group.add(Line(circle=(sx, sy, r), width=ring_w))

        canvas_group.add(Color(0.34, 0.36, 0.39, 0.90) if is_light else Color(0.08, 0.09, 0.11, 0.94))
        canvas_group.add(Line(points=[sx - arm, sy, sx + arm, sy], width=slot_w, cap="none"))
        canvas_group.add(Line(points=[sx, sy - arm, sx, sy + arm], width=slot_w, cap="none"))



def draw_chords_bay_rim(canvas_group, rx, ry, rw, rh, theme_id="dark", radius_dp=9):
    """Рисует тонкую плавную векторную окантовку ниши 1-в-1 как в метрономе и тюнере (64 сегмента)."""
    canvas_group.clear()
    if rw <= dp(8) or rh <= dp(8):
        return

    if theme_id == "light":
        col = (0.08, 0.58, 0.30, 0.58)
        glow = (0.08, 0.58, 0.30, 0.10)
    elif theme_id == "dark":
        col = (1.0, 0.52, 0.05, 0.52)
        glow = (1.0, 0.52, 0.05, 0.10)
    else:
        col = (0.18, 0.92, 0.40, 0.55)
        glow = (0.18, 0.92, 0.40, 0.10)

    rr = dp(radius_dp)
    canvas_group.add(Color(*glow))
    canvas_group.add(Line(rounded_rectangle=(rx, ry, rw, rh, rr, 64), width=dp(1.5)))
    canvas_group.add(Color(*col))
    canvas_group.add(Line(rounded_rectangle=(rx, ry, rw, rh, rr, 64), width=dp(0.8)))


class ChordHardwareButton(ButtonBehavior, Widget):
    """Студийный триггер-пэд меню аккордов без чёрной рамки с пропорциональной посадкой."""

    icon_type = StringProperty("tonality")
    is_active = BooleanProperty(True)
    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.88, 0.28, 1.0])

    _textures_loaded = False
    _up_dark = None
    _down_dark = None
    _up_green = None
    _down_green = None
    _up_light = None
    _down_light = None
    _icon_textures = {}

    def __init__(self, icon_type="tonality", on_press=None, is_active=True, **kwargs):
        super().__init__(**kwargs)
        self.icon_type = icon_type
        self.is_active = is_active
        self._callback = on_press
        self.size_hint = (1, 1)

        if not ChordHardwareButton._textures_loaded:
            def _load_b64(b64_str):
                return CoreImage(io.BytesIO(base64.b64decode(b64_str)), ext="png", mipmap=True).texture

            ChordHardwareButton._up_dark = _load_b64(menu_assets.KEY_UP_DARK_B64)
            ChordHardwareButton._down_dark = _load_b64(menu_assets.KEY_DOWN_DARK_B64)

            ChordHardwareButton._up_green = _load_b64(getattr(menu_assets, "KEY_UP_GREEN_B64", menu_assets.KEY_UP_DARK_B64))
            ChordHardwareButton._down_green = _load_b64(getattr(menu_assets, "KEY_DOWN_GREEN_B64", menu_assets.KEY_DOWN_DARK_B64))

            ChordHardwareButton._up_light = _load_b64(menu_assets.KEY_UP_LIGHT_B64)
            ChordHardwareButton._down_light = _load_b64(menu_assets.KEY_DOWN_LIGHT_B64)

            for name, b64_str in menu_assets.ICONS_PNG_BASE64.items():
                ChordHardwareButton._icon_textures[name] = _load_b64(b64_str)

            ChordHardwareButton._textures_loaded = True

        self.bind(
            pos=self.update_canvas,
            size=self.update_canvas,
            icon_type=self.update_canvas,
            is_active=self.update_canvas,
            is_pressed=self.update_canvas,
            accent_color=self.update_canvas,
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

    def on_press(self):
        Clock.unschedule(self._reset_press_state)
        self.is_pressed = True

    def on_release(self):
        Clock.schedule_once(self._reset_press_state, 0.14)
        if self._callback and self.is_active:
            self._callback()

    def _reset_press_state(self, dt):
        self.is_pressed = False

    def set_icon(self, icon_type):
        self.icon_type = icon_type

    def set_color(self, color):
        self.update_canvas()

    def update_canvas(self, *args):
        self.canvas.clear()
        if self.width <= 4 or self.height <= 4:
            return

        bw_src, bh_src = menu_assets.BUTTON_SIZE
        aspect = bw_src / bh_src

        # Пропорциональная посадка клавиши в ячейку (как в метрономе и тюнере)
        max_w = self.width * 0.96
        max_h = self.height * 0.96
        btn_h = max_h
        btn_w = min(max_w, max(btn_h * aspect, self.width * 0.90))
        if btn_w > max_w:
            btn_w = max_w

        bx = round(self.center_x - btn_w * 0.5)
        by = round(self.center_y - btn_h * 0.5)
        btn_w = round(btn_w)
        btn_h = round(btn_h)

        theme_id = settings_manager.theme
        is_light = (theme_id == "light")
        pressed = self.is_pressed
        meta = menu_assets.DOWN_META if pressed else menu_assets.UP_META

        if is_light:
            key_tex = self._down_light if pressed else self._up_light
        elif theme_id == "green":
            key_tex = self._down_green if pressed else self._up_green
        else:
            key_tex = self._down_dark if pressed else self._up_dark

        c = list(self.accent_color)
        r, g, b = float(c[0]), float(c[1]), float(c[2])

        with self.canvas:
            Color(1, 1, 1, 1)
            Rectangle(texture=key_tex, pos=(bx, by), size=(btn_w, btn_h))

            rx_n, ry_n, rw_n, rh_n = meta["rim_box_norm"]
            rim_x = bx + rx_n * btn_w
            rim_y = by + ry_n * btn_h
            rim_w = rw_n * btn_w
            rim_h = rh_n * btn_h
            rim_r = meta["rim_radius_norm"] * btn_h

            if pressed:
                Color(r, g, b, 0.28)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 48), width=dp(2.6))
                Color(min(1.0, r + 0.18), min(1.0, g + 0.18), min(1.0, b + 0.18), 0.95)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 48), width=dp(1.25))
            elif self.is_active:
                Color(r, g, b, 0.22 if is_light else 0.18)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 48), width=dp(1.0))
            else:
                Color(0.5, 0.5, 0.5, 0.12)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 48), width=dp(0.9))

            ico_tex = self._icon_textures.get(self.icon_type)
            if ico_tex is not None:
                icx = bx + btn_w * 0.5
                icy = by + meta["center_y_norm"] * btn_h
                ico_size = round(min(btn_w, btn_h) * 0.70)

                if is_light:
                    Color(1, 1, 1, 0.70)
                else:
                    Color(0, 0, 0, 0.55)
                Rectangle(
                    texture=ico_tex,
                    pos=(round(icx - ico_size * 0.5), round(icy - ico_size * 0.5 - dp(1.1))),
                    size=(ico_size, ico_size),
                )

                if pressed:
                    Color(r, g, b, 0.26)
                    glow_s = round(ico_size * 1.12)
                    Rectangle(
                        texture=ico_tex,
                        pos=(round(icx - glow_s * 0.5), round(icy - glow_s * 0.5)),
                        size=(glow_s, glow_s),
                    )

                if pressed:
                    Color(min(1.0, r + 0.22), min(1.0, g + 0.22), min(1.0, b + 0.22), 0.98)
                elif self.is_active:
                    if is_light:
                        Color(0.22, 0.26, 0.24, 0.85)
                    else:
                        Color(0.84, 0.87, 0.90, 0.84)
                else:
                    if is_light:
                        Color(0.22, 0.26, 0.24, 0.35)
                    else:
                        Color(0.84, 0.87, 0.90, 0.30)

                Rectangle(
                    texture=ico_tex,
                    pos=(round(icx - icx * 0.0 - ico_size * 0.5), round(icy - ico_size * 0.5)),
                    size=(ico_size, ico_size),
                )


class StudioChordsConsole(FloatLayout):
    """Рэковая студийная панель аккордов (dp(74)) с векторной рамкой ниши и винтами."""

    _panel_dark_tex = None
    _panel_green_tex = None
    _panel_light_tex = None

    def __init__(self, height=dp(74), **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (1, None)
        self.height = height

        if StudioChordsConsole._panel_dark_tex is None:
            StudioChordsConsole._panel_dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(menu_assets.PANEL_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioChordsConsole._panel_green_tex = CoreImage(
                io.BytesIO(base64.b64decode(menu_assets.PANEL_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioChordsConsole._panel_light_tex = CoreImage(
                io.BytesIO(base64.b64decode(menu_assets.PANEL_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        with self.canvas.before:
            self._bg_color = Color(1, 1, 1, 1)
            self._bg_rect = Rectangle(
                texture=self._panel_dark_tex,
                pos=self.pos,
                size=self.size,
            )

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)

        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

        self.inner_container = FloatLayout(size_hint=(None, None))
        self.add_widget(self.inner_container)

        self.bind(pos=self._sync_layout, size=self._sync_layout)
        self.update_theme_colors()

    def _sync_layout(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size

        # Геометрия 960x180: стойки по 54px (x=54..906), вертикаль y=22..158
        bay_x = self.x + self.width * (54.0 / 960.0)
        bay_w = self.width * (852.0 / 960.0)
        bay_y = self.y + self.height * (22.0 / 180.0)
        bay_h = self.height * (136.0 / 180.0)

        self.inner_container.pos = (bay_x + dp(2), bay_y + dp(1))
        self.inner_container.size = (max(dp(10), bay_w - dp(4)), max(dp(10), bay_h - dp(2)))

        draw_chords_bay_rim(self._rim_group, bay_x, bay_y, bay_w, bay_h, settings_manager.theme, radius_dp=9)
        draw_chords_screws(self._screws_group, self.x, self.y, self.width, self.height, settings_manager.theme)

    def update_theme_colors(self):
        theme_id = settings_manager.theme
        if theme_id == "light":
            self._bg_rect.texture = self._panel_light_tex
        elif theme_id == "green":
            self._bg_rect.texture = self._panel_green_tex
        else:
            self._bg_rect.texture = self._panel_dark_tex
        self._sync_layout()


class StudioChordsMenu(MDBoxLayout):
    """Панель аппаратных кнопок аккордов с пропорциями и разделителями как в метрономе и тюнере."""

    def __init__(
        self,
        tonality_value="A",
        type_value="Major",
        chord_value="A",
        on_tonality_press=None,
        on_type_press=None,
        on_chord_press=None,
        on_variants_press=None,
        on_mode_toggle=None,
        on_rotate_press=None,
        variants_count=1,
        current_mode="finger",
        chord_count=0,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.orientation = "horizontal"
        self.size_hint = (1, 1)
        self.padding = [dp(2), dp(2), dp(2), dp(2)]
        self.spacing = dp(4)

        self.tonality_item = ChordHardwareButton(
            icon_type="tonality",
            on_press=on_tonality_press,
            is_active=True,
        )
        self.type_item = ChordHardwareButton(
            icon_type="type",
            on_press=on_type_press,
            is_active=True,
        )
        self.chord_item = ChordHardwareButton(
            icon_type="chord",
            on_press=on_chord_press,
            is_active=(chord_count > 1),
        )
        self.variants_item = ChordHardwareButton(
            icon_type="variants",
            on_press=on_variants_press,
            is_active=(variants_count > 1),
        )
        self.mode_item = ChordHardwareButton(
            icon_type="finger" if current_mode == "finger" else "notes",
            on_press=on_mode_toggle,
            is_active=True,
        )
        self.rotate_item = None
        if on_rotate_press is not None:
            self.rotate_item = ChordHardwareButton(
                icon_type="rotate_land",
                on_press=on_rotate_press,
                is_active=True,
            )

        self.center_name_box = AnchorLayout(
            anchor_x="center",
            anchor_y="center",
            size_hint=(1.6, 1),
            padding=[dp(4), 0, dp(4), 0],
        )
        self.center_name_label = MDLabel(
            text=chord_value or "A",
            font_size=sp(22),
            bold=True,
            halign="center",
            valign="middle",
            size_hint=(1, 1),
            theme_text_color="Custom",
            text_color=[1.0, 0.95, 0.85, 0.95],
        )
        self.center_name_label.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        self.center_name_box.add_widget(self.center_name_label)

        self._center_visible = False

        self.bind(pos=self._draw_dividers, size=self._draw_dividers, children=self._draw_dividers)
        self._rebuild_slots()
        self.update_theme_colors()

    def _draw_dividers(self, *args):
        """Рисует студийные вертикальные разделители строго по центру между пэдами."""
        self.canvas.after.clear()
        if len(self.children) < 2 or self.height <= dp(10):
            return

        is_light = settings_manager.theme == "light"
        ordered = sorted(self.children, key=lambda w: w.x)
        y1 = self.y + dp(5)
        y2 = self.top - dp(5)

        with self.canvas.after:
            for i in range(len(ordered) - 1):
                left_w = ordered[i]
                right_w = ordered[i + 1]
                mid_x = round((left_w.right + right_w.x) * 0.5)
                Color(0.03, 0.04, 0.05, 0.85 if not is_light else 0.35)
                Line(points=[mid_x - dp(0.6), y1, mid_x - dp(0.6), y2], width=dp(1.1))
                Color(1.0, 1.0, 1.0, 0.14 if not is_light else 0.55)
                Line(points=[mid_x + dp(0.7), y1, mid_x + dp(0.7), y2], width=dp(0.9))

    def _rebuild_slots(self):
        self.clear_widgets()
        items_left = [self.tonality_item, self.type_item, self.chord_item]
        items_right = [self.variants_item, self.mode_item]
        if self.rotate_item is not None:
            items_right.append(self.rotate_item)

        for item in items_left:
            self.add_widget(item)
        if self._center_visible:
            self.add_widget(self.center_name_box)
        for item in items_right:
            self.add_widget(item)
        Clock.schedule_once(self._draw_dividers, 0)

    def set_center_chord_name(self, visible, chord_text=""):
        if visible:
            text = (chord_text or "?").strip()
            self.center_name_label.text = text
            fs = 22 if len(text) <= 4 else (18 if len(text) <= 7 else (15 if len(text) <= 10 else 12))
            self.center_name_label.font_size = sp(fs)
        if self._center_visible != visible:
            self._center_visible = visible
            self._rebuild_slots()

    def set_icons_rotation(self, angle):
        pass

    def update_theme_colors(self):
        theme_id = settings_manager.theme
        if theme_id == "dark":
            self.center_name_label.text_color = [1.0, 0.5, 0.0, 1]
        elif theme_id == "light":
            self.center_name_label.text_color = [0.1, 0.55, 0.3, 1]
        else:
            self.center_name_label.text_color = [1.0, 0.95, 0.85, 0.95]

        for btn in (
            self.tonality_item, self.type_item, self.chord_item,
            self.variants_item, self.mode_item, self.rotate_item,
        ):
            if btn is not None:
                btn.update_theme_colors()
        self._draw_dividers()

    def update_chord(self, chord_count):
        self.chord_item.is_active = chord_count > 1

    def update_variants(self, count):
        self.variants_item.is_active = count > 1

    def update_mode(self, mode):
        is_finger = mode == "finger"
        self.mode_item.set_icon("finger" if is_finger else "notes")


class SearchHardwareButton(ButtonBehavior, Widget):
    """Компактная симметричная аппаратная клавиша «Найти»."""

    text = StringProperty("Найти")
    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.88, 0.28, 1.0])

    def __init__(self, text="Найти", on_release=None, **kwargs):
        super().__init__(**kwargs)
        self.text = text
        self._callback = on_release
        self.size_hint = (None, 1)
        self.width = dp(76)

        self.bind(
            pos=self.update_canvas,
            size=self.update_canvas,
            text=self.update_canvas,
            is_pressed=self.update_canvas,
            accent_color=self.update_canvas,
        )
        self.update_theme_colors()

    def update_theme_colors(self):
        self.accent_color = ChordHardwareButton._get_theme_glow(settings_manager.theme)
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

        x, y, w, h = round(self.x), round(self.y), round(self.width), round(self.height)
        is_light = settings_manager.theme == "light"
        pressed = self.is_pressed
        c = list(self.accent_color)
        r, g, b = float(c[0]), float(c[1]), float(c[2])
        rad = min(dp(8), min(w, h) * 0.36)

        with self.canvas:
            Color(0.02, 0.03, 0.04, 0.96) if not is_light else Color(0.56, 0.60, 0.58, 0.92)
            RoundedRectangle(pos=(x, y), size=(w, h), radius=[rad])

            inset = dp(1.5)
            kx = x + inset
            ky = y + (dp(1.0) if pressed else inset)
            kw = max(dp(4), w - inset * 2)
            kh = max(dp(4), h - inset * 2)
            kr = max(dp(3), rad - inset)

            if is_light:
                base_v = 0.78 if pressed else 0.88
                Color(base_v, base_v + 0.01, base_v, 1.0)
            else:
                base_v = 0.16 if pressed else 0.22
                Color(base_v, base_v + 0.015, base_v + 0.025, 1.0)
            RoundedRectangle(pos=(kx, ky), size=(kw, kh), radius=[kr])

            if not pressed:
                Color(1.0, 1.0, 1.0, 0.28 if is_light else 0.09)
                RoundedRectangle(
                    pos=(kx + dp(1), ky + kh * 0.50),
                    size=(kw - dp(2), kh * 0.46),
                    radius=[kr, kr, dp(2), dp(2)],
                )

            if pressed:
                Color(r, g, b, 0.34)
                Line(rounded_rectangle=(kx, ky, kw, kh, kr, 48), width=dp(2.0))
                Color(min(1.0, r + 0.2), min(1.0, g + 0.2), min(1.0, b + 0.2), 0.98)
                Line(rounded_rectangle=(kx, ky, kw, kh, kr, 48), width=dp(1.1))
            else:
                Color(r, g, b, 0.36 if is_light else 0.30)
                Line(rounded_rectangle=(kx, ky, kw, kh, kr, 48), width=dp(1.0))

            txt_col = (
                (0.12, 0.22, 0.16, 0.96)
                if is_light
                else (min(1.0, r + 0.28), min(1.0, g + 0.28), min(1.0, b + 0.28), 0.98)
            )
            lbl = CoreLabel(text=self.text, font_size=sp(14), bold=True, color=txt_col)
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


class StudioSearchBar(FloatLayout):
    """Симметричная студийная рэковая панель поиска аккордов с векторной рамкой ниши и винтами."""

    _bg_dark_tex = None
    _bg_green_tex = None
    _bg_light_tex = None

    def __init__(self, on_search=None, on_clear=None, **kwargs):
        super().__init__(**kwargs)
        self.on_search = on_search
        self.on_clear = on_clear
        self.current_query = ""
        self.size_hint = (1, None)
        self.height = dp(50)

        if StudioSearchBar._bg_dark_tex is None:
            StudioSearchBar._bg_dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(menu_assets.SEARCH_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioSearchBar._bg_green_tex = CoreImage(
                io.BytesIO(base64.b64decode(menu_assets.SEARCH_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioSearchBar._bg_light_tex = CoreImage(
                io.BytesIO(base64.b64decode(menu_assets.SEARCH_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        with self.canvas.before:
            self._bg_color = Color(1, 1, 1, 1)
            self._bg_rect = Rectangle(
                texture=self._bg_dark_tex,
                pos=self.pos,
                size=self.size,
            )

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)

        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

        self.inner_box = MDBoxLayout(
            orientation="horizontal",
            size_hint=(None, None),
            padding=[dp(10), dp(3.0), dp(4), dp(4.0)],
            spacing=dp(4),
        )

        self.search_field = TextInput(
            multiline=False,
            size_hint=(1, 1),
            font_size=sp(15.5),
            background_color=[0, 0, 0, 0],
            background_normal="",
            background_active="",
            padding=[dp(2), dp(8), dp(2), dp(8)],
            on_text_validate=self._on_search_pressed,
        )
        self.search_field.bind(
            text=self._on_text_change,
            height=self._center_text_vertically,
            line_height=self._center_text_vertically,
        )

        self.clear_wrapper = MDCard(
            size_hint=(None, None),
            size=(dp(26), dp(26)),
            radius=[dp(13)] * 4,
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

        self.search_btn = SearchHardwareButton(
            text=get_text("find", "Найти"),
            on_release=self._on_search_pressed,
        )

        self.inner_box.add_widget(self.search_field)
        self.inner_box.add_widget(self.clear_wrapper)
        self.inner_box.add_widget(self.search_btn)
        self.add_widget(self.inner_box)

        self.bind(pos=self._sync_layout, size=self._sync_layout)
        self.update_language()
        self.update_theme_colors()

    def _center_text_vertically(self, *args):
        pad_y = max(0.0, (self.search_field.height - self.search_field.line_height) * 0.5)
        self.search_field.padding = [dp(2), pad_y, dp(2), pad_y]

    def _sync_layout(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size

        # Геометрия 960x120: стойки по 54px (x=54..906), вертикаль y=20..100
        bay_x = self.x + self.width * (54.0 / 960.0)
        bay_w = self.width * (852.0 / 960.0)
        bay_y = self.y + self.height * (20.0 / 120.0)
        bay_h = self.height * (80.0 / 120.0)

        self.inner_box.pos = (bay_x, bay_y)
        self.inner_box.size = (max(dp(20), bay_w), max(dp(16), bay_h))
        self._center_text_vertically()

        draw_chords_bay_rim(self._rim_group, bay_x, bay_y, bay_w, bay_h, settings_manager.theme, radius_dp=8)
        draw_chords_screws(self._screws_group, self.x, self.y, self.width, self.height, settings_manager.theme)

    def update_language(self):
        self.search_field.hint_text = get_text("search", "Поиск")
        self.search_btn.text = get_text("find", "Найти")

    def update_theme_colors(self):
        theme_id = settings_manager.theme
        if theme_id == "light":
            self._bg_rect.texture = self._bg_light_tex
            self.search_field.foreground_color = [0.12, 0.16, 0.14, 1]
            self.search_field.hint_text_color = [0.45, 0.50, 0.48, 0.9]
            self.search_field.cursor_color = [0.08, 0.58, 0.30, 1]
            self.clear_btn.icon_color = [0.35, 0.42, 0.38, 0.85]
        elif theme_id == "dark":
            self._bg_rect.texture = self._bg_dark_tex
            self.search_field.foreground_color = [0.95, 0.96, 0.98, 1]
            self.search_field.hint_text_color = [0.62, 0.65, 0.68, 0.75]
            self.search_field.cursor_color = [1.0, 0.50, 0.0, 1]
            self.clear_btn.icon_color = [1.0, 0.55, 0.15, 0.9]
        else:
            self._bg_rect.texture = self._bg_green_tex
            self.search_field.foreground_color = [0.92, 0.98, 0.94, 1]
            self.search_field.hint_text_color = [0.60, 0.74, 0.66, 0.72]
            self.search_field.cursor_color = [0.18, 0.88, 0.28, 1]
            self.clear_btn.icon_color = [0.35, 0.88, 0.48, 0.9]
        self.search_btn.update_theme_colors()
        self._sync_layout()

    def _on_text_change(self, instance, text):
        self.current_query = text
        if text.strip():
            self.clear_wrapper.opacity = 1
            self.clear_wrapper.disabled = False
        else:
            self.clear_wrapper.opacity = 0
            self.clear_wrapper.disabled = True

    def _on_search_pressed(self, *args):
        if self.on_search:
            text = self.search_field.text.strip()
            if text:
                self.on_search(text)

    def _on_clear_pressed(self, instance):
        self.search_field.text = ""
        self.clear_wrapper.opacity = 0
        self.clear_wrapper.disabled = True
        self.current_query = ""
        if self.on_clear:
            self.on_clear()
        self.search_field.focus = False

    def clear(self):
        self.search_field.text = ""
        self.clear_wrapper.opacity = 0
        self.clear_wrapper.disabled = True
        self.current_query = ""

    def focus(self):
        self.search_field.focus = True


class GriffSideArrowButton(ButtonBehavior, Widget):
    """Вертикальная клавиша пагинации, встроенная в боковую стойку рамы грифа."""

    direction = StringProperty("left")
    is_active = BooleanProperty(True)
    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.88, 0.28, 1.0])

    def __init__(self, direction="left", on_press=None, is_active=True, **kwargs):
        super().__init__(**kwargs)
        self.direction = direction
        self.is_active = is_active
        self._callback = on_press
        self.size_hint = (None, None)

        self.bind(
            pos=self.update_canvas,
            size=self.update_canvas,
            direction=self.update_canvas,
            is_active=self.update_canvas,
            is_pressed=self.update_canvas,
            accent_color=self.update_canvas,
        )
        self.update_theme_colors()

    def update_theme_colors(self):
        self.accent_color = ChordHardwareButton._get_theme_glow(settings_manager.theme)
        self.update_canvas()

    def on_press(self):
        Clock.unschedule(self._reset_press)
        self.is_pressed = True

    def on_release(self):
        Clock.schedule_once(self._reset_press, 0.14)
        if self._callback and self.is_active:
            self._callback()

    def _reset_press(self, dt):
        self.is_pressed = False

    def update_canvas(self, *args):
        self.canvas.clear()
        if self.width <= 4 or self.height <= 4:
            return

        if not ChordHardwareButton._textures_loaded:
            ChordHardwareButton()

        btn_w = round(self.width)
        btn_h = round(self.height)
        bx = round(self.x)
        by = round(self.y)

        theme_id = settings_manager.theme
        is_light = (theme_id == "light")
        pressed = self.is_pressed
        meta = menu_assets.DOWN_META if pressed else menu_assets.UP_META

        if is_light:
            key_tex = ChordHardwareButton._down_light if pressed else ChordHardwareButton._up_light
        elif theme_id == "green":
            key_tex = ChordHardwareButton._down_green if pressed else ChordHardwareButton._up_green
        else:
            key_tex = ChordHardwareButton._down_dark if pressed else ChordHardwareButton._up_dark

        c = list(self.accent_color)
        r, g, b = float(c[0]), float(c[1]), float(c[2])

        with self.canvas:
            Color(1, 1, 1, 1)
            Rectangle(texture=key_tex, pos=(bx, by), size=(btn_w, btn_h))

            rx_n, ry_n, rw_n, rh_n = meta["rim_box_norm"]
            rim_x = bx + rx_n * btn_w
            rim_y = by + ry_n * btn_h
            rim_w = rw_n * btn_w
            rim_h = rh_n * btn_h
            rim_r = min(dp(10), min(rim_w, rim_h) * 0.35)

            if pressed:
                Color(r, g, b, 0.34)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 48), width=dp(2.4))
                Color(min(1.0, r + 0.2), min(1.0, g + 0.2), min(1.0, b + 0.2), 0.98)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 48), width=dp(1.25))
            elif self.is_active:
                Color(r, g, b, 0.32 if is_light else 0.26)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 48), width=dp(1.1))
            else:
                Color(0.5, 0.5, 0.5, 0.14)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 48), width=dp(0.9))

            cx = bx + btn_w * 0.5
            cy = by + meta["center_y_norm"] * btn_h
            aw = min(dp(6), btn_w * 0.24)
            ah = min(dp(11), btn_h * 0.12)

            if self.direction == "left":
                pts = [cx + aw, cy + ah, cx - aw, cy, cx + aw, cy - ah]
            else:
                pts = [cx - aw, cy + ah, cx + aw, cy, cx - aw, cy - ah]

            Color(1, 1, 1, 0.65) if is_light else Color(0, 0, 0, 0.60)
            Line(
                points=[pts[0], pts[1] - dp(1), pts[2], pts[3] - dp(1), pts[4], pts[5] - dp(1)],
                width=dp(2.1),
                cap="round",
                joint="round",
            )

            if pressed:
                Color(min(1.0, r + 0.25), min(1.0, g + 0.25), min(1.0, b + 0.25), 1.0)
            elif self.is_active:
                Color(0.18, 0.24, 0.21, 0.92) if is_light else Color(0.88, 0.92, 0.94, 0.92)
            else:
                Color(0.35, 0.38, 0.40, 0.35) if is_light else Color(0.84, 0.87, 0.90, 0.28)
            Line(points=pts, width=dp(2.1), cap="round", joint="round")


class StudioGriffCard(MDBoxLayout):
    """Студийная металлическая карточка грифа с векторной рамкой ниши и 4 круглыми винтами."""

    has_variants = BooleanProperty(False)
    left_pressed = BooleanProperty(False)
    right_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.95, 0.38, 1.0])

    _bg_dark_tex = None
    _bg_green_tex = None
    _bg_light_tex = None

    def __init__(self, on_prev_variant=None, on_next_variant=None, show_chevrons=True, **kwargs):
        super().__init__(**kwargs)
        self.on_prev_variant = on_prev_variant
        self.on_next_variant = on_next_variant
        self.show_chevrons = show_chevrons

        self.orientation = "vertical"
        self.size_hint = (1, 1)
        self.padding = [dp(22), dp(18), dp(22), dp(16)]
        self.spacing = dp(0)

        if StudioGriffCard._bg_dark_tex is None:
            StudioGriffCard._bg_dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(menu_assets.GRIFF_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioGriffCard._bg_green_tex = CoreImage(
                io.BytesIO(base64.b64decode(menu_assets.GRIFF_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioGriffCard._bg_light_tex = CoreImage(
                io.BytesIO(base64.b64decode(menu_assets.GRIFF_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        with self.canvas.before:
            self._bg_color = Color(1, 1, 1, 1)
            self._bg_rect = Rectangle(
                texture=self._bg_dark_tex,
                pos=self.pos,
                size=self.size,
            )

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)

        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

        self._chevrons_group = InstructionGroup()
        self.canvas.after.add(self._chevrons_group)

        self.bind(
            pos=self._redraw_all,
            size=self._redraw_all,
            has_variants=self._redraw_all,
            left_pressed=self._redraw_all,
            right_pressed=self._redraw_all,
            accent_color=self._redraw_all,
        )
        self.update_theme_colors()

    def set_variants_available(self, available):
        self.has_variants = bool(available)

    def _redraw_all(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size

        if self.width > 10 and self.height > 10:
            # Единая геометрия 960x640: стойки 54px (x=54..906), вертикаль y=26..614
            bay_x = self.x + self.width * (54.0 / 960.0)
            bay_w = self.width * (852.0 / 960.0)
            bay_y = self.y + self.height * (26.0 / 640.0)
            bay_h = self.height * (588.0 / 640.0)

            pad_x = self.width * (54.0 / 960.0)
            pad_y = self.height * (26.0 / 640.0)
            new_pad = [pad_x, pad_y, pad_x, pad_y]
            if (
                abs(self.padding[0] - pad_x) > 0.5
                or abs(self.padding[1] - pad_y) > 0.5
            ):
                self.padding = new_pad

            draw_chords_bay_rim(self._rim_group, bay_x, bay_y, bay_w, bay_h, settings_manager.theme, radius_dp=9)
            draw_chords_screws(self._screws_group, self.x, self.y, self.width, self.height, settings_manager.theme)
            self._draw_side_chevrons()

    def _draw_side_chevrons(self):
        """Рисует одиночные чёткие аппаратные стрелки-шевроны (< / >) по центру левой и правой стоек рамы."""
        self._chevrons_group.clear()
        if not self.show_chevrons or self.width <= 10 or self.height <= 10:
            return

        is_light = settings_manager.theme == "light"
        r, g, b, _ = self.accent_color
        active = self.has_variants

        left_cx = self.x + self.width * (30.0 / 960.0)
        right_cx = self.x + self.width * (930.0 / 960.0)
        cy = self.center_y

        aw = max(dp(3.8), self.width * (10.5 / 960.0))
        ah = max(dp(7.5), self.height * (20.0 / 640.0))

        for side, cx, pressed in (("left", left_cx, self.left_pressed), ("right", right_cx, self.right_pressed)):
            pts = (
                [cx + aw * 0.5, cy + ah * 0.5, cx - aw * 0.5, cy, cx + aw * 0.5, cy - ah * 0.5]
                if side == "left"
                else [cx - aw * 0.5, cy + ah * 0.5, cx + aw * 0.5, cy, cx - aw * 0.5, cy - ah * 0.5]
            )
            pts_sh = [pts[0], pts[1] - dp(1.0), pts[2], pts[3] - dp(1.0), pts[4], pts[5] - dp(1.0)]

            if active:
                glow_a = 0.48 if pressed else 0.24
                self._chevrons_group.add(Color(r, g, b, glow_a))
                self._chevrons_group.add(Line(points=pts, width=dp(4.0), cap="round", joint="round"))
                self._chevrons_group.add(Color(1, 1, 1, 0.55) if is_light else Color(0, 0, 0, 0.75))
                self._chevrons_group.add(Line(points=pts_sh, width=dp(2.0), cap="round", joint="round"))

            if pressed and active:
                self._chevrons_group.add(Color(min(1.0, r + 0.25), min(1.0, g + 0.25), min(1.0, b + 0.25), 1.0))
            elif active:
                self._chevrons_group.add(Color(r, g, b, 0.96))
            else:
                self._chevrons_group.add(Color(0.28, 0.32, 0.30, 0.38) if is_light else Color(0.75, 0.80, 0.84, 0.28))
            self._chevrons_group.add(Line(points=pts, width=dp(2.0), cap="round", joint="round"))

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)

        rail_w = max(dp(24), self.width * (56.0 / 960.0))
        if touch.x <= self.x + rail_w:
            if self.has_variants:
                self.left_pressed = True
                Clock.schedule_once(lambda dt: setattr(self, "left_pressed", False), 0.16)
            if self.on_prev_variant:
                self.on_prev_variant()
            return True
        elif touch.x >= self.right - rail_w:
            if self.has_variants:
                self.right_pressed = True
                Clock.schedule_once(lambda dt: setattr(self, "right_pressed", False), 0.16)
            if self.on_next_variant:
                self.on_next_variant()
            return True

        return super().on_touch_down(touch)

    def update_theme_colors(self):
        theme_id = settings_manager.theme
        if theme_id == "light":
            self._bg_rect.texture = self._bg_light_tex
            self.accent_color = [0.06, 0.58, 0.28, 1.0]
        elif theme_id == "green":
            self._bg_rect.texture = self._bg_green_tex
            self.accent_color = [0.18, 0.95, 0.38, 1.0]
        else:
            self._bg_rect.texture = self._bg_dark_tex
            self.accent_color = [1.0, 0.52, 0.04, 1.0]
        self._redraw_all()


class StudioChordNameBadge(FloatLayout):
    """Студийный LED-шильдик с 4 винтами и автошириной под название аккорда."""

    text = StringProperty("")
    led_color = ListProperty([0.18, 0.95, 0.38, 1.0])

    _panel_dark = None
    _panel_light = None

    def __init__(self, badge_height=dp(34), font_size=sp(18), bold=True, min_width=dp(96), max_width=dp(290), **kwargs):
        super().__init__(**kwargs)
        self._min_w = min_width
        self._max_w = max_width
        self.size_hint = (None, None)
        self.height = badge_height
        self.width = min_width
        self.pos_hint = {"center_x": 0.5, "center_y": 0.5}

        if StudioChordNameBadge._panel_dark is None:
            from data.favorites import pagination_assets
            StudioChordNameBadge._panel_dark = CoreImage(
                io.BytesIO(base64.b64decode(pagination_assets.COUNTER_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioChordNameBadge._panel_light = CoreImage(
                io.BytesIO(base64.b64decode(pagination_assets.COUNTER_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        self.label = Label(
            text="",
            font_size=font_size,
            bold=bold,
            halign="center",
            valign="middle",
            shorten=True,
            shorten_from="right",
            size_hint=(0.82, 1),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
        )
        self.label.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        self.add_widget(self.label)

        self.bind(
            pos=self._redraw,
            size=self._redraw,
            text=self._on_text_changed,
            led_color=self._apply_colors,
        )
        self.update_theme_colors()

    def _on_text_changed(self, inst, val):
        txt = str(val).strip() if val else ""
        self.label.text = txt
        if not txt:
            self.opacity = 0
            return
        self.opacity = 1
        core = CoreLabel(text=txt, font_size=self.label.font_size, bold=self.label.bold)
        core.refresh()
        text_w = core.texture.width if core.texture else 0
        target_w = text_w + dp(46)
        self.width = max(self._min_w, min(self._max_w, target_w))
        self._redraw()

    def update_theme_colors(self):
        theme_id = settings_manager.theme
        if theme_id == "light":
            self.led_color = [0.12, 0.85, 0.45, 1.0]
        elif theme_id == "dark":
            self.led_color = [1.0, 0.52, 0.04, 1.0]
        else:
            self.led_color = [0.18, 0.95, 0.38, 1.0]

    def _apply_colors(self, *args):
        r, g, b, _ = self.led_color
        self.label.color = [min(1.0, r + 0.28), min(1.0, g + 0.28), min(1.0, b + 0.28), 1.0]
        self._redraw()

    def _redraw(self, *args):
        self.canvas.before.clear()
        self.canvas.after.clear()
        if self.width <= 4 or self.height <= 4 or self.opacity < 0.05:
            return

        from data.favorites import pagination_assets

        is_light = settings_manager.theme == "light"
        panel_tex = self._panel_light if is_light else self._panel_dark
        r, g, b, _ = self.led_color

        gx_n, gy_n, gw_n, gh_n = pagination_assets.COUNTER_META["glass_box_norm"]
        gx = self.x + gx_n * self.width
        gy = self.y + gy_n * self.height
        gw = gw_n * self.width
        gh = gh_n * self.height
        gr = pagination_assets.COUNTER_META["glass_radius_norm"] * self.height

        with self.canvas.before:
            Color(1, 1, 1, 1)
            Rectangle(texture=panel_tex, pos=self.pos, size=self.size)
            Color(r, g, b, 0.12)
            Rectangle(pos=(gx, gy), size=(gw, gh))

        with self.canvas.after:
            Color(r, g, b, 0.55)
            Line(rounded_rectangle=(gx, gy, gw, gh, gr, 48), width=dp(1.1))


class StudioSelectorKey(ButtonBehavior, Widget):
    """Аппаратная клавиша выбора тональности/типа/аккорда в стиле StudioLetterKey."""

    btn_text = StringProperty("")
    is_selected = BooleanProperty(False)
    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.88, 0.28, 1.0])

    def __init__(self, text, on_press=None, **kwargs):
        super().__init__(**kwargs)
        self.btn_text = text
        self.on_press_callback = on_press
        self.size_hint = (None, 1)
        self.width = dp(42)

        self.bind(
            pos=self.update_canvas,
            size=self.update_canvas,
            btn_text=self.update_canvas,
            is_selected=self.update_canvas,
            is_pressed=self.update_canvas,
            accent_color=self.update_canvas,
        )
        self.update_theme_colors()

    def update_theme_colors(self):
        self.accent_color = ChordHardwareButton._get_theme_glow(settings_manager.theme)
        self.update_canvas()

    def set_selected(self, selected):
        if self.is_selected != selected:
            self.is_selected = selected

    def set_rotation(self, angle):
        pass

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

        if self.is_pressed or self.is_selected:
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
                lit_rim=False,
            )
            txt_col = (
                (0.06, 0.48, 0.24, 1.0)
                if is_light
                else (min(1.0, r + 0.26), min(1.0, g + 0.26), min(1.0, b + 0.26), 1.0)
            )
        else:
            kx, ky, kw, kh = bx, by, bw, bh
            txt_col = (0.20, 0.24, 0.22, 0.88) if is_light else (0.82, 0.86, 0.88, 0.82)

        with self.canvas:
            lbl = CoreLabel(text=self.btn_text, font_size=sp(15), bold=True, color=txt_col)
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


class StudioBaseSelectorMenu(MDBoxLayout):
    """Горизонтальное подменю с аппаратными стрелками < / > и клавишами в стиле алфавита."""

    def __init__(self, on_confirm, on_cancel, **kwargs):
        super().__init__(**kwargs)
        self.on_confirm = on_confirm
        self.on_cancel = on_cancel
        self.is_visible = False
        self.orientation = "horizontal"
        self.size_hint = (1, 1)
        self.md_bg_color = [0, 0, 0, 0]
        self.padding = [dp(4), dp(4), dp(4), dp(4)]
        self.spacing = dp(4)

        self.buttons = []
        self.current_selection = None
        self._current_rotation = 0

        self.left_arrow_btn = AlfaArrowPad(direction="left", on_release=lambda: self.scroll_by(-1))
        self.right_arrow_btn = AlfaArrowPad(direction="right", on_release=lambda: self.scroll_by(1))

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

        self._populate_items()
        self.scroll.add_widget(self.container)
        self.add_widget(self.left_arrow_btn)
        self.add_widget(self.scroll)
        self.add_widget(self.right_arrow_btn)
        self.update_theme_colors()

    def set_items_rotation(self, angle):
        self._current_rotation = angle

    def reset_scroll_if_needed(self):
        if self.scroll and self.container:
            if self.container.width <= self.scroll.width:
                self.scroll.scroll_x = 0
            else:
                self.scroll.scroll_x = max(0.0, min(1.0, self.scroll.scroll_x))

    def scroll_by(self, direction):
        new_scroll = max(0.0, min(1.0, self.scroll.scroll_x + direction * 0.22))
        Animation(scroll_x=new_scroll, duration=0.2, t="out_quad").start(self.scroll)

    def update_theme_colors(self):
        self.left_arrow_btn.update_theme_colors()
        self.right_arrow_btn.update_theme_colors()
        for btn in self.buttons:
            btn.update_theme_colors()

    def _populate_items(self):
        pass

    def _get_button_width(self, text):
        return max(dp(44), len(text) * dp(10.5) + dp(20))

    def _highlight_current(self):
        for btn in self.buttons:
            btn.set_selected(btn.btn_text == self.current_selection)

    def _on_item_press(self, value):
        self.current_selection = value
        self._highlight_current()
        if self.on_confirm:
            self.on_confirm(value)

    def show(self):
        self.is_visible = True
        self.opacity = 1
        self.disabled = False
        Clock.schedule_once(lambda dt: self.reset_scroll_if_needed(), 0)

    def hide(self):
        self.is_visible = False
        self.opacity = 0
        self.disabled = True