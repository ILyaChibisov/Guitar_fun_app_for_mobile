# admin_promo_utils/admin_promo_widget.py
import base64
import io
import re
from datetime import datetime

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.text import Label as CoreLabel
from kivy.graphics import Color, InstructionGroup, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, ListProperty, NumericProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.carousel import Carousel
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDIcon, MDLabel

from chord_utils.menu_widget import draw_chords_bay_rim, draw_chords_screws
from profile_utils.profile_widget import StudioProfileModal
from songs_alfa_utils.menu_widget import AlfaArrowPad, _draw_crisp_hardware_key
from state.settings_state import settings_state as settings_manager

try:
    from data.admin_promo import admin_promo_assets
    if getattr(admin_promo_assets, "ASSETS_VERSION", "") != "v3_rack":
        raise ImportError("Outdated admin_promo_assets")
except ImportError:
    from admin_promo_utils.admin_promo_generator import save_admin_promo_assets
    save_admin_promo_assets()
    from data.admin_promo import admin_promo_assets


def get_admin_promo_palette(theme_id):
    if theme_id == "light":
        return {
            "accent": [0.08, 0.58, 0.30, 1.0],
            "text_primary": [0.10, 0.16, 0.13, 1.0],
            "text_secondary": [0.34, 0.42, 0.38, 0.92],
            "hint": [0.42, 0.48, 0.45, 0.90],
            "well_outer": [0.72, 0.76, 0.78, 1.0],
            "well_bg": [0.87, 0.90, 0.91, 1.0],
            "well_shadow": [0.0, 0.0, 0.0, 0.12],
            "status_active": [0.08, 0.62, 0.32, 1.0],
            "status_blocked": [0.85, 0.22, 0.22, 1.0],
            "status_expired": [0.46, 0.50, 0.48, 1.0],
            "status_exhausted": [0.86, 0.46, 0.08, 1.0],
            "extend_accent": [0.10, 0.50, 0.85, 1.0],
            "danger": [0.85, 0.22, 0.22, 1.0],
            "success": [0.08, 0.62, 0.32, 1.0],
        }
    elif theme_id == "dark":
        return {
            "accent": [1.0, 0.52, 0.04, 1.0],
            "text_primary": [0.96, 0.97, 0.98, 1.0],
            "text_secondary": [0.70, 0.74, 0.78, 0.88],
            "hint": [0.54, 0.58, 0.63, 0.85],
            "well_outer": [0.18, 0.20, 0.23, 1.0],
            "well_bg": [0.045, 0.055, 0.07, 1.0],
            "well_shadow": [0.0, 0.0, 0.0, 0.55],
            "status_active": [0.22, 0.86, 0.44, 1.0],
            "status_blocked": [0.96, 0.30, 0.30, 1.0],
            "status_expired": [0.56, 0.60, 0.64, 1.0],
            "status_exhausted": [1.0, 0.56, 0.12, 1.0],
            "extend_accent": [0.24, 0.68, 1.0, 1.0],
            "danger": [0.96, 0.30, 0.30, 1.0],
            "success": [0.22, 0.84, 0.42, 1.0],
        }
    return {
        "accent": [0.18, 0.95, 0.38, 1.0],
        "text_primary": [0.94, 0.99, 0.96, 1.0],
        "text_secondary": [0.68, 0.82, 0.74, 0.88],
        "hint": [0.50, 0.66, 0.58, 0.85],
        "well_outer": [0.16, 0.21, 0.19, 1.0],
        "well_bg": [0.045, 0.070, 0.060, 1.0],
        "well_shadow": [0.0, 0.0, 0.0, 0.55],
        "status_active": [0.18, 0.95, 0.38, 1.0],
        "status_blocked": [0.96, 0.32, 0.32, 1.0],
        "status_expired": [0.54, 0.62, 0.58, 1.0],
        "status_exhausted": [1.0, 0.60, 0.14, 1.0],
        "extend_accent": [0.24, 0.76, 1.0, 1.0],
        "danger": [0.96, 0.32, 0.32, 1.0],
        "success": [0.18, 0.92, 0.40, 1.0],
    }


def _make_single_line_label(**kwargs) -> MDLabel:
    lbl = MDLabel(shorten=True, shorten_from="right", max_lines=1, **kwargs)
    lbl.bind(size=lambda inst, sz: setattr(inst, "text_size", (sz[0], sz[1])))
    return lbl


