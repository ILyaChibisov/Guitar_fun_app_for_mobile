# admin_utils/admin_widget.py
import base64
import io

from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, InstructionGroup, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.carousel import Carousel
from kivy.uix.image import Image
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDIcon, MDLabel

from settings_utils.settings_widget import get_settings_palette
from songs_alfa_utils.menu_widget import (
    AlfaArrowPad,
    draw_songs_bay_rim,
    draw_songs_screws,
)
from state.settings_state import settings_state as settings_manager

try:
    from data.admin import admin_assets
except ImportError:
    from admin_utils.admin_generator import save_admin_assets
    save_admin_assets()
    from data.admin import admin_assets


_PARSER_TEX_CACHE = {}
_ACTION_TEX_CACHE = {}


def get_parser_icon_texture(parser_id):
    if parser_id in _PARSER_TEX_CACHE:
        return _PARSER_TEX_CACHE[parser_id]
    b64 = admin_assets.PARSERS_ICONS_B64.get(parser_id)
    if not b64:
        return None
    tex = CoreImage(io.BytesIO(base64.b64decode(b64)), ext="png", mipmap=True).texture
    _PARSER_TEX_CACHE[parser_id] = tex
    return tex


def get_action_icon_texture(action_id):
    if action_id in _ACTION_TEX_CACHE:
        return _ACTION_TEX_CACHE[action_id]
    b64 = admin_assets.ACTIONS_ICONS_B64.get(action_id)
    if not b64:
        return None
    tex = CoreImage(io.BytesIO(base64.b64decode(b64)), ext="png", mipmap=True).texture
    _ACTION_TEX_CACHE[action_id] = tex
    return tex


class ClickableCarouselItem(ButtonBehavior, AnchorLayout):
    """Элемент карусели со строго центрированной по вертикали плиткой и подписью."""

    def __init__(self, item_id, title, tex, on_open=None, **kwargs):
        super().__init__(**kwargs)
        self.item_id = item_id
        self.on_open = on_open
        self.anchor_x = "center"
        self.anchor_y = "center"
        self.size_hint = (1, 1)

        content = MDBoxLayout(
            orientation="vertical",
            size_hint=(1, None),
            height=dp(76),
            spacing=dp(6),
        )

        self.icon_img = Image(
            size_hint=(None, None),
            size=(dp(52), dp(52)),
            pos_hint={"center_x": 0.5},
            allow_stretch=True,
            keep_ratio=True,
            mipmap=True,
        )
        if tex:
            self.icon_img.texture = tex
        content.add_widget(self.icon_img)

        self.title_lbl = MDLabel(
            text=title,
            font_size=sp(12.5),
            bold=True,
            halign="center",
            valign="middle",
            size_hint=(1, None),
            height=dp(18),
            shorten=True,
            shorten_from="right",
            theme_text_color="Custom",
        )
        self.title_lbl.bind(size=lambda w, s: setattr(w, "text_size", s))
        content.add_widget(self.title_lbl)

        self.add_widget(content)

    def on_release(self):
        if self.on_open:
            self.on_open(self.item_id)


class AdminStudioConsole(MDBoxLayout):
    """Единая студийная рэковая консоль админ-панели с векторными винтами и тонкой рамкой ниши."""

    _dark_tex = None
    _green_tex = None
    _light_tex = None

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.padding = [dp(30), dp(18), dp(30), dp(18)]
        self.spacing = dp(10)

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)

        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

        if AdminStudioConsole._dark_tex is None:
            AdminStudioConsole._dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_assets.PANEL_DARK_B64)), ext="png", mipmap=True
            ).texture
            AdminStudioConsole._green_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_assets.PANEL_GREEN_B64)), ext="png", mipmap=True
            ).texture
            AdminStudioConsole._light_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_assets.PANEL_LIGHT_B64)), ext="png", mipmap=True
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

        bx_n, by_n, bw_n, bh_n = admin_assets.ADMIN_PANEL_META["bay_box_norm"]
        bx = self.x + bx_n * self.width
        by = self.y + by_n * self.height
        bw = bw_n * self.width
        bh = bh_n * self.height

        # Выравниваем внутренние поля строго от границы ниши bay + симметричный зазор inset
        inset_x = dp(12)
        inset_y = dp(10)
        pad_l = bx_n * self.width + inset_x
        pad_r = (1.0 - (bx_n + bw_n)) * self.width + inset_x
        pad_b = by_n * self.height + inset_y
        pad_t = (1.0 - (by_n + bh_n)) * self.height + inset_y
        new_pad = [pad_l, pad_t, pad_r, pad_b]
        if [round(v, 2) for v in self.padding] != [round(v, 2) for v in new_pad]:
            self.padding = new_pad

        with self.canvas.before:
            Color(1, 1, 1, 1)
            Rectangle(texture=tex, pos=self.pos, size=self.size)

        draw_songs_bay_rim(self._rim_group, [(bx, by, bw, bh, dp(9))], theme_id)
        draw_songs_screws(self._screws_group, self.x, self.y, self.width, self.height, theme_id)


