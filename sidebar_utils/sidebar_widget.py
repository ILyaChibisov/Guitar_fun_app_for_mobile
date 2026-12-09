"""
Студийные UI-виджеты для выдвижного бокового меню (Sidebar):
- StudioSidebarPanel: рэковая металлическая стойка под 3 темы (green, dark, light)
- StudioSidebarHeader: шапка профиля с медальоном аватара и бейджем статуса
- StudioSidebarItem: аппаратная клавиша раздела с 4x SSAA иконкой (без лишней стрелки у админки)
"""

import base64
import io

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.text import Label as CoreLabel
from kivy.graphics import Color, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, ListProperty, StringProperty
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.image import Image
from kivy.uix.widget import Widget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel

from api.client import api
from songs_alfa_utils.menu_widget import _draw_crisp_hardware_key
from state.settings_state import settings_state

try:
    from data.sidebar import sidebar_assets
except ImportError:
    from sidebar_utils.sidebar_generator import save_sidebar_assets
    save_sidebar_assets()
    from data.sidebar import sidebar_assets


def get_sidebar_palette(theme_id=None):
    theme_id = theme_id or settings_state.theme
    if theme_id == "light":
        return {
            "accent": [0.08, 0.58, 0.30, 1.0],
            "text_primary": [0.10, 0.16, 0.13, 1.0],
            "text_secondary": [0.34, 0.44, 0.39, 0.92],
            "header_bg": [0.86, 0.91, 0.88, 0.92],
            "header_line": [0.10, 0.55, 0.30, 0.35],
            "badge_ok_bg": [0.10, 0.58, 0.30, 0.16],
            "badge_ok_txt": [0.06, 0.48, 0.24, 1.0],
            "badge_guest_bg": [0.38, 0.46, 0.42, 0.14],
            "badge_guest_txt": [0.32, 0.40, 0.36, 0.90],
            "divider": [0.10, 0.52, 0.28, 0.24],
            "footer": [0.36, 0.44, 0.40, 0.72],
        }
    elif theme_id == "dark":
        return {
            "accent": [1.0, 0.54, 0.06, 1.0],
            "text_primary": [0.96, 0.97, 0.98, 1.0],
            "text_secondary": [0.68, 0.72, 0.76, 0.88],
            "header_bg": [0.10, 0.11, 0.14, 0.92],
            "header_line": [1.0, 0.54, 0.06, 0.32],
            "badge_ok_bg": [1.0, 0.54, 0.06, 0.18],
            "badge_ok_txt": [1.0, 0.68, 0.24, 1.0],
            "badge_guest_bg": [1.0, 1.0, 1.0, 0.08],
            "badge_guest_txt": [0.72, 0.76, 0.80, 0.86],
            "divider": [1.0, 0.54, 0.06, 0.22],
            "footer": [0.62, 0.66, 0.70, 0.55],
        }
    return {
        "accent": [0.20, 0.94, 0.46, 1.0],
        "text_primary": [0.94, 0.99, 0.96, 1.0],
        "text_secondary": [0.66, 0.84, 0.75, 0.88],
        "header_bg": [0.06, 0.16, 0.12, 0.92],
        "header_line": [0.20, 0.94, 0.46, 0.34],
        "badge_ok_bg": [0.20, 0.94, 0.46, 0.18],
        "badge_ok_txt": [0.36, 0.98, 0.58, 1.0],
        "badge_guest_bg": [1.0, 1.0, 1.0, 0.08],
        "badge_guest_txt": [0.70, 0.84, 0.76, 0.86],
        "divider": [0.20, 0.94, 0.46, 0.22],
        "footer": [0.64, 0.80, 0.72, 0.55],
    }


class StudioSidebarPanel(MDBoxLayout):
    """Корпус выдвижной боковой панели с металлической текстурой и винтами под текущую тему."""

    _panel_textures = {}

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"

        if not StudioSidebarPanel._panel_textures:
            for tid, b64_str in sidebar_assets.SIDEBAR_PANELS_B64.items():
                StudioSidebarPanel._panel_textures[tid] = CoreImage(
                    io.BytesIO(base64.b64decode(b64_str)), ext="png"
                ).texture

        self.bind(pos=self._redraw, size=self._redraw)
        self.update_theme_colors()

    def update_theme_colors(self):
        self._redraw()

    def _redraw(self, *args):
        self.canvas.before.clear()
        if self.width <= 6 or self.height <= 6:
            return
        tex = self._panel_textures.get(settings_state.theme) or self._panel_textures.get("dark")
        with self.canvas.before:
            Color(1, 1, 1, 1)
            Rectangle(texture=tex, pos=self.pos, size=self.size)


