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
from kivy.uix.modalview import ModalView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDIcon, MDLabel

from songs_alfa_utils.menu_widget import _draw_crisp_hardware_key
from state.settings_state import settings_state as settings_manager

try:
    from data.profile import profile_assets
    if not hasattr(profile_assets, "PANEL_DARK_B64"):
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
            "modal_bg": [0.93, 0.95, 0.94, 0.99],
            "modal_line": [0.08, 0.58, 0.30, 0.55],
            "divider": [0.10, 0.52, 0.28, 0.32],
            "hint_color": [0.45, 0.52, 0.49, 0.85],
            "danger": [0.85, 0.22, 0.22, 1.0],
            "warning": [0.90, 0.48, 0.08, 1.0],
            "success": [0.08, 0.62, 0.32, 1.0],
        }
    elif theme_id == "dark":
        return {
            "accent": [1.0, 0.52, 0.04, 1.0],
            "text_primary": [0.96, 0.97, 0.98, 1.0],
            "text_secondary": [0.68, 0.72, 0.77, 0.88],
            "well_bg": [0.05, 0.06, 0.08, 0.96],
            "well_line": [0.30, 0.34, 0.39, 0.55],
            "well_focus": [1.0, 0.52, 0.04, 0.95],
            "modal_bg": [0.09, 0.10, 0.13, 0.98],
            "modal_line": [1.0, 0.52, 0.04, 0.55],
            "divider": [1.0, 0.52, 0.04, 0.28],
            "hint_color": [0.50, 0.54, 0.60, 0.85],
            "danger": [0.96, 0.30, 0.30, 1.0],
            "warning": [1.0, 0.62, 0.12, 1.0],
            "success": [0.22, 0.84, 0.42, 1.0],
        }
    return {
        "accent": [0.18, 0.92, 0.40, 1.0],
        "text_primary": [0.94, 0.99, 0.96, 1.0],
        "text_secondary": [0.66, 0.82, 0.74, 0.88],
        "well_bg": [0.04, 0.07, 0.06, 0.96],
        "well_line": [0.20, 0.44, 0.32, 0.58],
        "well_focus": [0.18, 0.92, 0.40, 0.95],
        "modal_bg": [0.07, 0.11, 0.09, 0.98],
        "modal_line": [0.18, 0.92, 0.40, 0.55],
        "divider": [0.18, 0.92, 0.40, 0.28],
        "hint_color": [0.46, 0.64, 0.55, 0.85],
        "danger": [0.96, 0.32, 0.32, 1.0],
        "warning": [1.0, 0.64, 0.14, 1.0],
        "success": [0.18, 0.92, 0.40, 1.0],
    }


class StudioProfileRackBox(MDBoxLayout):
    """Единая студийная рэковая панель профиля с металлической рамкой и 4 винтами."""

    _tex_cache = {}

    def __init__(self, preset="FULL", **kwargs):
        super().__init__(**kwargs)
        self.preset = preset.upper()
        self.orientation = "vertical"
        self.padding = [dp(24), dp(18), dp(24), dp(18)]
        self.spacing = dp(12)

        self._ensure_textures()
        self.bind(pos=self._redraw, size=self._redraw)
        self.update_theme_colors()

    @classmethod
    def _ensure_textures(cls):
        if cls._tex_cache:
            return
        for th in ("DARK", "GREEN", "LIGHT"):
            b64_full = getattr(profile_assets, f"PANEL_{th}_B64", None)
            if b64_full:
                cls._tex_cache[("FULL", th.lower())] = CoreImage(
                    io.BytesIO(base64.b64decode(b64_full)), ext="png"
                ).texture
            for p in ("TOP", "MID", "BOT"):
                b64_data = getattr(profile_assets, f"PANEL_{p}_{th}_B64", None)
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
        tex = self._tex_cache.get((self.preset, theme_id)) or self._tex_cache.get(("FULL", theme_id))
        if not tex:
            return

        with self.canvas.before:
            Color(1, 1, 1, 1)
            Rectangle(texture=tex, pos=self.pos, size=self.size)


class StudioProfileDivider(Widget):
    """Тонкий неоновый разделитель между строками данных."""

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
            Line(points=[self.x + dp(6), self.center_y, self.right - dp(6), self.center_y], width=dp(1.0))