class _PromoInputWell(MDBoxLayout):
    """Полностью векторный утопленный рэковый слот ввода без пустых зазоров в углах."""

    def __init__(self, icon_name, hint_text="", input_filter=None, on_validate=None, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "horizontal"
        self.size_hint = (1, None)
        self.height = dp(38)
        self.padding = [dp(12), dp(2), dp(10), dp(2)]
        self.spacing = dp(8)

        with self.canvas.before:
            self._outer_col = Color(0.16, 0.21, 0.19, 1.0)
            self._outer_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(9.5)], segments=32)

            self._bg_col = Color(0.045, 0.070, 0.060, 1.0)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(8)], segments=32)

            self._sh_col = Color(0.0, 0.0, 0.0, 0.55)
            self._sh_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(7)], segments=24)

        with self.canvas.after:
            self._line_col = Color(0.18, 0.95, 0.38, 0.45)
            self._line = Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, dp(8.75), 32),
                width=dp(0.9),
            )
        self.bind(pos=self._sync_bg, size=self._sync_bg)

        self.icon_w = MDIcon(
            icon=icon_name,
            font_size=sp(18),
            halign="center",
            valign="middle",
            size_hint=(None, None),
            size=(dp(20), dp(20)),
            pos_hint={"center_y": 0.5},
            theme_text_color="Custom",
        )

        self.text_input = TextInput(
            hint_text=hint_text,
            multiline=False,
            font_size=sp(13.5),
            background_normal="",
            background_active="",
            background_color=[0, 0, 0, 0],
            padding=[0, dp(7), 0, dp(7)],
            size_hint=(1, 1),
            write_tab=False,
            use_bubble=False,
            use_handles=False,
        )
        if input_filter:
            self.text_input.input_filter = input_filter
        if on_validate:
            self.text_input.bind(on_text_validate=on_validate)

        self.text_input.bind(
            focus=self._on_focus,
            height=self._center_input_padding,
            line_height=self._center_input_padding,
        )

        self.add_widget(self.icon_w)
        self.add_widget(self.text_input)
        self.update_theme_colors()

    def _center_input_padding(self, *args):
        v_pad = max(0.0, (self.text_input.height - self.text_input.line_height) * 0.5)
        self.text_input.padding = [0, v_pad, 0, v_pad]

    def _sync_bg(self, *args):
        x, y, w, h = self.x, self.y, self.width, self.height
        if w <= dp(6) or h <= dp(6):
            return

        r_out = dp(9.5)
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
        pal = get_admin_promo_palette(settings_manager.theme)
        r, g, b, _ = pal["accent"]
        if focused:
            self._line_col.rgba = (r, g, b, 0.92)
            self._line.width = dp(1.15)
            self.icon_w.text_color = pal["accent"]
        else:
            self._line_col.rgba = (r, g, b, 0.45)
            self._line.width = dp(0.9)
            self.icon_w.text_color = pal["text_secondary"]

    @property
    def text(self):
        return self.text_input.text

    @text.setter
    def text(self, val):
        self.text_input.text = val

    def update_theme_colors(self):
        pal = get_admin_promo_palette(settings_manager.theme)
        self._outer_col.rgba = pal["well_outer"]
        self._bg_col.rgba = pal["well_bg"]
        self._sh_col.rgba = pal["well_shadow"]
        self.text_input.foreground_color = pal["text_primary"]
        self.text_input.hint_text_color = pal["hint"]
        self.text_input.cursor_color = pal["accent"]
        self._on_focus(self.text_input, self.text_input.focus)


class _PromoHardwareButton(ButtonBehavior, Widget):
    """Аппаратная металлическая клавиша для создания промокода."""

    text = StringProperty("Создать")
    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.95, 0.38, 1.0])

    def __init__(self, text="Создать", on_release=None, **kwargs):
        super().__init__(**kwargs)
        self.text = text
        self._on_release_cb = on_release
        self.size_hint = (1, None)
        self.height = dp(40)

        self.bind(
            pos=self._redraw,
            size=self._redraw,
            text=self._redraw,
            is_pressed=self._redraw,
            accent_color=self._redraw,
            disabled=self._redraw,
        )
        self.update_theme_colors()

    def on_press(self):
        if self.disabled:
            return
        Clock.unschedule(self._reset)
        self.is_pressed = True

    def on_release(self):
        if self.disabled:
            return
        Clock.schedule_once(self._reset, 0.14)
        if self._on_release_cb:
            self._on_release_cb()

    def _reset(self, dt):
        self.is_pressed = False

    def update_theme_colors(self):
        pal = get_admin_promo_palette(settings_manager.theme)
        self.accent_color = pal["accent"]
        self._redraw()

    def _redraw(self, *args):
        self.canvas.clear()
        if self.width <= 6 or self.height <= 6:
            return
        is_light = settings_manager.theme == "light"
        r, g, b, _ = self.accent_color

        kx, ky, kw, kh = _draw_crisp_hardware_key(
            self.canvas,
            self.x,
            self.y,
            self.width,
            self.height,
            radius=dp(9),
            is_light=is_light,
            pressed=self.is_pressed,
            r=r,
            g=g,
            b=b,
            lit_rim=not self.disabled,
        )
        alpha = 0.45 if self.disabled else 1.0
        txt_col = (
            (0.06, 0.48, 0.24, alpha)
            if is_light
            else (min(1.0, r + 0.28), min(1.0, g + 0.28), min(1.0, b + 0.28), alpha)
        )
        lbl = CoreLabel(text=self.text, font_size=sp(14), bold=True, color=txt_col)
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


