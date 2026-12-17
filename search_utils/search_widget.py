# search_utils/search_widget.py
import base64
import io

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.text import Label as CoreLabel
from kivy.graphics import Color, InstructionGroup, PushMatrix, PopMatrix, Rectangle, Rotate, Scale
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, ListProperty, NumericProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDIconButton
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel

from favorites_utils.pagination_widget import (
    StudioPaginationBar as SearchStudioPaginationBar,
    StudioFavoritesCounterBar as SearchStudioCounterBar,
)
from songs_alfa_utils.card_widget import SongsCountLedBox, _BaseStudioRackCard
from songs_alfa_utils.menu_widget import (
    StudioFindButton,
    _HardwareTextures,
    _draw_crisp_hardware_key,
    draw_songs_bay_rim,
    draw_songs_screws,
)
from state.settings_state import settings_state as settings_manager
from localization.localization import get_text

try:
    from data.search import search_assets
except ImportError:
    from search_utils.search_generator import save_search_assets
    save_search_assets()
    from data.search import search_assets


class _SearchCategoryIcon(Widget):
    """4x SSAA металлическая иконка типа результата (song / chord / term) с подсветкой при нажатии."""

    glow_alpha = NumericProperty(0.0)
    icon_scale = NumericProperty(1.0)
    icon_angle = NumericProperty(0.0)
    accent_color = ListProperty([0.18, 0.88, 0.28, 1.0])

    _cache = {}

    def __init__(self, kind="song", **kwargs):
        super().__init__(**kwargs)
        self.kind = kind
        self.size_hint = (None, 1)
        self.width = dp(38)

        if not _SearchCategoryIcon._cache:
            def _load(b64_str):
                return CoreImage(io.BytesIO(base64.b64decode(b64_str)), ext="png", mipmap=True).texture

            _SearchCategoryIcon._cache = {
                "song": (
                    _load(search_assets.SONG_DARK_B64),
                    _load(search_assets.SONG_LIGHT_B64),
                    _load(search_assets.SONG_MASK_B64),
                ),
                "chord": (
                    _load(search_assets.CHORD_DARK_B64),
                    _load(search_assets.CHORD_LIGHT_B64),
                    _load(search_assets.CHORD_MASK_B64),
                ),
                "term": (
                    _load(search_assets.TERM_DARK_B64),
                    _load(search_assets.TERM_LIGHT_B64),
                    _load(search_assets.TERM_MASK_B64),
                ),
            }

        self.bind(
            pos=self._redraw,
            size=self._redraw,
            glow_alpha=self._redraw,
            icon_scale=self._redraw,
            icon_angle=self._redraw,
            accent_color=self._redraw,
        )

    def set_kind(self, kind):
        if self.kind != kind:
            self.kind = kind
            self._redraw()

    def _redraw(self, *args):
        self.canvas.clear()
        if self.width <= 2 or self.height <= 2:
            return

        textures = _SearchCategoryIcon._cache.get(self.kind, _SearchCategoryIcon._cache.get("song"))
        if not textures:
            return

        is_light = settings_manager.theme == "light"
        dark_tex, light_tex, mask_tex = textures
        metal_tex = light_tex if is_light else dark_tex

        icx, icy = self.center
        ico_s = round(min(self.width, self.height) * 0.78)
        r, g, b, _ = self.accent_color
        ga = float(self.glow_alpha)

        with self.canvas:
            PushMatrix()
            Rotate(angle=float(self.icon_angle), origin=(icx, icy))
            Scale(x=float(self.icon_scale), y=float(self.icon_scale), origin=(icx, icy))

            Color(0, 0, 0, 0.26 if is_light else 0.65)
            Rectangle(
                texture=mask_tex,
                pos=(round(icx - ico_s * 0.5), round(icy - ico_s * 0.5 - dp(1.2))),
                size=(ico_s, ico_s),
            )

            if ga > 0.01:
                halo_s = round(ico_s * 1.14)
                Color(r, g, b, 0.45 * ga)
                Rectangle(
                    texture=mask_tex,
                    pos=(round(icx - halo_s * 0.5), round(icy - halo_s * 0.5)),
                    size=(halo_s, halo_s),
                )

            Color(1, 1, 1, 1)
            Rectangle(
                texture=metal_tex,
                pos=(round(icx - ico_s * 0.5), round(icy - ico_s * 0.5)),
                size=(ico_s, ico_s),
            )

            if ga > 0.01:
                Color(r, g, b, 0.55 * ga)
                Rectangle(
                    texture=mask_tex,
                    pos=(round(icx - ico_s * 0.5), round(icy - ico_s * 0.5)),
                    size=(ico_s, ico_s),
                )

            PopMatrix()


