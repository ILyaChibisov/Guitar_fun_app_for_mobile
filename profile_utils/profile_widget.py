# profile_utils/profile_widget.py
import base64
import io

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.text import Label as CoreLabel
from kivy.graphics import Color, InstructionGroup, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, ListProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.modalview import ModalView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDIcon, MDLabel

from data.profile import profile_assets
from data.promo import promo_assets
from songs_alfa_utils.menu_widget import (
    _draw_crisp_hardware_key,
    draw_songs_bay_rim,
    draw_songs_screws,
)
from state.settings_state import settings_state as settings_manager


def get_profile_palette(theme_id):
    if theme_id == "light":
        return {
            "accent": [0.08, 0.58, 0.30, 1.0],
            "text_primary": [0.10, 0.16, 0.13, 1.0],
            "text_secondary": [0.34, 0.42, 0.38, 0.92],
            "well_outer": [0.72, 0.76, 0.78, 1.0],
            "well_bg": [0.87, 0.90, 0.91, 1.0],
            "well_shadow": [0.0, 0.0, 0.0, 0.12],
            "well_line": [0.08, 0.58, 0.30, 0.45],
            "well_focus": [0.08, 0.58, 0.30, 0.92],
            "modal_bg": [0.93, 0.95, 0.94, 0.99],
            "modal_line": [0.08, 0.58, 0.30, 0.55],
            "divider": [0.10, 0.52, 0.28, 0.32],
            "hint_color": [0.42, 0.48, 0.45, 0.88],
            "danger": [0.85, 0.22, 0.22, 1.0],
            "warning": [0.90, 0.48, 0.08, 1.0],
            "success": [0.08, 0.62, 0.32, 1.0],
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
            "well_focus": [1.0, 0.52, 0.04, 0.90],
            "modal_bg": [0.09, 0.10, 0.13, 0.98],
            "modal_line": [1.0, 0.52, 0.04, 0.55],
            "divider": [1.0, 0.52, 0.04, 0.28],
            "hint_color": [0.54, 0.58, 0.63, 0.85],
            "danger": [0.96, 0.30, 0.30, 1.0],
            "warning": [1.0, 0.62, 0.12, 1.0],
            "success": [0.22, 0.84, 0.42, 1.0],
        }
    return {
        "accent": [0.18, 0.92, 0.40, 1.0],
        "text_primary": [0.94, 0.99, 0.96, 1.0],
        "text_secondary": [0.68, 0.82, 0.74, 0.88],
        "well_outer": [0.16, 0.21, 0.19, 1.0],
        "well_bg": [0.045, 0.070, 0.060, 1.0],
        "well_shadow": [0.0, 0.0, 0.0, 0.55],
        "well_line": [0.18, 0.92, 0.40, 0.42],
        "well_focus": [0.18, 0.92, 0.40, 0.90],
        "modal_bg": [0.07, 0.11, 0.09, 0.98],
        "modal_line": [0.18, 0.92, 0.40, 0.55],
        "divider": [0.18, 0.92, 0.40, 0.28],
        "hint_color": [0.50, 0.66, 0.58, 0.85],
        "danger": [0.96, 0.32, 0.32, 1.0],
        "warning": [1.0, 0.64, 0.14, 1.0],
        "success": [0.18, 0.92, 0.40, 1.0],
    }