class AdminCarouselSection(MDBoxLayout):
    """Универсальная секция админки с пагинацией стрелками и запуском по клику."""

    def __init__(self, section_title, section_icon, items, tex_loader, current_theme, on_item_open=None, **kwargs):
        super().__init__(**kwargs)
        self.items = items
        self.tex_loader = tex_loader
        self.on_item_open = on_item_open

        self.orientation = "horizontal"
        self.size_hint = (1, 1)
        self.spacing = dp(8)
        self.padding = [dp(2), 0, 0, 0]

        # Левая колонка: иконка, заголовок и счётчик пагинации
        left_col = AnchorLayout(anchor_x="left", anchor_y="center", size_hint=(0.38, 1))
        left_box = MDBoxLayout(
            orientation="vertical",
            size_hint=(1, None),
            height=dp(44),
            spacing=dp(2),
        )

        title_row = MDBoxLayout(orientation="horizontal", size_hint=(1, None), height=dp(24), spacing=dp(6))
        self.icon_w = MDIcon(
            icon=section_icon,
            font_size=sp(18),
            halign="center",
            valign="middle",
            size_hint=(None, 1),
            width=dp(20),
            theme_text_color="Custom",
        )
        self.title_w = MDLabel(
            text=section_title,
            font_size=sp(13.5),
            bold=True,
            valign="middle",
            theme_text_color="Custom",
        )
        title_row.add_widget(self.icon_w)
        title_row.add_widget(self.title_w)

        self.counter_w = MDLabel(
            text=f"1 / {len(items)}",
            font_size=sp(11),
            bold=True,
            halign="left",
            valign="middle",
            size_hint=(1, None),
            height=dp(16),
            padding=[dp(26), 0, 0, 0],
            theme_text_color="Custom",
        )

        left_box.add_widget(title_row)
        left_box.add_widget(self.counter_w)
        left_col.add_widget(left_box)
        self.add_widget(left_col)

        # Правая колонка: утопленный колодец с аппаратной пагинацией
        self.well = MDBoxLayout(
            orientation="horizontal",
            size_hint=(0.62, 1),
            padding=[dp(6), dp(6), dp(6), dp(6)],
            spacing=dp(4),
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
        self.left_btn.width = dp(28)

        self.carousel = Carousel(direction="right", loop=True, size_hint=(1, 1), anim_move_duration=0.20)
        self.carousel.bind(current_slide=self._on_slide_changed)

        self.right_btn = AlfaArrowPad(direction="right", on_release=lambda: self._step(1))
        self.right_btn.width = dp(28)

        self.well.add_widget(self.left_btn)
        self.well.add_widget(self.carousel)
        self.well.add_widget(self.right_btn)
        self.add_widget(self.well)

        self.slides = []
        self.slide_widgets = []
        self._build_slides()
        self.update_visuals(current_theme)

    def _sync_well(self, *args):
        self._well_rect.pos = self.well.pos
        self._well_rect.size = self.well.size
        self._well_line.rounded_rectangle = (self.well.x, self.well.y, self.well.width, self.well.height, dp(10), 64)

    def _build_slides(self):
        self.carousel.clear_widgets()
        self.slides = []
        self.slide_widgets = []
        for idx, (item_id, title) in enumerate(self.items):
            tex = self.tex_loader(item_id)
            item_w = ClickableCarouselItem(
                item_id=item_id,
                title=title,
                tex=tex,
                on_open=self.on_item_open,
            )
            self.carousel.add_widget(item_w)
            self.slides.append((idx, item_id, item_w))
            self.slide_widgets.append(item_w)

    def _step(self, direction):
        if len(self.items) <= 1:
            return
        if direction > 0:
            self.carousel.load_next(mode="next")
        else:
            self.carousel.load_previous()

    def _on_slide_changed(self, instance, slide):
        for idx, item_id, slide_w in self.slides:
            if slide_w is slide:
                self.counter_w.text = f"{idx + 1} / {len(self.items)}"
                break

    def update_visuals(self, active_theme):
        pal = get_settings_palette(active_theme)
        self.icon_w.text_color = pal["accent"]
        self.title_w.text_color = pal["text_primary"]
        self.counter_w.text_color = pal["text_secondary"]
        self._well_bg.rgba = pal["well_bg"]
        self._well_line_col.rgba = pal["well_line"]
        self.left_btn.update_theme_colors()
        self.right_btn.update_theme_colors()
        for w in self.slide_widgets:
            w.title_lbl.text_color = pal["text_primary"]