class StudioSearchTabKey(ButtonBehavior, Widget):
    """Аппаратная вкладка категории поиска (Песни / Аккорды / Термины) в верхней нише консоли."""

    label_text = StringProperty("")
    is_active = BooleanProperty(False)
    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.88, 0.28, 1.0])

    def __init__(self, tab_id, on_select=None, **kwargs):
        super().__init__(**kwargs)
        self.tab_id = tab_id
        self.on_select = on_select
        self.size_hint = (1, 1)

        self.bind(
            pos=self._redraw,
            size=self._redraw,
            label_text=self._redraw,
            is_active=self._redraw,
            is_pressed=self._redraw,
            accent_color=self._redraw,
        )
        self.update_theme_colors()

    def update_theme_colors(self):
        self.accent_color = _HardwareTextures.get_glow(settings_manager.theme)
        self._redraw()

    def on_press(self):
        Clock.unschedule(self._reset_press)
        self.is_pressed = True

    def on_release(self):
        Clock.schedule_once(self._reset_press, 0.14)
        if self.on_select:
            self.on_select(self.tab_id)

    def _reset_press(self, dt):
        self.is_pressed = False

    def _redraw(self, *args):
        self.canvas.clear()
        if self.width <= 4 or self.height <= 4:
            return

        is_light = settings_manager.theme == "light"
        c = list(self.accent_color)
        r, g, b = float(c[0]), float(c[1]), float(c[2])

        kx, ky, kw, kh = _draw_crisp_hardware_key(
            self.canvas,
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
            lit_rim=self.is_active,
        )

        with self.canvas:
            if self.is_active:
                txt_col = (
                    (0.06, 0.48, 0.24, 1.0)
                    if is_light
                    else (min(1.0, r + 0.28), min(1.0, g + 0.28), min(1.0, b + 0.28), 1.0)
                )
            else:
                txt_col = (0.28, 0.34, 0.31, 0.85) if is_light else (0.76, 0.80, 0.84, 0.78)

            lbl = CoreLabel(text=self.label_text, font_size=sp(12.5), bold=self.is_active, color=txt_col)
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