class StudioProfileRackBox(MDBoxLayout):
    """Единая студийная рэковая панель профиля с векторными винтами и тонкой рамкой ниши."""

    _tex_cache = {}

    def __init__(self, preset="FULL", **kwargs):
        super().__init__(**kwargs)
        self.preset = preset.upper()
        self.orientation = "vertical"
        self.padding = [dp(26), dp(28), dp(26), dp(24)]
        self.spacing = dp(8)

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)

        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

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
                cls._tex_cache[th.lower()] = CoreImage(
                    io.BytesIO(base64.b64decode(b64_full)), ext="png", mipmap=True
                ).texture

    def update_theme_colors(self):
        self._redraw()

    def _redraw(self, *args):
        self.canvas.before.clear()
        self._rim_group.clear()
        self._screws_group.clear()

        if self.width <= 10 or self.height <= 10:
            return

        theme_id = settings_manager.theme
        if theme_id not in ("light", "green", "dark"):
            theme_id = "dark"
        tex = self._tex_cache.get(theme_id)
        if not tex:
            return

        with self.canvas.before:
            Color(1, 1, 1, 1)
            Rectangle(texture=tex, pos=self.pos, size=self.size)

        # Координаты внутренней ниши (960x1360: стойки по 54px, отступы сверху/снизу 34px)
        bay_x = self.x + self.width * (54.0 / 960.0)
        bay_w = self.width * (852.0 / 960.0)
        bay_y = self.y + self.height * (34.0 / 1360.0)
        bay_h = self.height * (1292.0 / 1360.0)

        draw_songs_bay_rim(self._rim_group, [(bay_x, bay_y, bay_w, bay_h, dp(9))], theme_id)
        draw_songs_screws(self._screws_group, self.x, self.y, self.width, self.height, theme_id)


StudioProfileConsole = StudioProfileRackBox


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
        self.height = kwargs.get("height", dp(28))
        self.padding = [dp(6), 0, dp(6), 0]
        self.spacing = dp(10)
        self._is_accent = is_accent

        self.icon_w = MDIcon(
            icon=icon_name,
            font_size=sp(18),
            size_hint=(None, None),
            size=(dp(22), dp(22)),
            pos_hint={"center_y": 0.5},
            halign="center",
            valign="middle",
            theme_text_color="Custom",
        )
        self.title_lbl = MDLabel(
            text=text,
            font_size=sp(13.5),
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
    """Полностью векторный утопленный рэковый слот ввода без пустых зазоров в углах."""

    def __init__(self, icon_name, hint_text="", password=False, on_validate=None, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "horizontal"
        self.size_hint = (1, None)
        self.height = dp(48)
        self.padding = [dp(14), dp(2), dp(10), dp(2)]
        self.spacing = dp(10)
        self._is_password = password

        with self.canvas.before:
            self._outer_col = Color(0.16, 0.21, 0.19, 1.0)
            self._outer_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(10)], segments=32)

            self._bg_col = Color(0.045, 0.070, 0.060, 1.0)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(8.5)], segments=32)

            self._sh_col = Color(0.0, 0.0, 0.0, 0.55)
            self._sh_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(7)], segments=24)

        with self.canvas.after:
            self._line_col = Color(0.18, 0.92, 0.40, 0.45)
            self._line = Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, dp(9.25), 32),
                width=dp(0.95),
            )
        self.bind(pos=self._sync_bg, size=self._sync_bg)

        self.icon_w = MDIcon(
            icon=icon_name,
            font_size=sp(19),
            halign="center",
            valign="middle",
            size_hint=(None, None),
            size=(dp(24), dp(24)),
            pos_hint={"center_y": 0.5},
            theme_text_color="Custom",
        )

        self.text_input = TextInput(
            hint_text=hint_text,
            password=password,
            multiline=False,
            font_size=sp(14.5),
            background_normal="",
            background_active="",
            background_color=[0, 0, 0, 0],
            padding=[0, dp(10), 0, dp(10)],
            size_hint=(1, 1),
            write_tab=False,
            use_bubble=False,
            use_handles=False,
        )
        if on_validate:
            self.text_input.bind(on_text_validate=on_validate)
        self.text_input.bind(
            focus=self._on_focus,
            height=self._center_input_padding,
            line_height=self._center_input_padding,
        )

        self.add_widget(self.icon_w)
        self.add_widget(self.text_input)
        self.eye_btn = None
        if password:
            self.eye_btn = _EyeToggleButton(on_toggle=self._toggle_password)
            self.add_widget(self.eye_btn)
        self.update_theme_colors()

    def _center_input_padding(self, *args):
        v_pad = max(0.0, (self.text_input.height - self.text_input.line_height) * 0.5)
        self.text_input.padding = [0, v_pad, 0, v_pad]

    def _sync_bg(self, *args):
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

        sh_h = min(dp(4.5), (h - pad * 2) * 0.14)
        self._sh_rect.pos = (x + pad + dp(1), y + h - pad - sh_h)
        self._sh_rect.size = (max(dp(4), w - (pad + dp(1)) * 2), sh_h)
        self._sh_rect.radius = [r_in, r_in, dp(2), dp(2)]

        rim_off = pad * 0.5
        self._line.rounded_rectangle = (
            x + rim_off,
            y + rim_off,
            w - rim_off * 2,
            h - rim_off * 2,
            r_out - rim_off,
            32,
        )
        self._center_input_padding()

    def _on_focus(self, instance, focused):
        pal = get_profile_palette(settings_manager.theme)
        r, g, b, _ = pal["accent"]
        if focused:
            self._line_col.rgba = (r, g, b, 0.92)
            self._line.width = dp(1.2)
            self.icon_w.text_color = pal["accent"]
        else:
            self._line_col.rgba = (r, g, b, 0.45)
            self._line.width = dp(0.9)
            self.icon_w.text_color = pal["text_secondary"]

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
        self._outer_col.rgba = pal["well_outer"]
        self._bg_col.rgba = pal["well_bg"]
        self._sh_col.rgba = pal["well_shadow"]
        self.text_input.foreground_color = pal["text_primary"]
        self.text_input.hint_text_color = pal["hint_color"]
        self.text_input.cursor_color = pal["accent"]
        if self.eye_btn:
            self.eye_btn.icon_w.text_color = pal["text_secondary"]
        self._on_focus(self.text_input, self.text_input.focus)