class StudioProfileInfoRow(MDBoxLayout):
    """Чистая информационная строка без фонового прямоугольника (иконка + текст)."""

    def __init__(self, icon_name="account-outline", text="—", bold=False, is_accent=False, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "horizontal"
        self.size_hint = (1, None)
        self.height = dp(28)
        self.padding = [dp(8), 0, dp(8), 0]
        self.spacing = dp(9)
        self._is_accent = is_accent

        self.icon_w = MDIcon(
            icon=icon_name,
            font_size=sp(17),
            size_hint=(None, 1),
            width=dp(20),
            halign="center",
            valign="middle",
            theme_text_color="Custom",
        )
        self.title_lbl = MDLabel(
            text=text,
            font_size=sp(13),
            bold=bold,
            max_lines=1,
            valign="middle",
            size_hint=(1, 1),
            shorten=True,
            shorten_from="right",
            theme_text_color="Custom",
        )

        self.add_widget(self.icon_w)
        self.add_widget(self.title_lbl)
        self.update_theme_colors()

    def set_accent(self, is_accent: bool):
        self._is_accent = is_accent
        self.update_theme_colors()

    def update_theme_colors(self):
        pal = get_profile_palette(settings_manager.theme)
        self.icon_w.text_color = pal["accent"]
        self.title_lbl.text_color = pal["accent"] if self._is_accent else pal["text_primary"]


class StudioProfileInputWell(MDBoxLayout):
    """Утопленный аппаратный слот ввода для модальных окон профиля."""

    def __init__(self, icon_name, hint_text="", password=False, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "horizontal"
        self.size_hint = (1, None)
        self.height = dp(46)
        self.padding = [dp(10), 0, dp(8), 0]
        self.spacing = dp(8)
        self._is_password = password

        with self.canvas.before:
            self._bg_col = Color(0.05, 0.08, 0.07, 0.96)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(10)])
        with self.canvas.after:
            self._line_col = Color(0.25, 0.40, 0.34, 0.55)
            self._line = Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, dp(10)),
                width=dp(1.1),
            )
        self.bind(pos=self._sync_bg, size=self._sync_bg)

        self.icon_w = MDIcon(
            icon=icon_name,
            font_size=sp(18),
            halign="center",
            valign="middle",
            size_hint=(None, 1),
            width=dp(22),
            theme_text_color="Custom",
        )

        self.text_input = TextInput(
            hint_text=hint_text,
            password=password,
            multiline=False,
            font_size=sp(14),
            background_normal="",
            background_active="",
            background_color=[0, 0, 0, 0],
            padding=[dp(2), dp(10), dp(2), dp(10)],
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
        instance.padding = [dp(2), v_pad, dp(2), v_pad]

    def _sync_bg(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._line.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(10))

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
        self.width = dp(24)
        self.icon_w = MDIcon(
            icon="eye-off-outline",
            font_size=sp(17),
            halign="center",
            valign="middle",
            theme_text_color="Custom",
        )
        self.add_widget(self.icon_w)

    def on_release(self):
        if self.on_toggle:
            self.on_toggle()


class StudioProfileHardwareButton(ButtonBehavior, Widget):
    """Аппаратная металлическая клавиша с иконкой, текстом (по центру или слева) и стрелкой справа."""

    text = StringProperty("")
    icon_name = StringProperty("")
    variant = StringProperty("accent")
    align = StringProperty("center")
    show_arrow = BooleanProperty(False)
    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.92, 0.40, 1.0])

    def __init__(self, text="", icon_name="", variant="accent", align="center",
                 show_arrow=False, on_release=None, **kwargs):
        super().__init__(**kwargs)
        self.text = text
        self.icon_name = icon_name
        self.variant = variant
        self.align = align
        self.show_arrow = show_arrow
        self._on_release_cb = on_release
        self.size_hint = (1, None)
        self.height = kwargs.get("height", dp(40))
        self._icon_w = MDIcon(
            icon=icon_name or "circle-small",
            font_size=sp(18),
            halign="center",
            valign="middle",
            size=(dp(20), dp(20)),
            opacity=1.0 if icon_name else 0.0,
            theme_text_color="Custom",
        )
        self.add_widget(self._icon_w)
        self.bind(
            pos=self._redraw,
            size=self._redraw,
            text=self._redraw,
            icon_name=self._on_icon_changed,
            align=self._redraw,
            show_arrow=self._redraw,
            is_pressed=self._redraw,
            accent_color=self._redraw,
        )
        self.update_theme_colors()

    def _on_icon_changed(self, instance, val):
        self._icon_w.icon = val or "circle-small"
        self._icon_w.opacity = 1.0 if val else 0.0
        self._redraw()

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
        self.canvas.before.clear()
        if self.width <= 6 or self.height <= 6:
            return

        is_light = settings_manager.theme == "light"
        c = list(self.accent_color)
        r, g, b = float(c[0]), float(c[1]), float(c[2])
        lit = self.variant in ("accent", "danger")

        kx, ky, kw, kh = _draw_crisp_hardware_key(
            self.canvas.before,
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
            ico_col = txt_col
        elif self.variant == "neutral":
            txt_col = (0.14, 0.20, 0.17, 0.96) if is_light else (0.92, 0.94, 0.96, 0.95)
            pal = get_profile_palette(settings_manager.theme)
            ico_col = pal["accent"]
        else:
            txt_col = (
                (0.06, 0.48, 0.24, 1.0)
                if is_light
                else (min(1.0, r + 0.26), min(1.0, g + 0.26), min(1.0, b + 0.26), 1.0)
            )
            ico_col = txt_col

        self._icon_w.text_color = ico_col
        self._icon_w.icon_color = ico_col

        lbl = CoreLabel(text=self.text, font_size=sp(13.5), bold=True, color=txt_col)
        lbl.refresh()
        tex = lbl.texture
        has_icon = bool(self.icon_name)
        ico_w = dp(20) if has_icon else 0
        gap = dp(8) if has_icon else 0

        if tex:
            if self.align == "left":
                start_x = kx + dp(12)
            else:
                total_w = ico_w + gap + tex.width
                start_x = kx + (kw - total_w) * 0.5

            if has_icon:
                self._icon_w.pos = (round(start_x), round(ky + (kh - self._icon_w.height) * 0.5))

            with self.canvas.before:
                Color(1, 1, 1, 1)
                Rectangle(
                    texture=tex,
                    pos=(round(start_x + ico_w + gap), round(ky + (kh - tex.height) * 0.5)),
                    size=tex.size,
                )

        if self.show_arrow:
            arrow_col = (
                (0.82, 0.16, 0.16, 0.85) if self.variant == "danger"
                else ((0.30, 0.38, 0.34, 0.85) if is_light else (0.72, 0.76, 0.80, 0.85))
            )
            arr_lbl = CoreLabel(text="›", font_size=sp(19), bold=True, color=arrow_col)
            arr_lbl.refresh()
            arr_tex = arr_lbl.texture
            if arr_tex:
                with self.canvas.before:
                    Color(1, 1, 1, 1)
                    Rectangle(
                        texture=arr_tex,
                        pos=(round(kx + kw - dp(18)), round(ky + (kh - arr_tex.height) * 0.5 + dp(1))),
                        size=arr_tex.size,
                    )


class StudioProfileModal(ModalView):
    """Модальное окно профиля в едином стиле тем GuitarFans (green, dark, light)."""

    def __init__(self, title_text, icon_name="cog-outline", body_widgets=None,
                 confirm_text="Сохранить", cancel_text="Отмена",
                 is_danger=False, on_confirm=None, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (0.90, None)
        self.background = ""
        self.background_color = [0, 0, 0, 0]
        self.overlay_color = [0, 0, 0, 0.68]
        self.auto_dismiss = True
        self._on_confirm = on_confirm
        pal = get_profile_palette(settings_manager.theme)
        accent_col = pal["danger"] if is_danger else pal["accent"]

        card = MDBoxLayout(
            orientation="vertical",
            size_hint=(1, None),
            adaptive_height=True,
            padding=[dp(18), dp(18), dp(18), dp(16)],
            spacing=dp(12),
        )
        with card.canvas.before:
            self._bg_col = Color(*pal["modal_bg"])
            self._bg_rect = RoundedRectangle(pos=card.pos, size=card.size, radius=[dp(18)])
        with card.canvas.after:
            r, g, b, _ = accent_col
            self._line_col = Color(r, g, b, 0.65)
            self._line = Line(
                rounded_rectangle=(card.x, card.y, card.width, card.height, dp(18)),
                width=dp(1.3),
            )
        card.bind(
            pos=lambda inst, v: (
                setattr(self._bg_rect, "pos", v),
                setattr(self._line, "rounded_rectangle", (inst.x, inst.y, inst.width, inst.height, dp(18))),
            ),
            size=lambda inst, v: (
                setattr(self._bg_rect, "size", v),
                setattr(self._line, "rounded_rectangle", (inst.x, inst.y, inst.width, inst.height, dp(18))),
            ),
        )

        # Заголовок модалки
        title_row = MDBoxLayout(orientation="horizontal", size_hint=(1, None), height=dp(26), spacing=dp(8))
        ico = MDIcon(
            icon=icon_name,
            font_size=sp(20),
            size_hint=(None, 1),
            width=dp(24),
            valign="middle",
            theme_text_color="Custom",
            text_color=accent_col,
        )
        lbl = MDLabel(
            text=title_text,
            font_size=sp(16),
            bold=True,
            valign="middle",
            size_hint=(1, 1),
            theme_text_color="Custom",
            text_color=pal["text_primary"],
        )
        title_row.add_widget(ico)
        title_row.add_widget(lbl)
        card.add_widget(title_row)

        # Содержимое
        for w in (body_widgets or []):
            card.add_widget(w)

        # Нижние кнопки Отмена / Подтвердить
        btn_row = MDBoxLayout(orientation="horizontal", size_hint=(1, None), height=dp(42), spacing=dp(10))
        cancel_btn = StudioProfileHardwareButton(
            text=cancel_text,
            variant="neutral",
            size_hint=(0.46, None),
            height=dp(42),
            on_release=self.dismiss,
        )
        self.confirm_btn = StudioProfileHardwareButton(
            text=confirm_text,
            variant="danger" if is_danger else "accent",
            size_hint=(0.54, None),
            height=dp(42),
            on_release=self._handle_confirm,
        )
        btn_row.add_widget(cancel_btn)
        btn_row.add_widget(self.confirm_btn)
        card.add_widget(btn_row)

        card.bind(minimum_height=lambda inst, h: setattr(self, "height", h))
        self.add_widget(card)

    def _handle_confirm(self):
        if self._on_confirm:
            self._on_confirm(self)