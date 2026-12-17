# settings_utils/settings_widget.py
import base64
import io

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.text import Label as CoreLabel
from kivy.graphics import Color, InstructionGroup, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, ListProperty, StringProperty
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.carousel import Carousel
from kivy.uix.image import Image
from kivy.uix.widget import Widget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDIcon, MDLabel

from settings_utils.flag_widget import WavingFlagImage
from songs_alfa_utils.menu_widget import (
    AlfaArrowPad,
    _draw_crisp_hardware_key,
    draw_songs_bay_rim,
    draw_songs_screws,
)
from state.settings_state import settings_state as settings_manager
from localization.localization import get_text

try:
    from data.settings import settings_assets
except ImportError:
    from settings_utils.settings_generator import save_settings_assets
    save_settings_assets()
    from data.settings import settings_assets


def get_settings_palette(theme_id):
    if theme_id == "light":
        return {
            "accent": [0.08, 0.58, 0.30, 1.0],
            "text_primary": [0.10, 0.16, 0.13, 1.0],
            "text_secondary": [0.36, 0.44, 0.40, 0.90],
            "well_bg": [0.87, 0.90, 0.89, 1.0],
            "well_line": [0.45, 0.55, 0.50, 0.55],
            "divider": [0.10, 0.52, 0.28, 0.26],
        }
    elif theme_id == "dark":
        return {
            "accent": [1.0, 0.52, 0.04, 1.0],
            "text_primary": [0.96, 0.97, 0.98, 1.0],
            "text_secondary": [0.68, 0.72, 0.76, 0.86],
            "well_bg": [0.06, 0.07, 0.09, 0.96],
            "well_line": [0.32, 0.36, 0.40, 0.50],
            "divider": [1.0, 0.52, 0.04, 0.22],
        }
    return {
        "accent": [0.18, 0.92, 0.40, 1.0],
        "text_primary": [0.94, 0.99, 0.96, 1.0],
        "text_secondary": [0.66, 0.82, 0.74, 0.86],
        "well_bg": [0.05, 0.08, 0.07, 0.96],
        "well_line": [0.22, 0.46, 0.34, 0.55],
        "divider": [0.18, 0.92, 0.40, 0.22],
    }