class StudioSidebarHeader(MDBoxLayout):
    """Чистая шапка бокового меню без лишней рамки и статуса: только медальон аватара и имя."""

    def __init__(self, on_profile_click=None, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.height = dp(126)
        self.padding = [dp(14), dp(10), dp(14), dp(6)]
        self.spacing = dp(6)
        self.on_profile_click_callback = on_profile_click

        avatar_holder = AnchorLayout(anchor_x="center", anchor_y="center", size_hint=(1, None), height=dp(84))
        self.logo_image = Image(
            size_hint=(None, None),
            size=(dp(82), dp(82)),
            allow_stretch=True,
            keep_ratio=True,
        )
        avatar_holder.add_widget(self.logo_image)
        self.add_widget(avatar_holder)

        self.username_label = MDLabel(
            text=self._get_username(),
            font_size=sp(16),
            halign="center",
            valign="middle",
            size_hint_y=None,
            height=dp(24),
            theme_text_color="Custom",
            bold=True,
            shorten=True,
            shorten_from="right",
        )
        self.add_widget(self.username_label)

        self.bind(on_touch_down=self._on_header_click)
        self._load_logo()
        self.update_theme_colors()

    def _load_logo(self):
        selected_avatar = settings_state.avatar
        if selected_avatar:
            try:
                from screens.settings_screen import load_avatar_texture
                tex = load_avatar_texture(selected_avatar, theme_id=settings_state.theme)
                if tex:
                    self.logo_image.texture = tex
                    self.logo_image.size = (dp(82), dp(82))
                    return
            except Exception:
                pass

    def _get_username(self):
        if api.is_authenticated() and api.user_data:
            return api.user_data.get("username", "Гость")
        return "Гость"

    def _on_header_click(self, instance, touch):
        if self.collide_point(*touch.pos):
            if self.on_profile_click_callback:
                self.on_profile_click_callback()
            return True
        return False

    def update_theme_colors(self):
        pal = get_sidebar_palette()
        self.username_label.text_color = pal["text_primary"]
        self._load_logo()

    def update_user_info(self):
        self.username_label.text = self._get_username()
        self.update_theme_colors()


class StudioSidebarFooter(MDBoxLayout):
    """Нижний блок сайдбара без рамок: 3D-логотип GUITARFANS и версия под текущий язык и тему."""

    def __init__(self, app_version, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.height = dp(82)
        self.padding = [dp(12), dp(4), dp(12), dp(6)]
        self.spacing = dp(2)
        self.app_version = app_version

        logo_wrap = AnchorLayout(
            anchor_x="center",
            anchor_y="center",
            size_hint=(1, None),
            height=dp(52),
        )
        from home_utils.logo_widget import StudioFuturisticLogo
        self.logo_widget = StudioFuturisticLogo(size_hint=(None, None), size=(dp(220), dp(50)))
        logo_wrap.add_widget(self.logo_widget)
        self.add_widget(logo_wrap)

        self.version_label = MDLabel(
            text=self._format_version_text(),
            font_size=sp(12),
            halign="center",
            valign="middle",
            size_hint=(1, None),
            height=dp(20),
            theme_text_color="Custom",
            bold=True,
        )
        self.add_widget(self.version_label)

        self.bind(pos=self._redraw_logo, size=self._redraw_logo)
        self.update_theme_colors()
        self.update_language()

    def _format_version_text(self):
        prefix = "ВЕРСИЯ" if settings_state.language == "ru" else "VERSION"
        return f"{prefix}  {self.app_version}"

    def _redraw_logo(self, *args):
        if hasattr(self.logo_widget, "_redraw"):
            self.logo_widget._redraw()
        elif hasattr(self.logo_widget, "update_canvas"):
            self.logo_widget.update_canvas()

    def update_language(self):
        self.version_label.text = self._format_version_text()

    def update_theme_colors(self):
        pal = get_sidebar_palette()
        self.version_label.text_color = pal["accent"]
        if hasattr(self.logo_widget, "update_theme_colors"):
            self.logo_widget.update_theme_colors()
        self._redraw_logo()




class StudioSidebarItem(ButtonBehavior, Widget):
    """Аппаратная клавиша пункта бокового меню с 4x SSAA иконкой (без лишней стрелки у админки)."""

    icon_key = StringProperty("profile")
    title = StringProperty("")
    screen_name = StringProperty("")
    is_active = BooleanProperty(False)
    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.20, 0.94, 0.46, 1.0])

    _icon_textures = {}

    def __init__(self, icon_key, title, screen_name, on_click=None, **kwargs):
        super().__init__(**kwargs)
        self.icon_key = icon_key
        self.title = title
        self.screen_name = screen_name
        self.on_click_callback = on_click
        self.size_hint = (1, None)
        self.height = dp(48)

        if not StudioSidebarItem._icon_textures:
            for tid, states in sidebar_assets.SIDEBAR_ICONS_B64.items():
                StudioSidebarItem._icon_textures[tid] = {"normal": {}, "active": {}}
                for st_name, items in states.items():
                    for ik, b64_str in items.items():
                        StudioSidebarItem._icon_textures[tid][st_name][ik] = CoreImage(
                            io.BytesIO(base64.b64decode(b64_str)), ext="png"
                        ).texture

        self.bind(
            pos=self._redraw,
            size=self._redraw,
            is_active=self._redraw,
            is_pressed=self._redraw,
            title=self._redraw,
            accent_color=self._redraw,
        )
        self.update_theme_colors()

    def on_press(self):
        Clock.unschedule(self._reset_press)
        self.is_pressed = True

    def on_release(self):
        Clock.schedule_once(self._reset_press, 0.14)
        if self.on_click_callback:
            self.on_click_callback(self.screen_name)

    def _reset_press(self, dt):
        self.is_pressed = False

    def set_active(self, active):
        self.is_active = bool(active)
        self.update_theme_colors()

    def update_theme_colors(self):
        pal = get_sidebar_palette()
        self.accent_color = pal["accent"]
        self._redraw()

    def _redraw(self, *args):
        self.canvas.clear()
        if self.width <= 10 or self.height <= 6:
            return

        theme_id = settings_state.theme
        is_light = theme_id == "light"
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
            lit_rim=self.is_active,
        )

        st_key = "active" if self.is_active else "normal"
        theme_icons = self._icon_textures.get(theme_id) or self._icon_textures.get("dark") or {}
        ico_tex = (theme_icons.get(st_key) or {}).get(self.icon_key)

        pal = get_sidebar_palette(theme_id)
        if self.is_active:
            txt_col = pal["accent"] if is_light else (min(1.0, r + 0.25), min(1.0, g + 0.25), min(1.0, b + 0.25), 1.0)
        else:
            txt_col = pal["text_primary"]

        with self.canvas:
            # 1. Слева только одна 4x SSAA иконка раздела (никаких стрелочек перед ней)
            ico_s = round(dp(22))
            ix = round(kx + dp(14))
            iy = round(ky + (kh - ico_s) * 0.5)
            if ico_tex is not None:
                Color(1, 1, 1, 1.0 if self.is_active else 0.88)
                Rectangle(texture=ico_tex, pos=(ix, iy), size=(ico_s, ico_s))

            # 2. Название пункта меню
            lbl = CoreLabel(text=self.title, font_size=sp(14.5), bold=self.is_active, color=txt_col)
            lbl.refresh()
            tex = lbl.texture
            if tex:
                tx = round(ix + ico_s + dp(12))
                ty = round(ky + (kh - tex.height) * 0.5)
                Color(1, 1, 1, 1)
                Rectangle(texture=tex, pos=(tx, ty), size=tex.size)

            # 3. Мини-индикатор активной вкладки справа (неоновая точка)
            if self.is_active:
                dot_s = dp(6)
                Color(r, g, b, 0.95)
                RoundedRectangle(
                    pos=(round(kx + kw - dp(16)), round(ky + (kh - dot_s) * 0.5)),
                    size=(dot_s, dot_s),
                    radius=[dot_s * 0.5],
                )