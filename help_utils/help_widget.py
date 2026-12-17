# help_utils/help_widget.py
"""
Студийные UI-виджеты для экрана помощи (HelpScreen):
- StudioHelpConsole: единая рэковая консоль под 3 темы (green, dark, light) с векторными винтами и обводкой
- Шапка: персонаж-аватар слева + чистое название раздела (без доп. иконок и без выхода за рамки)
- Текстовая область без внутренней рамки с поддержкой скролла для длинных текстов
- Нижняя панель пагинации (< | Название раздела | >) с аккуратными отступами
"""

import base64
import io

from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, InstructionGroup, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.image import Image
from kivy.uix.scrollview import ScrollView
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel

from help_utils.help_texts import get_help_sections
from settings_utils.settings_widget import get_settings_palette
from songs_alfa_utils.menu_widget import (
    AlfaArrowPad,
    draw_songs_bay_rim,
    draw_songs_screws,
)
from state.settings_state import settings_state

try:
    from data.help import help_assets
except ImportError:
    from help_utils.help_generator import save_help_assets
    save_help_assets()
    from data.help import help_assets


def get_help_palette(theme_id=None):
    theme_id = theme_id or settings_state.theme
    base = get_settings_palette(theme_id)
    if theme_id == "light":
        base["badge_bg"] = [0.10, 0.58, 0.30, 0.14]
        base["badge_line"] = [0.10, 0.58, 0.30, 0.35]
    elif theme_id == "dark":
        base["badge_bg"] = [1.0, 0.54, 0.06, 0.16]
        base["badge_line"] = [1.0, 0.54, 0.06, 0.36]
    else:
        base["badge_bg"] = [0.18, 0.92, 0.40, 0.16]
        base["badge_line"] = [0.18, 0.92, 0.40, 0.36]
    return base