class _EyeToggleButton(ButtonBehavior, MDBoxLayout):
    """Кнопка переключения видимости пароля с точным центрированием."""

    def __init__(self, on_toggle=None, **kwargs):
        super().__init__(**kwargs)
        self.on_toggle = on_toggle
        self.orientation = "horizontal"
        self.size_hint = (None, None)
        self.size = (dp(32), dp(32))
        self.pos_hint = {"center_y": 0.5}
        self.padding = [dp(4), dp(4), dp(4), dp(4)]

        self.icon_w = MDIcon(
            icon="eye-off-outline",
            font_size=sp(19),
            size_hint=(1, 1),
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
        self.height = kwargs.get("height", dp(44))

        self._icon_w = MDIcon(
            icon=icon_name or "circle-small",
            font_size=sp(19),
            halign="center",
            valign="middle",
            size=(dp(22), dp(22)),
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
            disabled=self._redraw,
        )
        self.update_theme_colors()

    def _on_icon_changed(self, instance, val):
        self._icon_w.icon = val or "circle-small"
        self._icon_w.opacity = 1.0 if val else 0.0
        self._redraw()

    def on_press(self):
        if self.disabled:
            return
        Clock.unschedule(self._reset_press)
        self.is_pressed = True

    def on_release(self):
        if self.disabled:
            return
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
        lit = (self.variant in ("accent", "danger")) and not self.disabled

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

        alpha = 0.48 if self.disabled else 1.0
        if self.variant == "danger":
            txt_col = (0.82, 0.16, 0.16, alpha) if is_light else (1.0, 0.46, 0.46, alpha)
            ico_col = txt_col
        elif self.variant == "neutral":
            txt_col = (0.14, 0.20, 0.17, 0.96 * alpha) if is_light else (0.92, 0.94, 0.96, 0.95 * alpha)
            pal = get_profile_palette(settings_manager.theme)
            ar, ag, ab, _ = pal["accent"]
            ico_col = (ar, ag, ab, alpha)
        else:
            txt_col = (
                (0.06, 0.48, 0.24, alpha)
                if is_light
                else (min(1.0, r + 0.26), min(1.0, g + 0.26), min(1.0, b + 0.26), alpha)
            )
            ico_col = txt_col

        self._icon_w.text_color = ico_col
        self._icon_w.icon_color = ico_col

        lbl = CoreLabel(text=self.text, font_size=sp(14), bold=True, color=txt_col)
        lbl.refresh()
        tex = lbl.texture

        has_icon = bool(self.icon_name)
        ico_w = dp(22) if has_icon else 0
        gap = dp(9) if has_icon else 0

        if tex:
            if self.align == "left":
                start_x = kx + dp(13)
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
            arr_lbl = CoreLabel(text="›", font_size=sp(20), bold=True, color=arrow_col)
            arr_lbl.refresh()
            arr_tex = arr_lbl.texture
            if arr_tex:
                with self.canvas.before:
                    Color(1, 1, 1, 1)
                    Rectangle(
                        texture=arr_tex,
                        pos=(round(kx + kw - dp(19)), round(ky + (kh - arr_tex.height) * 0.5 + dp(1))),
                        size=arr_tex.size,
                    )


class StudioProfileModal(ModalView):
    """Модальное окно профиля в стиле рэковой панели с векторными винтами и тонкой рамкой ниши."""

    _panel_dark_tex = None
    _panel_green_tex = None
    _panel_light_tex = None

    def __init__(self, title_text, icon_name="cog-outline", body_widgets=None,
                 confirm_text="Сохранить", cancel_text="Отмена",
                 is_danger=False, on_confirm=None, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (0.92, None)
        self.background = ""
        self.background_color = [0, 0, 0, 0]
        self.overlay_color = [0, 0, 0, 0.72]
        self.auto_dismiss = True
        self._on_confirm = on_confirm
        self._is_danger = is_danger
        self._status_event = None

        if StudioProfileModal._panel_dark_tex is None:
            StudioProfileModal._panel_dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(promo_assets.PANEL_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioProfileModal._panel_green_tex = CoreImage(
                io.BytesIO(base64.b64decode(promo_assets.PANEL_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioProfileModal._panel_light_tex = CoreImage(
                io.BytesIO(base64.b64decode(promo_assets.PANEL_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        pal = get_profile_palette(settings_manager.theme)
        accent_col = pal["danger"] if is_danger else pal["accent"]

        self.card = MDBoxLayout(
            orientation="vertical",
            size_hint=(1, None),
            adaptive_height=True,
            padding=[dp(26), dp(22), dp(26), dp(22)],
            spacing=dp(11),
        )

        self._rim_group = InstructionGroup()
        self.card.canvas.after.add(self._rim_group)

        self._screws_group = InstructionGroup()
        self.card.canvas.after.add(self._screws_group)

        self.card.bind(pos=self._redraw_card, size=self._redraw_card)

        # Заголовок модалки строго по центру
        title_row = MDBoxLayout(
            orientation="horizontal",
            size_hint=(1, None),
            height=dp(28),
            spacing=dp(8),
        )
        title_row.add_widget(Widget(size_hint_x=1))

        ico = MDIcon(
            icon=icon_name,
            font_size=sp(20),
            size_hint=(None, None),
            size=(dp(22), dp(22)),
            pos_hint={"center_y": 0.5},
            halign="center",
            valign="middle",
            theme_text_color="Custom",
            text_color=accent_col,
        )
        lbl = MDLabel(
            text=title_text,
            font_size=sp(16.5),
            bold=True,
            max_lines=1,
            halign="center",
            valign="middle",
            size_hint=(None, 1),
            adaptive_width=True,
            theme_text_color="Custom",
            text_color=pal["text_primary"],
        )
        title_row.add_widget(ico)
        title_row.add_widget(lbl)
        title_row.add_widget(Widget(size_hint_x=1))
        self.card.add_widget(title_row)

        for w in (body_widgets or []):
            self.card.add_widget(w)

        self.status_lbl = MDLabel(
            text="",
            font_size=sp(12.5),
            bold=True,
            halign="center",
            valign="middle",
            max_lines=2,
            size_hint=(1, None),
            height=dp(22),
            theme_text_color="Custom",
            text_color=pal["success"],
        )

        self.btn_row = MDBoxLayout(
            orientation="horizontal",
            size_hint=(1, None),
            height=dp(44),
            spacing=dp(10),
        )
        self.cancel_btn = StudioProfileHardwareButton(
            text=cancel_text,
            variant="neutral",
            align="center",
            size_hint=(0.45, None),
            height=dp(44),
            on_release=self.dismiss,
        )
        self.confirm_btn = StudioProfileHardwareButton(
            text=confirm_text,
            variant="danger" if is_danger else "accent",
            align="center",
            size_hint=(0.55, None),
            height=dp(44),
            on_release=self._handle_confirm,
        )
        self.btn_row.add_widget(self.cancel_btn)
        self.btn_row.add_widget(self.confirm_btn)
        self.card.add_widget(self.btn_row)

        self.card.bind(minimum_height=self._sync_modal_height)
        self.add_widget(self.card)

    def show_status(self, text: str, is_error: bool = False, auto_close_after: float = 0.0):
        if self._status_event:
            self._status_event.cancel()
            self._status_event = None
        pal = get_profile_palette(settings_manager.theme)
        self.status_lbl.text = text
        self.status_lbl.text_color = pal["danger"] if is_error else pal["success"]
        if self.status_lbl.parent is None:
            btn_idx = self.card.children.index(self.btn_row)
            self.card.add_widget(self.status_lbl, index=btn_idx + 1)
        if auto_close_after > 0:
            self._status_event = Clock.schedule_once(lambda dt: self.dismiss(), auto_close_after)

    def clear_status(self):
        if self._status_event:
            self._status_event.cancel()
            self._status_event = None
        self.status_lbl.text = ""
        if self.status_lbl.parent is not None:
            self.card.remove_widget(self.status_lbl)

    def dismiss(self, *args, **kwargs):
        if self._status_event:
            self._status_event.cancel()
            self._status_event = None
        return super().dismiss(*args, **kwargs)

    def _sync_modal_height(self, inst, h):
        extra_v = max(0.0, (h - dp(210)) * 0.06)
        v_pad = round(dp(22) + extra_v, 1)
        new_pad = [dp(26), v_pad, dp(26), v_pad]
        if [round(v, 1) for v in self.card.padding] != new_pad:
            self.card.padding = new_pad
            return
        self.height = h
        self._redraw_card()

    def _redraw_card(self, *args):
        self.card.canvas.before.clear()
        self._rim_group.clear()
        self._screws_group.clear()
        if self.card.width <= 10 or self.card.height <= 10:
            return

        theme_id = settings_manager.theme
        if theme_id == "light":
            tex = self._panel_light_tex
        elif theme_id == "green":
            tex = self._panel_green_tex
        else:
            tex = self._panel_dark_tex

        with self.card.canvas.before:
            Color(1, 1, 1, 1)
            Rectangle(texture=tex, pos=self.card.pos, size=self.card.size)

        bay_x = self.card.x + self.card.width * (54.0 / 960.0)
        bay_w = self.card.width * (852.0 / 960.0)
        bay_y = self.card.y + self.card.height * (26.0 / 520.0)
        bay_h = self.card.height * (468.0 / 520.0)

        draw_songs_bay_rim(self._rim_group, [(bay_x, bay_y, bay_w, bay_h, dp(9))], theme_id)
        draw_songs_screws(self._screws_group, self.card.x, self.card.y, self.card.width, self.card.height, theme_id)

    def _handle_confirm(self):
        if self._on_confirm:
            self._on_confirm(self)