class StudioAdminPromoRefreshKey(ButtonBehavior, Widget):
    """Компактная металлическая кнопка обновления списка."""

    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.95, 0.38, 1.0])

    def __init__(self, on_release=None, **kwargs):
        super().__init__(**kwargs)
        self._on_release_cb = on_release
        self.size_hint = (None, None)
        self.size = (dp(32), dp(32))
        self.pos_hint = {"center_y": 0.5}
        self._icon = MDIcon(
            icon="refresh",
            font_size=sp(18),
            halign="center",
            valign="middle",
            size=(dp(20), dp(20)),
            theme_text_color="Custom",
        )
        self.add_widget(self._icon)
        self.bind(
            pos=self._redraw,
            size=self._redraw,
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
        pal = get_admin_promo_palette(settings_manager.theme)
        self.accent_color = pal["accent"]
        self._redraw()

    def _redraw(self, *args):
        self.canvas.before.clear()
        if self.width <= 4 or self.height <= 4:
            return
        is_light = settings_manager.theme == "light"
        r, g, b, _ = self.accent_color
        kx, ky, kw, kh = _draw_crisp_hardware_key(
            self.canvas.before,
            self.x,
            self.y,
            self.width,
            self.height,
            radius=dp(8),
            is_light=is_light,
            pressed=self.is_pressed,
            r=r,
            g=g,
            b=b,
            lit_rim=True,
        )
        col = (
            (0.06, 0.48, 0.24, 1.0)
            if is_light
            else (min(1.0, r + 0.25), min(1.0, g + 0.25), min(1.0, b + 0.25), 1.0)
        )
        self._icon.text_color = col
        self._icon.icon_color = col
        self._icon.pos = (round(kx + (kw - self._icon.width) * 0.5), round(ky + (kh - self._icon.height) * 0.5))


class StudioAdminPromoHeaderRack(FloatLayout):
    """Верхняя рэковая панель со сводной статистикой промокодов, 4 винтами и тонкой рамкой ниши."""

    _dark_tex = None
    _green_tex = None
    _light_tex = None

    def __init__(self, on_refresh=None, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (1, None)
        self.height = dp(50)

        if StudioAdminPromoHeaderRack._dark_tex is None:
            StudioAdminPromoHeaderRack._dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_promo_assets.HEADER_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioAdminPromoHeaderRack._green_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_promo_assets.HEADER_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioAdminPromoHeaderRack._light_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_promo_assets.HEADER_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        with self.canvas.before:
            Color(1, 1, 1, 1)
            self._bg_rect = Rectangle(texture=self._dark_tex, pos=self.pos, size=self.size)

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)
        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

        self.inner_box = MDBoxLayout(
            orientation="horizontal",
            size_hint=(None, None),
            padding=[dp(10), dp(2), dp(6), dp(2)],
            spacing=dp(8),
        )
        self.icon_w = MDIcon(
            icon="ticket-percent-outline",
            font_size=sp(18),
            size_hint=(None, None),
            size=(dp(20), dp(20)),
            pos_hint={"center_y": 0.5},
            halign="center",
            valign="middle",
            theme_text_color="Custom",
        )
        self.count_label = _make_single_line_label(
            text="Загрузка…",
            font_size=sp(11.5),
            bold=True,
            valign="middle",
            size_hint=(1, 1),
            theme_text_color="Custom",
        )
        self.refresh_btn = StudioAdminPromoRefreshKey(on_release=on_refresh)

        self.inner_box.add_widget(self.icon_w)
        self.inner_box.add_widget(self.count_label)
        self.inner_box.add_widget(self.refresh_btn)
        self.add_widget(self.inner_box)

        self.bind(pos=self._sync_layout, size=self._sync_layout)
        self.update_theme_colors()

    def _fit_text(self):
        avail = max(dp(60), self.inner_box.width - dp(72))
        txt = self.count_label.text or ""
        fs = sp(11.5)
        cl = CoreLabel(text=txt, font_size=fs, bold=True)
        cl.refresh()
        while cl.texture and cl.texture.width > avail and fs > sp(8.5):
            fs -= sp(0.5)
            cl = CoreLabel(text=txt, font_size=fs, bold=True)
            cl.refresh()
        self.count_label.font_size = fs

    def _sync_layout(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        if self.width <= 10 or self.height <= 10:
            return

        bx_n, by_n, bw_n, bh_n = admin_promo_assets.HEADER_META["bay_box_norm"]
        bay_x = self.x + bx_n * self.width
        bay_y = self.y + by_n * self.height
        bay_w = bw_n * self.width
        bay_h = bh_n * self.height

        self.inner_box.pos = (bay_x, bay_y)
        self.inner_box.size = (max(dp(20), bay_w), max(dp(16), bay_h))
        self._fit_text()

        theme_id = settings_manager.theme
        draw_chords_bay_rim(self._rim_group, bay_x, bay_y, bay_w, bay_h, theme_id, radius_dp=8)
        draw_chords_screws(self._screws_group, self.x, self.y, self.width, self.height, theme_id)

    def set_text(self, text):
        self.count_label.text = text
        self._fit_text()

    def update_theme_colors(self):
        theme_id = settings_manager.theme
        if theme_id == "light":
            self._bg_rect.texture = self._light_tex
        elif theme_id == "green":
            self._bg_rect.texture = self._green_tex
        else:
            self._bg_rect.texture = self._dark_tex

        pal = get_admin_promo_palette(theme_id)
        self.icon_w.text_color = pal["accent"]
        self.count_label.text_color = pal["text_primary"]
        self.refresh_btn.update_theme_colors()
        self._sync_layout()


class StudioAdminPromoCreateRack(MDBoxLayout):
    """Рэковая консоль создания нового промокода прямо на экране (4 винта + тонкая рамка)."""

    _dark_tex = None
    _green_tex = None
    _light_tex = None

    def __init__(self, on_create=None, **kwargs):
        super().__init__(**kwargs)
        self._on_create_cb = on_create
        self._status_event = None
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.adaptive_height = True
        self.padding = [dp(28), dp(14), dp(28), dp(14)]
        self.spacing = dp(7)

        if StudioAdminPromoCreateRack._dark_tex is None:
            StudioAdminPromoCreateRack._dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_promo_assets.CREATE_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioAdminPromoCreateRack._green_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_promo_assets.CREATE_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioAdminPromoCreateRack._light_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_promo_assets.CREATE_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        with self.canvas.before:
            Color(1, 1, 1, 1)
            self._bg_rect = Rectangle(texture=self._dark_tex, pos=self.pos, size=self.size)

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)
        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

        title_row = MDBoxLayout(
            orientation="horizontal",
            size_hint=(1, None),
            height=dp(24),
            spacing=dp(6),
        )
        title_row.add_widget(Widget(size_hint_x=1))
        self.title_icon = MDIcon(
            icon="plus-circle-outline",
            font_size=sp(18),
            size_hint=(None, None),
            size=(dp(20), dp(20)),
            pos_hint={"center_y": 0.5},
            halign="center",
            valign="middle",
            theme_text_color="Custom",
        )
        self.title_lbl = MDLabel(
            text="Новый промокод",
            font_size=sp(14.5),
            bold=True,
            max_lines=1,
            halign="center",
            valign="middle",
            size_hint=(None, 1),
            adaptive_width=True,
            theme_text_color="Custom",
        )
        title_row.add_widget(self.title_icon)
        title_row.add_widget(self.title_lbl)
        title_row.add_widget(Widget(size_hint_x=1))
        self.add_widget(title_row)

        self.code_well = _PromoInputWell(
            icon_name="tag-outline",
            hint_text="Код (A-Z, 0-9, _, -)",
        )
        self.days_well = _PromoInputWell(
            icon_name="calendar-plus",
            hint_text="Дней подписки (1–3650)",
            input_filter="int",
        )
        self.max_uses_well = _PromoInputWell(
            icon_name="account-multiple-check-outline",
            hint_text="Лимит активаций (1–100000)",
            input_filter="int",
        )
        self.valid_days_well = _PromoInputWell(
            icon_name="timer-outline",
            hint_text="Срок действия кода, дн. (1–3650)",
            input_filter="int",
            on_validate=lambda inst: self._handle_submit(),
        )
        self.add_widget(self.code_well)
        self.add_widget(self.days_well)
        self.add_widget(self.max_uses_well)
        self.add_widget(self.valid_days_well)

        self.status_lbl = MDLabel(
            text="",
            font_size=sp(11.5),
            bold=True,
            halign="center",
            valign="middle",
            max_lines=1,
            size_hint=(1, None),
            height=dp(18),
            theme_text_color="Custom",
        )
        self.create_btn = _PromoHardwareButton(
            text="Создать промокод",
            on_release=self._handle_submit,
        )
        self.add_widget(self.create_btn)

        self.bind(pos=self._sync_layout, size=self._sync_layout)
        self.update_theme_colors()

    def _sync_layout(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        if self.width <= 10 or self.height <= 10:
            return

        bx_n, by_n, bw_n, bh_n = admin_promo_assets.CREATE_META["bay_box_norm"]
        bay_x = self.x + bx_n * self.width
        bay_y = self.y + by_n * self.height
        bay_w = bw_n * self.width
        bay_h = bh_n * self.height

        pad_x = round(self.width * bx_n + dp(10), 1)
        pad_y = round(self.height * by_n + dp(8), 1)
        new_pad = [pad_x, pad_y, pad_x, pad_y]
        if [round(v, 1) for v in self.padding] != new_pad:
            self.padding = new_pad

        theme_id = settings_manager.theme
        draw_chords_bay_rim(self._rim_group, bay_x, bay_y, bay_w, bay_h, theme_id, radius_dp=9)
        draw_chords_screws(self._screws_group, self.x, self.y, self.width, self.height, theme_id)

    def show_status(self, text, is_error=False, auto_clear_after=2.5):
        if self._status_event:
            self._status_event.cancel()
            self._status_event = None
        pal = get_admin_promo_palette(settings_manager.theme)
        self.status_lbl.text = text
        self.status_lbl.text_color = pal["danger"] if is_error else pal["success"]
        if self.status_lbl.parent is None:
            btn_idx = self.children.index(self.create_btn)
            self.add_widget(self.status_lbl, index=btn_idx + 1)
        if auto_clear_after > 0:
            self._status_event = Clock.schedule_once(lambda dt: self.clear_status(), auto_clear_after)

    def clear_status(self):
        if self._status_event:
            self._status_event.cancel()
            self._status_event = None
        self.status_lbl.text = ""
        if self.status_lbl.parent is not None:
            self.remove_widget(self.status_lbl)

    def clear_fields(self):
        self.code_well.text = ""
        self.days_well.text = ""
        self.max_uses_well.text = ""
        self.valid_days_well.text = ""

    def _handle_submit(self):
        self.clear_status()
        code = (self.code_well.text or "").strip().upper()
        try:
            days = int(self.days_well.text or 0)
            maxu = int(self.max_uses_well.text or 0)
            vdays = int(self.valid_days_well.text or 0)
        except ValueError:
            self.show_status("Введите числа во все поля", is_error=True)
            return
        if not re.fullmatch(r"[A-Z0-9_-]{3,50}", code):
            self.show_status("Код: 3–50 символов (A-Z, 0-9, _, -)", is_error=True)
            return
        if not (1 <= days <= 3650):
            self.show_status("Дни подписки: от 1 до 3650", is_error=True)
            return
        if not (1 <= maxu <= 100000):
            self.show_status("Лимит активаций: от 1 до 100000", is_error=True)
            return
        if not (1 <= vdays <= 3650):
            self.show_status("Срок действия: от 1 до 3650 дней", is_error=True)
            return
        if self._on_create_cb:
            self._on_create_cb(self, code, days, maxu, vdays)

    def update_theme_colors(self):
        theme_id = settings_manager.theme
        if theme_id == "light":
            self._bg_rect.texture = self._light_tex
        elif theme_id == "green":
            self._bg_rect.texture = self._green_tex
        else:
            self._bg_rect.texture = self._dark_tex

        pal = get_admin_promo_palette(theme_id)
        self.title_icon.text_color = pal["accent"]
        self.title_lbl.text_color = pal["text_primary"]
        for well in (self.code_well, self.days_well, self.max_uses_well, self.valid_days_well):
            well.update_theme_colors()
        self.create_btn.update_theme_colors()
        self._sync_layout()


class _PromoActionIconBtn(ButtonBehavior, Widget):
    """Компактная аппаратная кнопка действия в карточке промокода (продлить / блокировать / удалить)."""

    is_pressed = BooleanProperty(False)
    icon_name = StringProperty("trash-can-outline")
    btn_kind = StringProperty("danger")  # 'danger' | 'extend' | 'block' | 'unblock'

    def __init__(self, icon_name="trash-can-outline", btn_kind="danger", on_release=None, **kwargs):
        super().__init__(**kwargs)
        self._cb = on_release
        self.icon_name = icon_name
        self.btn_kind = btn_kind
        self.size_hint = (None, None)
        self.size = (dp(28), dp(24))
        self.pos_hint = {"center_y": 0.5}
        self._icon = MDIcon(
            icon=icon_name,
            font_size=sp(15.5),
            halign="center",
            valign="middle",
            size=(dp(18), dp(18)),
            theme_text_color="Custom",
        )
        self.add_widget(self._icon)
        self.bind(
            pos=self._redraw,
            size=self._redraw,
            is_pressed=self._redraw,
            icon_name=self._sync_icon,
            btn_kind=self._redraw,
        )
        self.update_theme_colors()

    def _sync_icon(self, *args):
        self._icon.icon = self.icon_name

    def on_press(self):
        Clock.unschedule(self._reset)
        self.is_pressed = True

    def on_release(self):
        Clock.schedule_once(self._reset, 0.14)
        if self._cb:
            self._cb()

    def _reset(self, dt):
        self.is_pressed = False

    def update_theme_colors(self):
        self._redraw()

    def _get_colors(self):
        is_light = settings_manager.theme == "light"
        pal = get_admin_promo_palette(settings_manager.theme)
        kind = self.btn_kind
        if kind == "extend":
            rim = pal["extend_accent"]
            ico = (0.08, 0.44, 0.80, 1.0) if is_light else (0.45, 0.84, 1.0, 1.0)
        elif kind == "unblock":
            rim = pal["status_active"]
            ico = (0.06, 0.52, 0.26, 1.0) if is_light else (0.35, 0.96, 0.55, 1.0)
        elif kind == "block":
            rim = pal["status_exhausted"]
            ico = (0.80, 0.42, 0.06, 1.0) if is_light else (1.0, 0.68, 0.25, 1.0)
        else:
            rim = pal["danger"]
            ico = (0.82, 0.16, 0.16, 1.0) if is_light else (1.0, 0.46, 0.46, 1.0)
        return is_light, rim, ico

    def _redraw(self, *args):
        self.canvas.before.clear()
        if self.width <= 4 or self.height <= 4:
            return
        is_light, rim, ico = self._get_colors()
        r, g, b, _ = rim
        kx, ky, kw, kh = _draw_crisp_hardware_key(
            self.canvas.before,
            self.x,
            self.y,
            self.width,
            self.height,
            radius=dp(7),
            is_light=is_light,
            pressed=self.is_pressed,
            r=r,
            g=g,
            b=b,
            lit_rim=True,
        )
        self._icon.text_color = ico
        self._icon.icon_color = ico
        self._icon.pos = (round(kx + (kw - self._icon.width) * 0.5), round(ky + (kh - self._icon.height) * 0.5))


class StudioAdminPromoCard(FloatLayout):
    """
    Студийная рэковая карточка промокода:
    - верхняя строка: мини-статистика по промокоду (активации, % расхода, бонусные дни)
    - средняя строка: код промокода + бейдж статуса (Активен / Заблокирован / Истёк / Исчерпан)
    - нижняя строка: срок действия + кнопки продления, блокировки/разблокировки и удаления
    """

    CARD_HEIGHT = dp(96)
    LONG_PRESS_TIME = 0.55
    press_glow = NumericProperty(0.0)
    card_scale = NumericProperty(1.0)
    accent_color = ListProperty([0.18, 0.95, 0.38, 1.0])

    _panel_dark_tex = None
    _panel_green_tex = None
    _panel_light_tex = None

    def __init__(self, promo: dict, on_delete=None, on_toggle_block=None, on_extend=None, **kwargs):
        super().__init__(**kwargs)
        self.promo = promo
        self.on_delete_callback = on_delete
        self.on_toggle_block_callback = on_toggle_block
        self.on_extend_callback = on_extend
        self._long_press_event = None
        self._touch_down_pos = None
        self.size_hint = (1, None)
        self.height = self.CARD_HEIGHT

        if StudioAdminPromoCard._panel_dark_tex is None:
            StudioAdminPromoCard._panel_dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_promo_assets.CARD_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioAdminPromoCard._panel_green_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_promo_assets.CARD_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioAdminPromoCard._panel_light_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_promo_assets.CARD_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)
        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

        self.content = MDBoxLayout(
            orientation="vertical",
            size_hint=(1, 1),
            pos_hint={"x": 0, "y": 0},
            padding=[dp(26), dp(8), dp(26), dp(8)],
            spacing=dp(2),
        )

        # 1. Верхняя строка: компактная мини-статистика над промокодом (без обрезания)
        used = int(promo.get("used_count", 0) or 0)
        maxu = max(1, int(promo.get("max_uses", 1) or 1))
        pct = min(100, int(round((used / maxu) * 100)))
        days_add = int(promo.get("days_to_add", 0) or 0)
        rem = max(0, maxu - used)
        stats_row = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(17),
            spacing=dp(4),
        )
        self.stats_label = _make_single_line_label(
            text=f"Исп: {used}/{maxu} ({pct}%) • Ост: {rem} • +{days_add} дн.",
            font_size=sp(10.0),
            bold=True,
            valign="middle",
            theme_text_color="Custom",
            size_hint_x=1,
        )
        stats_row.add_widget(self.stats_label)

        # 2. Средняя строка: Код промокода + Статус
        mid_row = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(25),
            spacing=dp(8),
        )
        self.code_label = _make_single_line_label(
            text=promo.get("code", "—"),
            font_size=sp(15.0),
            bold=True,
            theme_text_color="Custom",
            valign="middle",
            size_hint_x=1,
        )
        self.badge_box = MDBoxLayout(
            size_hint=(None, None),
            size=(dp(92), dp(20)),
            pos_hint={"center_y": 0.5},
            padding=[dp(4), 0, dp(4), 0],
        )
        with self.badge_box.canvas.before:
            self._badge_bg = Color(0.18, 0.95, 0.38, 0.18)
            self._badge_rect = RoundedRectangle(
                pos=self.badge_box.pos, size=self.badge_box.size, radius=[dp(7)], segments=16
            )
        with self.badge_box.canvas.after:
            self._badge_line_col = Color(0.18, 0.95, 0.38, 0.65)
            self._badge_line = Line(
                rounded_rectangle=(
                    self.badge_box.x,
                    self.badge_box.y,
                    self.badge_box.width,
                    self.badge_box.height,
                    dp(7),
                    16,
                ),
                width=dp(0.95),
            )
        self.badge_box.bind(pos=self._sync_badge, size=self._sync_badge)
        self.badge_label = _make_single_line_label(
            text="",
            font_size=sp(10.0),
            bold=True,
            halign="center",
            valign="middle",
            theme_text_color="Custom",
        )

        self.badge_box.add_widget(self.badge_label)
        mid_row.add_widget(self.code_label)
        mid_row.add_widget(self.badge_box)

        # 3. Нижняя строка: Срок действия + кнопки (Продлить / Блокировать / Удалить)
        bot_row = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(25),
            spacing=dp(5),
        )
        valid_until = promo.get("valid_until")
        until_text = "—"
        if valid_until:
            try:
                dt = datetime.fromisoformat(str(valid_until).replace("Z", "+00:00"))
                until_text = dt.strftime("До %d.%m.%Y %H:%M")
            except Exception:
                until_text = f"До {valid_until}"
        self.date_label = _make_single_line_label(
            text=until_text,
            font_size=sp(10.5),
            valign="middle",
            theme_text_color="Custom",
            size_hint_x=1,
        )
        is_active = bool(promo.get("is_active", True))
        self.extend_btn = _PromoActionIconBtn(
            icon_name="clock-plus-outline",
            btn_kind="extend",
            on_release=self._trigger_extend,
        )
        self.block_btn = _PromoActionIconBtn(
            icon_name="lock-outline" if is_active else "lock-open-variant-outline",
            btn_kind="block" if is_active else "unblock",
            on_release=self._trigger_toggle_block,
        )
        self.del_btn = _PromoActionIconBtn(
            icon_name="trash-can-outline",
            btn_kind="danger",
            on_release=self._trigger_delete,
        )
        bot_row.add_widget(self.date_label)
        bot_row.add_widget(self.extend_btn)
        bot_row.add_widget(self.block_btn)
        bot_row.add_widget(self.del_btn)

        self.content.add_widget(stats_row)
        self.content.add_widget(mid_row)
        self.content.add_widget(bot_row)
        self.add_widget(self.content)

        self._redraw_trigger = Clock.create_trigger(self._redraw_frame, 0)
        self.bind(
            pos=self._redraw_trigger,
            size=self._redraw_trigger,
            press_glow=self._redraw_trigger,
            card_scale=self._redraw_trigger,
            accent_color=self._redraw_trigger,
        )
        self.update_theme_colors()

    def _sync_badge(self, *args):
        self._badge_rect.pos = self.badge_box.pos
        self._badge_rect.size = self.badge_box.size
        self._badge_line.rounded_rectangle = (
            self.badge_box.x,
            self.badge_box.y,
            self.badge_box.width,
            self.badge_box.height,
            dp(7),
            16,
        )

    def _compute_status(self):
        pal = get_admin_promo_palette(settings_manager.theme)
        promo = self.promo
        if not bool(promo.get("is_active", True)):
            return "Заблок.", pal["status_blocked"]

        expired = promo.get("expired", False)
        exhausted = promo.get("exhausted", False)
        if "expired" not in promo:
            vu = promo.get("valid_until")
            if vu:
                try:
                    dt = datetime.fromisoformat(str(vu).replace("Z", "+00:00"))
                    expired = dt.replace(tzinfo=None) < datetime.utcnow()
                except Exception:
                    pass
        if "exhausted" not in promo:
            exhausted = int(promo.get("used_count", 0) or 0) >= int(promo.get("max_uses", 0) or 0)
        if exhausted:
            return "Исчерпан", pal["status_exhausted"]
        if expired:
            return "Истёк", pal["status_expired"]
        return "Активен", pal["status_active"]

    def update_theme_colors(self):
        pal = get_admin_promo_palette(settings_manager.theme)
        self.accent_color = pal["accent"]
        self.stats_label.text_color = pal["accent"]
        self.code_label.text_color = pal["text_primary"]
        self.date_label.text_color = pal["text_secondary"]
        status_text, status_col = self._compute_status()
        self.badge_label.text = status_text
        self.badge_label.text_color = status_col
        self._badge_bg.rgba = status_col[:3] + [0.16]
        self._badge_line_col.rgba = status_col[:3] + [0.65]
        self.extend_btn.update_theme_colors()
        self.block_btn.update_theme_colors()
        self.del_btn.update_theme_colors()
        self._redraw_trigger()

    def _redraw_frame(self, *args):
        self.canvas.before.clear()
        self._rim_group.clear()
        self._screws_group.clear()
        if self.width <= 4 or self.height <= 4:
            return
        theme_id = settings_manager.theme
        if theme_id == "light":
            panel_tex = self._panel_light_tex
        elif theme_id == "green":
            panel_tex = self._panel_green_tex
        else:
            panel_tex = self._panel_dark_tex

        cx, cy = self.center
        sc = float(self.card_scale)
        w = self.width * sc
        h = self.height * sc
        x = cx - w * 0.5
        y = cy - h * 0.5

        meta = admin_promo_assets.CARD_META
        rx_n, ry_n, rw_n, rh_n = meta["bay_box_norm"]
        rim_x = x + rx_n * w
        rim_y = y + ry_n * h
        rim_w = rw_n * w
        rim_h = rh_n * h

        pad_side = round(self.width * rx_n + dp(10), 1)
        pad_vert = round(self.height * ry_n + dp(5), 1)
        new_pad = [pad_side, pad_vert, pad_side, pad_vert]
        if [round(v, 1) for v in self.content.padding] != new_pad:
            self.content.padding = new_pad

        r, g, b, _ = self.accent_color
        pg = float(self.press_glow)
        with self.canvas.before:
            Color(1, 1, 1, 1)
            Rectangle(texture=panel_tex, pos=(x, y), size=(w, h))
            if pg > 0.01:
                Color(r, g, b, 0.14 * pg)
                Rectangle(pos=(rim_x, rim_y), size=(rim_w, rim_h))
        draw_chords_bay_rim(self._rim_group, rim_x, rim_y, rim_w, rim_h, theme_id, radius_dp=9)
        draw_chords_screws(self._screws_group, x, y, w, h, theme_id)

    def _trigger_extend(self, *args):
        self._cancel_long_press()
        if self.on_extend_callback:
            self.on_extend_callback(self.promo)

    def _trigger_toggle_block(self, *args):
        self._cancel_long_press()
        if self.on_toggle_block_callback:
            self.on_toggle_block_callback(self.promo)

    def _trigger_delete(self, *args):
        self._cancel_long_press()
        if self.on_delete_callback:
            Animation(card_scale=0.975, press_glow=1.0, duration=0.08).start(self)
            Clock.schedule_once(
                lambda dt: Animation(card_scale=1.0, press_glow=0.0, duration=0.16).start(self), 0.09
            )
            self.on_delete_callback(self.promo)

    def _cancel_long_press(self):
        if self._long_press_event:
            self._long_press_event.cancel()
            self._long_press_event = None

    def on_touch_down(self, touch):
        for btn in (self.extend_btn, self.block_btn, self.del_btn):
            if btn.collide_point(*touch.pos):
                return super().on_touch_down(touch)
        if self.collide_point(*touch.pos):
            self._touch_down_pos = touch.pos
            self._cancel_long_press()
            self._long_press_event = Clock.schedule_once(
                lambda dt: self._trigger_delete(), self.LONG_PRESS_TIME
            )
            Animation(press_glow=0.8, duration=0.12).start(self)
        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        if self._touch_down_pos:
            if abs(touch.x - self._touch_down_pos[0]) > dp(10) or abs(touch.y - self._touch_down_pos[1]) > dp(10):
                self._cancel_long_press()
                Animation(press_glow=0.0, duration=0.12).start(self)
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        self._touch_down_pos = None
        self._cancel_long_press()
        Animation(press_glow=0.0, duration=0.14).start(self)
        return super().on_touch_up(touch)