class StudioHelpConsole(MDBoxLayout):
    """Единая студийная консоль помощи с векторными винтами, тонкой рамкой ниши и скроллом текста."""

    _dark_tex = None
    _green_tex = None
    _light_tex = None
    _raw_avatar_textures = {}

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.size_hint = (1, 1)
        self.padding = [dp(26), dp(22), dp(26), dp(22)]
        self.spacing = dp(8)

        self._page_idx = 0
        self._sections = get_help_sections(settings_state.language)

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)

        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

        if StudioHelpConsole._dark_tex is None:
            StudioHelpConsole._dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(help_assets.PANEL_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioHelpConsole._green_tex = CoreImage(
                io.BytesIO(base64.b64decode(help_assets.PANEL_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioHelpConsole._light_tex = CoreImage(
                io.BytesIO(base64.b64decode(help_assets.PANEL_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        if not StudioHelpConsole._raw_avatar_textures:
            for key, b64_str in help_assets.RAW_AVATARS_B64.items():
                StudioHelpConsole._raw_avatar_textures[key] = CoreImage(
                    io.BytesIO(base64.b64decode(b64_str)), ext="png", mipmap=True
                ).texture

        self.bind(pos=self._redraw_bg, size=self._redraw_bg)

        # 1. Шапка: персонаж-аватар слева + название раздела слева по нижней линии
        header_row = MDBoxLayout(
            orientation="horizontal",
            size_hint=(1, None),
            height=dp(58),
            spacing=dp(14),
            padding=[dp(8), dp(2), dp(8), dp(4)],
        )

        avatar_holder = AnchorLayout(anchor_x="left", anchor_y="bottom", size_hint=(None, 1), width=dp(52))
        self.avatar_image = Image(
            size_hint=(None, None),
            size=(dp(52), dp(52)),
            allow_stretch=True,
            keep_ratio=True,
        )
        avatar_holder.add_widget(self.avatar_image)
        header_row.add_widget(avatar_holder)

        self.section_title = MDLabel(
            text="О приложении",
            font_size=sp(15.5),
            bold=True,
            halign="left",
            valign="bottom",
            size_hint=(1, 1),
            theme_text_color="Custom",
            line_height=1.15,
        )
        self.section_title.bind(size=self._sync_title_size)
        header_row.add_widget(self.section_title)

        self.add_widget(header_row)

        # 2. Прокручиваемая текстовая область без внутренней рамки
        self.text_scroll = ScrollView(
            size_hint=(1, 1),
            do_scroll_x=False,
            bar_width=dp(2.5),
            scroll_type=["bars", "content"],
        )

        text_box = MDBoxLayout(
            orientation="vertical",
            size_hint_y=None,
            adaptive_height=True,
            padding=[dp(8), dp(4), dp(8), dp(8)],
        )
        text_box.bind(minimum_height=text_box.setter("height"))

        self.body_label = MDLabel(
            text="",
            font_size=sp(13.8),
            halign="left",
            valign="top",
            size_hint_y=None,
            adaptive_height=True,
            theme_text_color="Custom",
            line_height=1.32,
        )
        self.body_label.bind(width=self._sync_text_width)
        text_box.add_widget(self.body_label)

        self.text_scroll.add_widget(text_box)
        self.add_widget(self.text_scroll)

        # 3. Нижняя панель пагинации (< | Название раздела | >)
        nav_row = MDBoxLayout(
            orientation="horizontal",
            size_hint=(1, None),
            height=dp(52),
            spacing=dp(10),
            padding=[dp(6), dp(4), dp(6), dp(4)],
        )

        self.prev_btn = AlfaArrowPad(direction="left", on_release=lambda: self.step_page(-1))
        self.prev_btn.width = dp(44)

        self.page_badge = AnchorLayout(
            anchor_x="center",
            anchor_y="center",
            size_hint=(1, 1),
            padding=[dp(10), 0, dp(10), 0],
        )
        with self.page_badge.canvas.before:
            self._badge_bg = Color(0.18, 0.92, 0.40, 0.16)
            self._badge_rect = RoundedRectangle(
                pos=self.page_badge.pos,
                size=self.page_badge.size,
                radius=[dp(10)],
                segments=48,
            )
        with self.page_badge.canvas.after:
            self._badge_line_col = Color(0.18, 0.92, 0.40, 0.36)
            self._badge_line = Line(
                rounded_rectangle=(
                    self.page_badge.x,
                    self.page_badge.y,
                    self.page_badge.width,
                    self.page_badge.height,
                    dp(10),
                    64,
                ),
                width=dp(0.9),
            )
        self.page_badge.bind(pos=self._sync_badge, size=self._sync_badge)

        self.page_label = MDLabel(
            text="О приложении",
            font_size=sp(13),
            bold=True,
            halign="center",
            valign="middle",
            theme_text_color="Custom",
            shorten=True,
            shorten_from="right",
        )
        self.page_label.bind(size=self._sync_badge_text_size)
        self.page_badge.add_widget(self.page_label)

        self.next_btn = AlfaArrowPad(direction="right", on_release=lambda: self.step_page(1))
        self.next_btn.width = dp(44)

        nav_row.add_widget(self.prev_btn)
        nav_row.add_widget(self.page_badge)
        nav_row.add_widget(self.next_btn)
        self.add_widget(nav_row)

        self.update_theme_colors()
        self._render_page()

    def _sync_badge(self, *args):
        self._badge_rect.pos = self.page_badge.pos
        self._badge_rect.size = self.page_badge.size
        self._badge_line.rounded_rectangle = (
            self.page_badge.x,
            self.page_badge.y,
            self.page_badge.width,
            self.page_badge.height,
            dp(10),
            64,
        )

    def _sync_title_size(self, instance, size):
        instance.text_size = (max(dp(40), size[0]), max(dp(20), size[1]))

    def _sync_badge_text_size(self, instance, size):
        instance.text_size = (max(dp(40), size[0]), size[1])

    def _sync_text_width(self, instance, width):
        instance.text_size = (max(dp(40), width), None)

    def _redraw_bg(self, *args):
        self.canvas.before.clear()
        self._rim_group.clear()
        self._screws_group.clear()

        if self.width <= 10 or self.height <= 10:
            return

        theme_id = settings_state.theme
        if theme_id == "light":
            tex = self._light_tex
        elif theme_id == "green":
            tex = self._green_tex
        else:
            tex = self._dark_tex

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

    def step_page(self, delta):
        total = len(self._sections)
        if total <= 0:
            return
        self._page_idx = (self._page_idx + delta) % total
        self._render_page()

    def reset_to_first_page(self):
        self._page_idx = 0
        self._sections = get_help_sections(settings_state.language)
        self._render_page()

    def update_language(self):
        self._sections = get_help_sections(settings_state.language)
        self._render_page()

    def _render_page(self):
        if not self._sections:
            return
        total = len(self._sections)
        self._page_idx = max(0, min(total - 1, self._page_idx))
        sec = self._sections[self._page_idx]

        av_tex = self._raw_avatar_textures.get(sec["avatar"]) or next(
            iter(self._raw_avatar_textures.values()), None
        )
        if av_tex:
            self.avatar_image.texture = av_tex

        self.section_title.text = sec["title"]
        self.body_label.text = sec["body"]
        self.page_label.text = sec["title"]
        self.text_scroll.scroll_y = 1.0

    def update_theme_colors(self):
        pal = get_help_palette(settings_state.theme)
        self._redraw_bg()
        self.section_title.text_color = pal["text_primary"]
        self.body_label.text_color = pal["text_primary"]
        self.text_scroll.bar_color = pal["accent"]
        self.text_scroll.bar_inactive_color = [pal["accent"][0], pal["accent"][1], pal["accent"][2], 0.25]
        self._badge_bg.rgba = pal["badge_bg"]
        self._badge_line_col.rgba = pal["badge_line"]
        self.page_label.text_color = pal["accent"]
        self.prev_btn.update_theme_colors()
        self.next_btn.update_theme_colors()