class StudioSearchHeaderBlock(FloatLayout):
    """Единый двухъярусный рэковый блок экрана поиска с векторными рамками ниш и 4 винтами."""

    _bg_dark_tex = None
    _bg_green_tex = None
    _bg_light_tex = None

    def __init__(self, on_search=None, on_clear=None, on_tab_select=None, **kwargs):
        super().__init__(**kwargs)
        self.on_search = on_search
        self.on_clear = on_clear
        self.on_tab_select = on_tab_select
        self.current_query = ""
        self.active_tab = "songs"
        self.counts = {"songs": 0, "chords": 0, "terms": 0}
        self.size_hint = (1, None)
        self.height = dp(98)

        if StudioSearchHeaderBlock._bg_dark_tex is None:
            StudioSearchHeaderBlock._bg_dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(search_assets.HEADER_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioSearchHeaderBlock._bg_green_tex = CoreImage(
                io.BytesIO(base64.b64decode(search_assets.HEADER_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioSearchHeaderBlock._bg_light_tex = CoreImage(
                io.BytesIO(base64.b64decode(search_assets.HEADER_LIGHT_B64)), ext="png", mipmap=True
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

        # Верхний ярус: 3 аппаратные вкладки (Песни / Аккорды / Термины)
        self.tabs_box = MDBoxLayout(
            orientation="horizontal",
            size_hint=(None, None),
            padding=[dp(4), dp(3.0), dp(4), dp(4.0)],
            spacing=dp(4),
        )
        self.tab_buttons = {}
        for tid in ("songs", "chords", "terms"):
            btn = StudioSearchTabKey(tab_id=tid, on_select=self._on_tab_clicked)
            self.tab_buttons[tid] = btn
            self.tabs_box.add_widget(btn)
        self.add_widget(self.tabs_box)

        # Нижний ярус: поле ввода + очистка + кнопка «Найти»
        self.search_box = MDBoxLayout(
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

        self.search_btn = StudioFindButton(
            text=get_text("find", "Найти"),
            on_release=self._on_search_pressed,
        )

        self.search_box.add_widget(self.search_field)
        self.search_box.add_widget(self.clear_wrapper)
        self.search_box.add_widget(self.search_btn)
        self.add_widget(self.search_box)

        self.bind(pos=self._sync_layout, size=self._sync_layout)
        self.update_language()
        self.update_theme_colors()

    def _on_tab_clicked(self, tab_id):
        self.set_active_tab(tab_id)
        if self.on_tab_select:
            self.on_tab_select(tab_id)

    def set_active_tab(self, tab_id):
        self.active_tab = tab_id
        for tid, btn in self.tab_buttons.items():
            btn.is_active = (tid == tab_id)

    def set_counts(self, songs_cnt, chords_cnt, terms_cnt):
        self.counts = {"songs": songs_cnt, "chords": chords_cnt, "terms": terms_cnt}
        self._refresh_tab_labels()

    def _refresh_tab_labels(self):
        titles = {
            "songs": get_text("songs", "Песни"),
            "chords": get_text("chords", "Аккорды"),
            "terms": get_text("terms", "Термины"),
        }
        has_query = bool(self.current_query.strip())
        for tid, btn in self.tab_buttons.items():
            cnt = self.counts.get(tid, 0)
            btn.label_text = f"{titles[tid]} ({cnt})" if (has_query or cnt > 0) else titles[tid]

    def _center_text_vertically(self, *args):
        pad_y = max(0.0, (self.search_field.height - self.search_field.line_height) * 0.5)
        self.search_field.padding = [dp(2), pad_y, dp(2), pad_y]

    def _sync_layout(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size

        # Единая геометрия 960x206: стойки по 54px (x = 54..906, ширина 852), высота ниши = 74/206
        bay_x = self.x + self.width * (54.0 / 960.0)
        bay_w = self.width * (852.0 / 960.0)
        bay_h = self.height * (74.0 / 206.0)

        top_y = self.y + self.height * (110.0 / 206.0)
        self.tabs_box.pos = (bay_x, top_y)
        self.tabs_box.size = (max(dp(40), bay_w), max(dp(20), bay_h))

        bot_y = self.y + self.height * (22.0 / 206.0)
        self.search_box.pos = (bay_x, bot_y)
        self.search_box.size = (max(dp(40), bay_w), max(dp(20), bay_h))

        draw_songs_bay_rim(
            self._rim_group,
            [
                (bay_x, top_y, bay_w, bay_h, dp(8)),
                (bay_x, bot_y, bay_w, bay_h, dp(8)),
            ],
            settings_manager.theme,
        )
        draw_songs_screws(self._screws_group, self.x, self.y, self.width, self.height, settings_manager.theme)
        self._center_text_vertically()

    def update_language(self):
        self.search_field.hint_text = get_text("what_to_search", "Что будем искать?")
        self.search_btn.text = get_text("find", "Найти")
        self._refresh_tab_labels()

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
        for btn in self.tab_buttons.values():
            btn.update_theme_colors()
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
        self.counts = {"songs": 0, "chords": 0, "terms": 0}
        self._refresh_tab_labels()
        if self.on_clear:
            self.on_clear()
        self.search_field.focus = False

    def set_text(self, text):
        self.search_field.text = text or ""
        self._on_text_change(None, self.search_field.text)

    def clear(self):
        self.search_field.text = ""
        self.clear_wrapper.opacity = 0
        self.clear_wrapper.disabled = True
        self.current_query = ""
        self.counts = {"songs": 0, "chords": 0, "terms": 0}
        self._refresh_tab_labels()


class StudioSearchResultCard(_BaseStudioRackCard):
    """Студийная металлическая карточка результата поиска (песня / аккорд / термин)."""

    CARD_HEIGHT = dp(54)
    _panel_dark_tex = None
    _panel_green_tex = None
    _panel_light_tex = None

    def __init__(
        self,
        title="",
        result_type="song",
        subtitle="",
        song_id=None,
        chord_name=None,
        term_id=None,
        on_click=None,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.title = title
        self.result_type = result_type
        self.subtitle = subtitle
        self.song_id = song_id
        self.chord_name = chord_name
        self.term_id = term_id
        self.on_click_callback = on_click
        self.size_hint = (1, None)
        self.height = self.CARD_HEIGHT

        if StudioSearchResultCard._panel_dark_tex is None:
            StudioSearchResultCard._panel_dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(search_assets.CARD_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioSearchResultCard._panel_green_tex = CoreImage(
                io.BytesIO(base64.b64decode(search_assets.CARD_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioSearchResultCard._panel_light_tex = CoreImage(
                io.BytesIO(base64.b64decode(search_assets.CARD_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        self.icon = _SearchCategoryIcon(kind=result_type)
        self.icon.size_hint = (None, None)

        self.single_label = MDLabel(
            font_size=sp(15.5),
            theme_text_color="Custom",
            bold=True,
            valign="middle",
            halign="center",
            shorten=True,
            shorten_from="right",
            size_hint=(None, None),
        )
        self.artist_label = MDLabel(
            font_size=sp(14.5),
            size_hint=(None, None),
            theme_text_color="Custom",
            bold=True,
            valign="middle",
            halign="center",
            shorten=True,
            shorten_from="right",
        )
        self.title_label = MDLabel(
            font_size=sp(12),
            size_hint=(None, None),
            theme_text_color="Custom",
            valign="middle",
            halign="center",
            shorten=True,
            shorten_from="right",
        )
        self.count_box = SongsCountLedBox(base_height_dp=28)
        self.count_box.pos_hint = {}
        self.arrow = MDLabel(
            text="›",
            font_size=sp(22),
            size_hint=(None, None),
            halign="center",
            valign="middle",
            theme_text_color="Custom",
        )

        self.add_widget(self.icon)
        self.add_widget(self.single_label)
        self.add_widget(self.artist_label)
        self.add_widget(self.title_label)
        self.add_widget(self.count_box)
        self.add_widget(self.arrow)

        self.update_data(title, result_type, subtitle, song_id, chord_name, term_id, on_click)

        self.bind(
            pos=self._redraw_frame,
            size=self._redraw_frame,
            opacity=self._redraw_frame,
            press_glow=self._redraw_frame,
            card_scale=self._redraw_frame,
            accent_color=self._redraw_frame,
        )
        self.update_theme_colors()

    def do_layout(self, *args):
        self._sync_children()

    def _sync_children(self):
        if self.height <= 4 or self.opacity < 0.1:
            self.icon.opacity = 0
            self.single_label.opacity = 0
            self.artist_label.opacity = 0
            self.title_label.opacity = 0
            self.arrow.opacity = 0
            return

        self.icon.opacity = 1
        self.arrow.opacity = 1

        pad_x = dp(24)
        pad_y = dp(4)
        gap = dp(6)
        inner_h = max(dp(10), self.height - pad_y * 2)
        cy = self.y + self.height * 0.5

        icon_w = dp(36)
        self.icon.size = (icon_w, inner_h)
        self.icon.pos = (self.x + pad_x, self.y + pad_y)

        arrow_w = dp(18)
        self.arrow.size = (arrow_w, inner_h)
        self.arrow.text_size = (arrow_w, inner_h)
        self.arrow.pos = (self.right - pad_x - arrow_w, self.y + pad_y)

        cnt_w = self.count_box.width if self.count_box.opacity > 0.1 else 0
        if cnt_w > 0:
            self.count_box.pos = (self.arrow.x - gap - cnt_w, cy - self.count_box.height * 0.5)

        text_x = self.icon.right + gap
        right_bound = (self.count_box.x - gap) if cnt_w > 0 else (self.arrow.x - gap)
        text_w = max(dp(20), right_bound - text_x)

        if self.result_type == "song":
            self.single_label.opacity = 0
            self.artist_label.opacity = 1
            self.title_label.opacity = 1
            art_h = dp(20)
            tit_h = dp(17)
            total_text_h = art_h + dp(1) + tit_h
            start_y = cy - total_text_h * 0.5
            self.title_label.size = (text_w, tit_h)
            self.title_label.text_size = (text_w, tit_h)
            self.title_label.pos = (text_x, start_y)
            self.artist_label.size = (text_w, art_h)
            self.artist_label.text_size = (text_w, art_h)
            self.artist_label.pos = (text_x, start_y + tit_h + dp(1))
        else:
            self.single_label.opacity = 1
            self.artist_label.opacity = 0
            self.title_label.opacity = 0
            self.single_label.size = (text_w, inner_h)
            self.single_label.text_size = (text_w, inner_h)
            self.single_label.pos = (text_x, self.y + pad_y)

    def _fire_click(self):
        if self.on_click_callback:
            self.on_click_callback(self.result_type, self.chord_name, self.song_id, self.term_id)

    def update_data(
        self,
        title,
        result_type="song",
        subtitle="",
        song_id=None,
        chord_name=None,
        term_id=None,
        on_click=None,
        tabs_count=1,
    ):
        self.title = title
        self.subtitle = subtitle
        self.song_id = song_id
        self.chord_name = chord_name
        self.term_id = term_id
        if on_click:
            self.on_click_callback = on_click

        if self.result_type != result_type:
            self.result_type = result_type
            self.icon.set_kind(result_type)

        if result_type == "song":
            self.artist_label.text = title
            self.title_label.text = subtitle
            self.count_box.text = str(tabs_count) if tabs_count and tabs_count > 1 else ""
        else:
            self.single_label.text = title
            self.count_box.text = ""

        self._sync_children()
        self.update_theme_colors()

    def update_theme_colors(self):
        pal = self._get_theme_palette(settings_manager.theme)
        self.accent_color = pal["accent"]
        self.icon.accent_color = pal["accent"]
        self.count_box.led_color = pal["led"]
        self.single_label.text_color = pal["primary"]
        self.artist_label.text_color = pal["primary"]
        self.title_label.text_color = pal["secondary"]
        self.arrow.text_color = pal["accent"]
        self._redraw_frame()

    def _redraw_frame(self, *args):
        self._sync_children()
        theme_id = settings_manager.theme
        if theme_id == "light":
            tex = self._panel_light_tex
        elif theme_id == "green":
            tex = self._panel_green_tex
        else:
            tex = self._panel_dark_tex
        self._draw_rack_textures(tex, search_assets.CARD_META)