class StudioAdminPromoListSection(MDBoxLayout):
    """Нижний блок списка промокодов с заголовком, карточкой и пагинацией."""

    def __init__(self, on_delete=None, on_toggle_block=None, on_extend=None, **kwargs):
        super().__init__(**kwargs)
        self.on_delete_callback = on_delete
        self.on_toggle_block_callback = on_toggle_block
        self.on_extend_callback = on_extend
        self._promos = []
        self._cards = []
        self._slides = []
        self._page = 0
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.adaptive_height = True
        self.spacing = dp(4)  # было dp(6) — чуть плотнее

        # Заголовок секции "Действующие промокоды"
        self.section_title = MDLabel(
            text="Действующие промокоды",
            font_size=sp(14),
            bold=True,
            halign="center",
            valign="middle",
            size_hint=(1, None),
            height=dp(24),
            theme_text_color="Custom",
        )
        self.add_widget(self.section_title)

        self.card_holder = MDBoxLayout(
            orientation="vertical",
            size_hint=(1, None),
            height=StudioAdminPromoCard.CARD_HEIGHT,
        )
        self.add_widget(self.card_holder)

        self.carousel = None
        self.nav_row = MDBoxLayout(
            orientation="horizontal",
            size_hint=(1, None),
            height=dp(32),
            padding=[dp(24), 0, dp(24), 0],
            spacing=dp(8),
        )
        self.prev_btn = AlfaArrowPad(direction="left", on_release=lambda: self._step(-1))
        self.prev_btn.width = dp(38)
        self.page_lbl = MDLabel(
            text="0 / 0",
            font_size=sp(12.5),
            bold=True,
            halign="center",
            valign="middle",
            size_hint=(1, 1),
            theme_text_color="Custom",
        )
        self.next_btn = AlfaArrowPad(direction="right", on_release=lambda: self._step(1))
        self.next_btn.width = dp(38)
        self.nav_row.add_widget(self.prev_btn)
        self.nav_row.add_widget(self.page_lbl)
        self.nav_row.add_widget(self.next_btn)
        self.add_widget(self.nav_row)

        self.update_theme_colors()

    def set_placeholder(self, text):
        self._promos = []
        self._cards = []
        self._slides = []
        self._page = 0
        self.carousel = None
        self.card_holder.clear_widgets()
        self.card_holder.height = dp(48)
        pal = get_admin_promo_palette(settings_manager.theme)
        lbl = MDLabel(
            text=text,
            halign="center",
            valign="middle",
            font_size=sp(13),
            theme_text_color="Custom",
            text_color=pal["text_secondary"],
            size_hint=(1, 1),
        )
        self.card_holder.add_widget(lbl)
        self.nav_row.opacity = 0
        self.nav_row.disabled = True
        self.nav_row.height = 0

    def set_promos(self, promos):
        self._promos = list(promos or [])
        if not self._promos:
            self.set_placeholder("Промокодов пока нет")
            return
        if self._page >= len(self._promos):
            self._page = max(0, len(self._promos) - 1)
        self._build_carousel()

    def _build_carousel(self):
        total = len(self._promos)
        self.card_holder.clear_widgets()
        self.card_holder.height = StudioAdminPromoCard.CARD_HEIGHT
        self._cards = []
        self._slides = []
        self.carousel = Carousel(
            direction="right",
            loop=(total > 1),
            size_hint=(1, 1),
            anim_move_duration=0.22,
        )
        self.carousel.bind(current_slide=self._on_slide_changed)
        for promo in self._promos:
            slide = MDBoxLayout(orientation="vertical", size_hint=(1, 1))
            card = StudioAdminPromoCard(
                promo=promo,
                on_delete=self.on_delete_callback,
                on_toggle_block=self.on_toggle_block_callback,
                on_extend=self.on_extend_callback,
            )
            slide.add_widget(card)
            self.carousel.add_widget(slide)
            self._slides.append(slide)
            self._cards.append(card)
        self.card_holder.add_widget(self.carousel)
        if 0 <= self._page < len(self._slides):
            self.carousel.load_slide(self._slides[self._page])
        self._sync_nav_bar()

        def _force_sync_cards(dt):
            self.card_holder.do_layout()
            for sl in self._slides:
                sl.do_layout()
            for c in self._cards:
                c.do_layout()
                c._redraw_frame()

        Clock.schedule_once(_force_sync_cards, 0)

    def _on_slide_changed(self, instance, slide):
        if not self._slides or slide not in self._slides:
            return
        self._page = self._slides.index(slide)
        self._sync_nav_bar()
        if 0 <= self._page < len(self._cards):
            self._cards[self._page]._redraw_trigger()

    def _step(self, delta):
        total = len(self._promos)
        if total <= 1 or not self.carousel:
            return
        if delta > 0:
            self.carousel.load_next(mode="next")
        else:
            self.carousel.load_previous()

    def _sync_nav_bar(self):
        total = len(self._promos)
        self.page_lbl.text = f"{self._page + 1} / {total}"
        if total > 1:
            self.nav_row.opacity = 1
            self.nav_row.disabled = False
            self.nav_row.height = dp(32)
        else:
            self.nav_row.opacity = 0
            self.nav_row.disabled = True
            self.nav_row.height = 0

    def update_theme_colors(self):
        pal = get_admin_promo_palette(settings_manager.theme)
        self.section_title.text_color = pal["text_primary"]
        self.page_lbl.text_color = pal["text_primary"]
        self.prev_btn.update_theme_colors()
        self.next_btn.update_theme_colors()
        for card in self._cards:
            card.update_theme_colors()
        for child in self.card_holder.children:
            if isinstance(child, MDLabel):
                child.text_color = pal["text_secondary"]


class StudioAdminPromoModal(StudioProfileModal):
    """Студийное модальное окно подтверждения удаления / продления промокода."""
    pass