class StudioSettingsConsole(MDBoxLayout):
    """Единая студийная рэковая консоль экрана настроек с векторными винтами и тонкой рамкой ниши."""

    _dark_tex = None
    _green_tex = None
    _light_tex = None

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.padding = [dp(26), dp(18), dp(26), dp(18)]
        self.spacing = dp(12)

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)

        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

        if StudioSettingsConsole._dark_tex is None:
            StudioSettingsConsole._dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(settings_assets.PANEL_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioSettingsConsole._green_tex = CoreImage(
                io.BytesIO(base64.b64decode(settings_assets.PANEL_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioSettingsConsole._light_tex = CoreImage(
                io.BytesIO(base64.b64decode(settings_assets.PANEL_LIGHT_B64)), ext="png", mipmap=True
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

        # Координаты внутренней ниши (960x1140: стойки по 54px, отступы сверху/снизу 34px)
        bay_x = self.x + self.width * (54.0 / 960.0)
        bay_w = self.width * (852.0 / 960.0)
        bay_y = self.y + self.height * (34.0 / 1140.0)
        bay_h = self.height * (1072.0 / 1140.0)

        draw_songs_bay_rim(self._rim_group, [(bay_x, bay_y, bay_w, bay_h, dp(9))], theme_id)
        draw_songs_screws(self._screws_group, self.x, self.y, self.width, self.height, theme_id)


class StudioSectionDivider(Widget):
    """Студийный разделитель секций внутри единой консоли настроек."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (1, None)
        self.height = dp(2)
        self.bind(pos=self._redraw, size=self._redraw)

    def _redraw(self, *args):
        self.canvas.clear()
        if self.width <= 10:
            return
        pal = get_settings_palette(settings_manager.theme)
        r, g, b, a = pal["divider"]
        with self.canvas:
            Color(r, g, b, a)
            Line(points=[self.x + dp(4), self.center_y, self.right - dp(4), self.center_y], width=dp(1.0))


class StudioThemeTile(ButtonBehavior, Widget):
    """Аппаратная клавиша выбора темы с 4x SSAA иконкой и неоновой подсветкой."""

    theme_id = StringProperty("green")
    title_text = StringProperty("")
    is_active = BooleanProperty(False)
    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.92, 0.40, 1.0])

    _icon_textures = {}

    def __init__(self, theme_id, title_key, default_title, active_theme, on_select=None, **kwargs):
        super().__init__(**kwargs)
        self.theme_id = theme_id
        self.title_key = title_key
        self.default_title = default_title
        self.on_select = on_select
        self.is_active = (theme_id == active_theme)
        self.size_hint = (1, 1)

        if not StudioThemeTile._icon_textures:
            for tid, b64_str in settings_assets.THEME_ICONS_B64.items():
                StudioThemeTile._icon_textures[tid] = CoreImage(
                    io.BytesIO(base64.b64decode(b64_str)), ext="png", mipmap=True
                ).texture

        self.title_text = get_text(self.title_key, self.default_title)
        self.bind(
            pos=self._redraw,
            size=self._redraw,
            is_active=self._redraw,
            is_pressed=self._redraw,
            title_text=self._redraw,
            accent_color=self._redraw,
        )
        self.update_visuals(active_theme)

    @staticmethod
    def _own_accent(tid):
        if tid == "light":
            return [0.08, 0.65, 0.34, 1.0]
        elif tid == "dark":
            return [1.0, 0.52, 0.04, 1.0]
        return [0.18, 0.92, 0.40, 1.0]

    def on_press(self):
        Clock.unschedule(self._reset_press)
        self.is_pressed = True

    def on_release(self):
        Clock.schedule_once(self._reset_press, 0.14)
        if self.on_select:
            self.on_select(self.theme_id)

    def _reset_press(self, dt):
        self.is_pressed = False

    def update_language(self):
        self.title_text = get_text(self.title_key, self.default_title)

    def update_visuals(self, active_theme):
        self.is_active = (self.theme_id == active_theme)
        self.accent_color = self._own_accent(self.theme_id)
        self._redraw()

    def _redraw(self, *args):
        self.canvas.clear()
        if self.width <= 6 or self.height <= 6:
            return

        is_light_app = settings_manager.theme == "light"
        c = list(self.accent_color)
        r, g, b = float(c[0]), float(c[1]), float(c[2])

        kx, ky, kw, kh = _draw_crisp_hardware_key(
            self.canvas,
            self.x,
            self.y,
            self.width,
            self.height,
            radius=dp(12),
            is_light=is_light_app,
            pressed=self.is_pressed,
            r=r,
            g=g,
            b=b,
            lit_rim=self.is_active,
        )

        ico_tex = self._icon_textures.get(self.theme_id)
        with self.canvas:
            if ico_tex is not None:
                ico_s = round(min(kw, kh) * 0.44)
                icx = kx + kw * 0.5
                icy = ky + kh * 0.62
                Color(1, 1, 1, 1.0 if self.is_active else 0.78)
                Rectangle(
                    texture=ico_tex,
                    pos=(round(icx - ico_s * 0.5), round(icy - ico_s * 0.5)),
                    size=(ico_s, ico_s),
                )

            if self.is_active:
                txt_col = (
                    (0.06, 0.48, 0.24, 1.0)
                    if is_light_app
                    else (min(1.0, r + 0.26), min(1.0, g + 0.26), min(1.0, b + 0.26), 1.0)
                )
            else:
                txt_col = (0.28, 0.34, 0.31, 0.85) if is_light_app else (0.76, 0.80, 0.84, 0.82)

            lbl = CoreLabel(text=self.title_text, font_size=sp(12), bold=self.is_active, color=txt_col)
            lbl.refresh()
            tex = lbl.texture
            if tex:
                tcx = kx + kw * 0.5
                tcy = ky + kh * 0.24
                Color(1, 1, 1, 1)
                Rectangle(
                    texture=tex,
                    pos=(round(tcx - tex.width * 0.5), round(tcy - tex.height * 0.5)),
                    size=tex.size,
                )


class StudioThemeSection(MDBoxLayout):
    """Секция выбора темы внутри единой консоли настроек."""

    def __init__(self, current_theme, on_theme_selected=None, **kwargs):
        super().__init__(**kwargs)
        self.on_theme_selected = on_theme_selected
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.height = dp(112)
        self.spacing = dp(8)

        header_row = MDBoxLayout(
            orientation="horizontal",
            size_hint=(1, None),
            height=dp(24),
            spacing=dp(6),
            md_bg_color=[0, 0, 0, 0],
        )
        header_row.add_widget(Widget(size_hint_x=1))

        self.icon_w = MDIcon(
            icon="palette-outline",
            font_size=sp(18),
            halign="center",
            valign="middle",
            size_hint=(None, 1),
            width=dp(22),
            theme_text_color="Custom",
        )
        self.title_w = MDLabel(
            text=get_text("theme", "Тема"),
            font_size=sp(14),
            bold=True,
            halign="left",
            valign="middle",
            size_hint=(None, 1),
            adaptive_width=True,
            shorten=False,
            theme_text_color="Custom",
        )
        header_row.add_widget(self.icon_w)
        header_row.add_widget(self.title_w)
        header_row.add_widget(Widget(size_hint_x=1))
        self.add_widget(header_row)

        row = MDBoxLayout(orientation="horizontal", size_hint=(1, 1), spacing=dp(8))
        self.tiles = []
        for tid, tkey, tdef in (
            ("green", "theme_green", "Зелёная"),
            ("light", "theme_light", "Светлая"),
            ("dark", "theme_dark", "Тёмная"),
        ):
            tile = StudioThemeTile(
                theme_id=tid,
                title_key=tkey,
                default_title=tdef,
                active_theme=current_theme,
                on_select=self._select,
            )
            row.add_widget(tile)
            self.tiles.append(tile)

        self.add_widget(row)
        self.update_visuals(current_theme)

    def _select(self, theme_id):
        self.update_visuals(theme_id)
        if self.on_theme_selected:
            self.on_theme_selected(theme_id)

    def update_language(self):
        self.title_w.text = get_text("theme", "Тема")
        self.title_w.texture_update()
        for t in self.tiles:
            t.update_language()

    def update_visuals(self, active_theme):
        pal = get_settings_palette(active_theme)
        self.icon_w.text_color = pal["accent"]
        self.title_w.text_color = pal["text_primary"]
        for t in self.tiles:
            t.update_visuals(active_theme)


class StudioAvatarSection(MDBoxLayout):
    """Секция выбора гитарного аватара внутри единой консоли настроек."""

    def __init__(self, avatars, load_tex_fn, current_avatar, current_theme, on_avatar_selected=None, **kwargs):
        super().__init__(**kwargs)
        self.avatars = avatars
        self.load_tex_fn = load_tex_fn
        self.on_avatar_selected = on_avatar_selected
        self._programmatic = False

        self.orientation = "horizontal"
        self.size_hint = (1, None)
        self.height = dp(82)
        self.spacing = dp(8)

        left_col = AnchorLayout(anchor_x="center", anchor_y="center", size_hint=(0.44, 1))
        title_row = MDBoxLayout(orientation="horizontal", size_hint=(1, None), height=dp(24), spacing=dp(6))
        title_row.add_widget(Widget(size_hint_x=1))

        self.icon_w = MDIcon(
            icon="account-music-outline",
            font_size=sp(17),
            halign="center",
            valign="middle",
            size_hint=(None, 1),
            width=dp(20),
            theme_text_color="Custom",
        )
        self.title_w = MDLabel(
            text=get_text("avatar", "Аватар"),
            font_size=sp(13.5),
            bold=True,
            halign="left",
            valign="middle",
            size_hint=(None, 1),
            adaptive_width=True,
            shorten=False,
            theme_text_color="Custom",
        )
        title_row.add_widget(self.icon_w)
        title_row.add_widget(self.title_w)
        title_row.add_widget(Widget(size_hint_x=1))
        left_col.add_widget(title_row)
        self.add_widget(left_col)

        self.well = MDBoxLayout(
            orientation="horizontal",
            size_hint=(0.56, 1),
            padding=[dp(4), dp(4), dp(4), dp(4)],
            spacing=dp(2),
        )

        with self.well.canvas.before:
            self._well_bg = Color(0.06, 0.08, 0.09, 0.95)
            self._well_rect = RoundedRectangle(pos=self.well.pos, size=self.well.size, radius=[dp(10)], segments=48)
        with self.well.canvas.after:
            self._well_line_col = Color(0.3, 0.3, 0.3, 0.5)
            self._well_line = Line(
                rounded_rectangle=(self.well.x, self.well.y, self.well.width, self.well.height, dp(10), 64),
                width=dp(0.9),
            )
        self.well.bind(pos=self._sync_well, size=self._sync_well)

        self.left_btn = AlfaArrowPad(direction="left", on_release=lambda: self._step(-1))
        self.left_btn.width = dp(30)

        self.carousel = Carousel(direction="right", loop=True, size_hint=(1, 1), anim_move_duration=0.20)
        self.carousel.bind(current_slide=self._on_slide_changed)

        self.right_btn = AlfaArrowPad(direction="right", on_release=lambda: self._step(1))
        self.right_btn.width = dp(30)

        self.well.add_widget(self.left_btn)
        self.well.add_widget(self.carousel)
        self.well.add_widget(self.right_btn)
        self.add_widget(self.well)

        self.slides = []
        self.slide_images = []
        self._build_slides()
        self.set_current(current_avatar, animate=False)
        self.update_visuals(current_theme)

    def _sync_well(self, *args):
        self._well_rect.pos = self.well.pos
        self._well_rect.size = self.well.size
        self._well_line.rounded_rectangle = (self.well.x, self.well.y, self.well.width, self.well.height, dp(10), 64)

    def _build_slides(self):
        self.carousel.clear_widgets()
        self.slides = []
        self.slide_images = []
        for av_name in self.avatars:
            holder = AnchorLayout(anchor_x="center", anchor_y="center", size_hint=(1, 1))
            img = Image(
                size_hint=(None, None),
                size=(dp(68), dp(68)),
                allow_stretch=True,
                keep_ratio=True,
            )
            tex = self.load_tex_fn(av_name)
            if tex:
                img.texture = tex
            holder.add_widget(img)
            self.carousel.add_widget(holder)
            self.slides.append((av_name, holder))
            self.slide_images.append((av_name, img))

    def update_visuals(self, active_theme):
        pal = get_settings_palette(active_theme)
        self.icon_w.text_color = pal["accent"]
        self.title_w.text_color = pal["text_primary"]
        self._well_bg.rgba = pal["well_bg"]
        self._well_line_col.rgba = pal["well_line"]
        self.left_btn.update_theme_colors()
        self.right_btn.update_theme_colors()
        for av_name, img in getattr(self, "slide_images", []):
            tex = self.load_tex_fn(av_name, theme_id=active_theme)
            if tex:
                img.texture = tex

    def set_current(self, avatar_name, animate=False):
        if not self.avatars:
            return
        idx = self.avatars.index(avatar_name) if avatar_name in self.avatars else 0
        _, slide_w = self.slides[idx]
        self._programmatic = True
        if animate:
            self.carousel.load_slide(slide_w)
        else:
            old = self.carousel.anim_move_duration
            self.carousel.anim_move_duration = 0
            self.carousel.load_slide(slide_w)
            self.carousel.anim_move_duration = old
        Clock.schedule_once(lambda dt: setattr(self, "_programmatic", False), 0.22)

    def _step(self, direction):
        if len(self.avatars) <= 1:
            return
        if direction > 0:
            self.carousel.load_next(mode="next")
        else:
            self.carousel.load_previous()

    def _on_slide_changed(self, instance, slide):
        for av_name, slide_w in self.slides:
            if slide_w is slide:
                if not self._programmatic and self.on_avatar_selected:
                    self.on_avatar_selected(av_name)
                break

    def update_language(self):
        self.title_w.text = get_text("avatar", "Аватар")
        self.title_w.texture_update()


class StudioLanguageSection(MDBoxLayout):
    """Секция выбора языка с 3D-флагами внутри единой консоли настроек."""

    LANGUAGES = [
        ("ru", "Русский"),
        ("en", "English"),
        ("es", "Español"),
        ("pt", "Português"),
        ("de", "Deutsch"),
        ("fr", "Français"),
        ("it", "Italiano"),
        ("pl", "Polski"),
        ("hu", "Magyar"),
        ("az", "Azərbaycan"),
        ("kk", "Қазақша"),
        ("tr", "Türkçe"),
    ]

    def __init__(self, current_lang, current_theme, on_lang_selected=None, **kwargs):
        super().__init__(**kwargs)
        self.on_lang_selected = on_lang_selected
        self._programmatic = False

        self.orientation = "horizontal"
        self.size_hint = (1, None)
        self.height = dp(82)
        self.spacing = dp(8)

        left_col = AnchorLayout(anchor_x="center", anchor_y="center", size_hint=(0.44, 1))
        title_row = MDBoxLayout(orientation="horizontal", size_hint=(1, None), height=dp(24), spacing=dp(6))
        title_row.add_widget(Widget(size_hint_x=1))

        self.icon_w = MDIcon(
            icon="translate",
            font_size=sp(17),
            halign="center",
            valign="middle",
            size_hint=(None, 1),
            width=dp(20),
            theme_text_color="Custom",
        )
        self.title_w = MDLabel(
            text=get_text("language", "Язык"),
            font_size=sp(13.5),
            bold=True,
            halign="left",
            valign="middle",
            size_hint=(None, 1),
            adaptive_width=True,
            shorten=False,
            theme_text_color="Custom",
        )
        title_row.add_widget(self.icon_w)
        title_row.add_widget(self.title_w)
        title_row.add_widget(Widget(size_hint_x=1))
        left_col.add_widget(title_row)
        self.add_widget(left_col)

        self.well = MDBoxLayout(
            orientation="horizontal",
            size_hint=(0.56, 1),
            padding=[dp(4), dp(4), dp(4), dp(4)],
            spacing=dp(2),
        )

        with self.well.canvas.before:
            self._well_bg = Color(0.06, 0.08, 0.09, 0.95)
            self._well_rect = RoundedRectangle(pos=self.well.pos, size=self.well.size, radius=[dp(10)], segments=48)
        with self.well.canvas.after:
            self._well_line_col = Color(0.3, 0.3, 0.3, 0.5)
            self._well_line = Line(
                rounded_rectangle=(self.well.x, self.well.y, self.well.width, self.well.height, dp(10), 64),
                width=dp(0.9),
            )
        self.well.bind(pos=self._sync_well, size=self._sync_well)

        self.left_btn = AlfaArrowPad(direction="left", on_release=lambda: self._step(-1))
        self.left_btn.width = dp(30)

        self.carousel = Carousel(direction="right", loop=True, size_hint=(1, 1), anim_move_duration=0.20)
        self.carousel.bind(current_slide=self._on_slide_changed)

        self.right_btn = AlfaArrowPad(direction="right", on_release=lambda: self._step(1))
        self.right_btn.width = dp(30)

        self.well.add_widget(self.left_btn)
        self.well.add_widget(self.carousel)
        self.well.add_widget(self.right_btn)
        self.add_widget(self.well)

        self.slides = []
        self.name_labels = []
        self._build_slides()
        self.set_current(current_lang, animate=False)
        self.update_visuals(current_theme)

    def _sync_well(self, *args):
        self._well_rect.pos = self.well.pos
        self._well_rect.size = self.well.size
        self._well_line.rounded_rectangle = (self.well.x, self.well.y, self.well.width, self.well.height, dp(10), 64)

    def _build_slides(self):
        self.carousel.clear_widgets()
        self.slides = []
        self.name_labels = []
        for code, lang_name in self.LANGUAGES:
            box = MDBoxLayout(orientation="vertical", size_hint=(1, 1), spacing=dp(2))
            box.add_widget(Widget(size_hint_y=1))
            box.add_widget(WavingFlagImage(lang_code=code, flag_width=dp(46), flag_height=dp(30)))
            lbl = MDLabel(
                text=lang_name,
                font_size=sp(12),
                bold=True,
                halign="center",
                valign="middle",
                size_hint_y=None,
                height=dp(16),
                theme_text_color="Custom",
            )
            box.add_widget(lbl)
            self.name_labels.append(lbl)
            box.add_widget(Widget(size_hint_y=1))
            self.carousel.add_widget(box)
            self.slides.append((code, box))

    def set_current(self, lang_code, animate=False):
        codes = [c for c, _ in self.LANGUAGES]
        idx = codes.index(lang_code) if lang_code in codes else 0
        _, slide_w = self.slides[idx]
        self._programmatic = True
        if animate:
            self.carousel.load_slide(slide_w)
        else:
            old = self.carousel.anim_move_duration
            self.carousel.anim_move_duration = 0
            self.carousel.load_slide(slide_w)
            self.carousel.anim_move_duration = old
        Clock.schedule_once(lambda dt: setattr(self, "_programmatic", False), 0.22)

    def _step(self, direction):
        if direction > 0:
            self.carousel.load_next(mode="next")
        else:
            self.carousel.load_previous()

    def _on_slide_changed(self, instance, slide):
        for code, slide_w in self.slides:
            if slide_w is slide:
                if not self._programmatic and self.on_lang_selected:
                    self.on_lang_selected(code)
                break

    def update_language(self):
        self.title_w.text = get_text("language", "Язык")
        self.title_w.texture_update()

    def update_visuals(self, active_theme):
        pal = get_settings_palette(active_theme)
        self.icon_w.text_color = pal["accent"]
        self.title_w.text_color = pal["text_primary"]
        self._well_bg.rgba = pal["well_bg"]
        self._well_line_col.rgba = pal["well_line"]
        self.left_btn.update_theme_colors()
        self.right_btn.update_theme_colors()
        for lbl in self.name_labels:
            lbl.text_color = pal["text_primary"]