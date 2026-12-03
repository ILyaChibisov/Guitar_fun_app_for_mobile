# admin_stats_utils/stats_widget.py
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
from kivy.uix.carousel import Carousel
from kivy.uix.widget import Widget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel

from settings_utils.settings_widget import get_settings_palette
from songs_alfa_utils.menu_widget import AlfaArrowPad, _draw_crisp_hardware_key
from state.settings_state import settings_state as settings_manager

try:
    from data.admin_stats import stats_assets
except ImportError:
    from admin_stats_utils.stats_generator import save_stats_assets
    save_stats_assets()
    from data.admin_stats import stats_assets


def _format_int(val):
    """Форматирует целое число с пробелами по разрядам: 48520 -> '48 520'."""
    try:
        return f"{int(val):,}".replace(",", " ")
    except (TypeError, ValueError):
        return "0"


def _format_ratio_pair(artists_val, songs_val):
    """Компактная пара 'группы / песни', чтобы влезало до 10 млн."""
    try:
        a = int(artists_val)
    except (TypeError, ValueError):
        a = 0
    try:
        s = int(songs_val)
    except (TypeError, ValueError):
        s = 0
    return f"{a} / {s}"


def _make_single_line_label(**kwargs):
    """Создаёт MDLabel, который гарантированно не переносит слова на вторую строку."""
    kwargs.setdefault("shorten", True)
    kwargs.setdefault("shorten_from", "right")
    kwargs.setdefault("max_lines", 1)
    kwargs.setdefault("theme_text_color", "Custom")
    lbl = MDLabel(**kwargs)
    lbl.bind(size=lambda w, s: setattr(w, "text_size", (s[0], None)))
    return lbl


class StatsCategoryKey(ButtonBehavior, Widget):
    """Однострочная аппаратная клавиша выбора раздела статистики ('Песни', 'Аккорды', 'Термины', 'Пользователи')."""

    cat_id = StringProperty("songs")
    title_text = StringProperty("")
    is_active = BooleanProperty(False)
    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.92, 0.40, 1.0])

    def __init__(self, cat_id, title_text, is_active=False, on_select=None, **kwargs):
        super().__init__(**kwargs)
        self.cat_id = cat_id
        self.title_text = title_text
        self.is_active = is_active
        self.on_select = on_select
        self.size_hint = (1, 1)

        self.bind(
            pos=self._redraw,
            size=self._redraw,
            is_active=self._redraw,
            is_pressed=self._redraw,
            title_text=self._redraw,
            accent_color=self._redraw,
        )
        self.update_theme_colors()

    def on_press(self):
        Clock.unschedule(self._reset_press)
        self.is_pressed = True

    def on_release(self):
        Clock.schedule_once(self._reset_press, 0.14)
        if self.on_select:
            self.on_select(self.cat_id)

    def _reset_press(self, dt):
        self.is_pressed = False

    def update_theme_colors(self):
        pal = get_settings_palette(settings_manager.theme)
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
            radius=dp(10),
            is_light=is_light,
            pressed=self.is_pressed,
            r=r,
            g=g,
            b=b,
            lit_rim=self.is_active,
        )

        if self.is_active:
            t_col = (
                (0.06, 0.48, 0.24, 1.0)
                if is_light
                else (min(1.0, r + 0.26), min(1.0, g + 0.26), min(1.0, b + 0.26), 1.0)
            )
        else:
            t_col = (0.24, 0.30, 0.27, 0.88) if is_light else (0.82, 0.86, 0.90, 0.85)

        max_w = max(dp(20), kw - dp(10))
        fs = sp(12.5)
        lbl = CoreLabel(text=self.title_text, font_size=fs, bold=True, color=t_col)
        lbl.refresh()
        while lbl.texture and lbl.texture.width > max_w and fs > sp(9.0):
            fs -= sp(0.5)
            lbl = CoreLabel(text=self.title_text, font_size=fs, bold=True, color=t_col)
            lbl.refresh()

        with self.canvas:
            tex = lbl.texture
            if tex:
                Color(1, 1, 1, 1)
                Rectangle(
                    texture=tex,
                    pos=(round(kx + kw * 0.5 - tex.width * 0.5), round(ky + kh * 0.5 - tex.height * 0.5)),
                    size=tex.size,
                )


class StatsCategorySelectorBar(MDBoxLayout):
    """Верхний селектор разделов статистики с пагинацией < [Песни | Аккорды] >."""

    PER_PAGE = 2
    CATEGORIES = [
        ("songs", "Песни"),
        ("chords", "Аккорды"),
        ("terms", "Термины"),
        ("users", "Пользователи"),
    ]

    def __init__(self, active_category="songs", on_select=None, **kwargs):
        super().__init__(**kwargs)
        self.active_category = active_category
        self.on_select = on_select

        self.orientation = "horizontal"
        self.size_hint = (1, None)
        self.height = dp(52)
        self.padding = [dp(6), dp(5), dp(6), dp(5)]
        self.spacing = dp(4)

        with self.canvas.before:
            self._bg_col = Color(0.08, 0.10, 0.11, 0.96)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(14)])
        with self.canvas.after:
            self._line_col = Color(0.2, 0.8, 0.4, 0.4)
            self._line = Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, dp(14)),
                width=dp(1.1),
            )
        self.bind(pos=self._sync_bg, size=self._sync_bg)

        self.left_btn = AlfaArrowPad(direction="left", on_release=lambda: self._step(-1))
        self.left_btn.width = dp(30)

        self.carousel = Carousel(direction="right", loop=True, size_hint=(1, 1), anim_move_duration=0.20)

        self.right_btn = AlfaArrowPad(direction="right", on_release=lambda: self._step(1))
        self.right_btn.width = dp(30)

        self.add_widget(self.left_btn)
        self.add_widget(self.carousel)
        self.add_widget(self.right_btn)

        self.cat_keys = {}
        self.slides = []
        self._build_pages()
        self.update_theme_colors()

    def _sync_bg(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._line.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(14))

    def _build_pages(self):
        self.carousel.clear_widgets()
        self.cat_keys = {}
        self.slides = []

        chunks = [self.CATEGORIES[i:i + self.PER_PAGE] for i in range(0, len(self.CATEGORIES), self.PER_PAGE)]
        for idx, chunk in enumerate(chunks):
            row = MDBoxLayout(orientation="horizontal", size_hint=(1, 1), spacing=dp(6), padding=[dp(2), 0, dp(2), 0])
            for cat_id, title in chunk:
                key = StatsCategoryKey(
                    cat_id=cat_id,
                    title_text=title,
                    is_active=(cat_id == self.active_category),
                    on_select=self._handle_select,
                )
                self.cat_keys[cat_id] = key
                row.add_widget(key)
            self.carousel.add_widget(row)
            self.slides.append((idx, row))

    def _handle_select(self, cat_id):
        self.active_category = cat_id
        for cid, key in self.cat_keys.items():
            key.is_active = (cid == cat_id)
        if self.on_select:
            self.on_select(cat_id)

    def _step(self, direction):
        if len(self.slides) <= 1:
            return
        if direction > 0:
            self.carousel.load_next(mode="next")
        else:
            self.carousel.load_previous()

    def update_theme_colors(self):
        pal = get_settings_palette(settings_manager.theme)
        r, g, b, _ = pal["accent"]
        self._bg_col.rgba = pal["well_bg"]
        self._line_col.rgba = (r, g, b, 0.35 if settings_manager.theme != "light" else 0.45)
        self.left_btn.update_theme_colors()
        self.right_btn.update_theme_colors()
        for key in self.cat_keys.values():
            key.update_theme_colors()


class StatsStudioConsole(MDBoxLayout):
    """Единая студийная рэковая консоль статистики с симметричными полями ниши."""

    _dark_tex = None
    _green_tex = None
    _light_tex = None

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.padding = [dp(28), dp(20), dp(28), dp(20)]
        self.spacing = dp(10)

        if StatsStudioConsole._dark_tex is None:
            StatsStudioConsole._dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(stats_assets.PANEL_DARK_B64)), ext="png"
            ).texture
            StatsStudioConsole._green_tex = CoreImage(
                io.BytesIO(base64.b64decode(stats_assets.PANEL_GREEN_B64)), ext="png"
            ).texture
            StatsStudioConsole._light_tex = CoreImage(
                io.BytesIO(base64.b64decode(stats_assets.PANEL_LIGHT_B64)), ext="png"
            ).texture

        self.bind(pos=self._redraw, size=self._redraw)
        self.update_theme_colors()

    def update_theme_colors(self):
        self._redraw()

    def _redraw(self, *args):
        self.canvas.before.clear()
        self.canvas.after.clear()
        if self.width <= 10 or self.height <= 10:
            return

        theme_id = settings_manager.theme
        pal = get_settings_palette(theme_id)
        if theme_id == "light":
            tex = self._light_tex
        elif theme_id == "green":
            tex = self._green_tex
        else:
            tex = self._dark_tex

        bx_n, by_n, bw_n, bh_n = stats_assets.STATS_PANEL_META["bay_box_norm"]
        bx = self.x + bx_n * self.width
        by = self.y + by_n * self.height
        bw = bw_n * self.width
        bh = bh_n * self.height
        br = stats_assets.STATS_PANEL_META["bay_radius_norm"] * self.height
        r, g, b, _ = pal["accent"]

        inset_x = dp(12)
        inset_y = dp(12)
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

        with self.canvas.after:
            Color(r, g, b, 0.30 if theme_id != "light" else 0.38)
            Line(rounded_rectangle=(bx, by, bw, bh, br), width=dp(1.1))


class StatsLedCounterBox(AnchorLayout):
    """Утопленный LED-дисплей для ключевого счётчика (с авто-подбором кегля подписи)."""

    value_text = StringProperty("0")
    caption_text = StringProperty("")
    accent_color = ListProperty([0.18, 0.92, 0.40, 1.0])

    _led_dark = None
    _led_light = None

    def __init__(self, caption="", initial_value=0, **kwargs):
        super().__init__(**kwargs)
        self.anchor_x = "center"
        self.anchor_y = "center"
        self.size_hint = (1, None)
        self.height = dp(68)
        self.caption_text = caption
        self.value_text = _format_int(initial_value)

        if StatsLedCounterBox._led_dark is None:
            StatsLedCounterBox._led_dark = CoreImage(
                io.BytesIO(base64.b64decode(stats_assets.LED_DARK_B64)), ext="png"
            ).texture
            StatsLedCounterBox._led_light = CoreImage(
                io.BytesIO(base64.b64decode(stats_assets.LED_LIGHT_B64)), ext="png"
            ).texture

        inner = MDBoxLayout(
            orientation="vertical",
            size_hint=(1, None),
            height=dp(48),
            padding=[dp(6), 0, dp(6), 0],
            spacing=dp(4),
        )

        self.val_lbl = _make_single_line_label(
            text=self.value_text,
            font_size=sp(20),
            bold=True,
            halign="center",
            valign="middle",
            size_hint=(1, None),
            height=dp(28),
        )
        self.cap_lbl = _make_single_line_label(
            text=self.caption_text,
            font_size=sp(10.5),
            bold=True,
            halign="center",
            valign="middle",
            size_hint=(1, None),
            height=dp(16),
        )
        self.cap_lbl.bind(width=lambda *args: self._fit_caption_font())

        inner.add_widget(self.val_lbl)
        inner.add_widget(self.cap_lbl)
        self.add_widget(inner)

        self.bind(pos=self._redraw, size=self._redraw, accent_color=self._redraw)
        self.update_theme_colors()

    def _fit_caption_font(self):
        if not self.cap_lbl or self.cap_lbl.width <= 12:
            return
        max_w = self.cap_lbl.width - dp(4)
        fs = sp(10.5)
        lbl = CoreLabel(text=self.caption_text, font_size=fs, bold=True)
        lbl.refresh()
        while lbl.texture and lbl.texture.width > max_w and fs > sp(7.5):
            fs -= sp(0.5)
            lbl = CoreLabel(text=self.caption_text, font_size=fs, bold=True)
            lbl.refresh()
        self.cap_lbl.font_size = fs

    def set_data(self, caption, val):
        self.caption_text = caption
        self.cap_lbl.text = caption
        self._fit_caption_font()
        self.value_text = _format_int(val)
        self.val_lbl.text = self.value_text

    def set_value(self, val):
        self.value_text = _format_int(val)
        self.val_lbl.text = self.value_text

    def update_theme_colors(self):
        pal = get_settings_palette(settings_manager.theme)
        self.accent_color = pal["accent"]
        r, g, b, _ = pal["accent"]
        self.val_lbl.text_color = [min(1.0, r + 0.22), min(1.0, g + 0.22), min(1.0, b + 0.22), 1.0]
        self.cap_lbl.text_color = [0.76, 0.84, 0.80, 0.88]
        self._redraw()

    def _redraw(self, *args):
        self.canvas.before.clear()
        self.canvas.after.clear()
        if self.width <= 4 or self.height <= 4:
            return

        is_light = settings_manager.theme == "light"
        tex = self._led_light if is_light else self._led_dark
        r, g, b, _ = self.accent_color

        with self.canvas.before:
            Color(1, 1, 1, 1)
            Rectangle(texture=tex, pos=self.pos, size=self.size)

        with self.canvas.after:
            Color(r, g, b, 0.50 if is_light else 0.42)
            Line(
                rounded_rectangle=(self.x + dp(2), self.y + dp(2), self.width - dp(4), self.height - dp(4), dp(10)),
                width=dp(1.1),
            )


class StatsTabKey(ButtonBehavior, Widget):
    """Аппаратная клавиша выбора набора / типа аккорда: сверху название, снизу значение."""

    tab_id = StringProperty("ru")
    title_text = StringProperty("")
    sub_text = StringProperty("0")
    is_active = BooleanProperty(False)
    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.92, 0.40, 1.0])

    def __init__(self, tab_id, title_text, sub_text="0", is_active=False, on_select=None, **kwargs):
        super().__init__(**kwargs)
        self.tab_id = tab_id
        self.title_text = title_text
        self.sub_text = sub_text
        self.is_active = is_active
        self.on_select = on_select
        self.size_hint = (1, 1)

        self.bind(
            pos=self._redraw,
            size=self._redraw,
            is_active=self._redraw,
            is_pressed=self._redraw,
            title_text=self._redraw,
            sub_text=self._redraw,
            accent_color=self._redraw,
        )
        self.update_theme_colors()

    def on_press(self):
        Clock.unschedule(self._reset_press)
        self.is_pressed = True

    def on_release(self):
        Clock.schedule_once(self._reset_press, 0.14)
        if self.on_select:
            self.on_select(self.tab_id)

    def _reset_press(self, dt):
        self.is_pressed = False

    def set_sub_text(self, text):
        self.sub_text = str(text)

    def update_theme_colors(self):
        pal = get_settings_palette(settings_manager.theme)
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
            radius=dp(11),
            is_light=is_light,
            pressed=self.is_pressed,
            r=r,
            g=g,
            b=b,
            lit_rim=self.is_active,
        )

        if self.is_active:
            t_col = (
                (0.06, 0.48, 0.24, 1.0)
                if is_light
                else (min(1.0, r + 0.26), min(1.0, g + 0.26), min(1.0, b + 0.26), 1.0)
            )
            s_col = (0.12, 0.36, 0.22, 0.95) if is_light else (0.94, 0.98, 0.96, 0.95)
        else:
            t_col = (0.24, 0.30, 0.27, 0.88) if is_light else (0.82, 0.86, 0.90, 0.85)
            s_col = (0.38, 0.44, 0.41, 0.80) if is_light else (0.64, 0.70, 0.75, 0.82)

        max_text_w = max(dp(20), kw - dp(10))

        top_fs = sp(13)
        lbl_top = CoreLabel(text=self.title_text, font_size=top_fs, bold=True, color=t_col)
        lbl_top.refresh()
        while lbl_top.texture and lbl_top.texture.width > max_text_w and top_fs > sp(9.0):
            top_fs -= sp(0.5)
            lbl_top = CoreLabel(text=self.title_text, font_size=top_fs, bold=True, color=t_col)
            lbl_top.refresh()

        bot_fs = sp(11.5)
        lbl_bot = CoreLabel(text=self.sub_text, font_size=bot_fs, bold=self.is_active, color=s_col)
        lbl_bot.refresh()
        while lbl_bot.texture and lbl_bot.texture.width > max_text_w and bot_fs > sp(8.0):
            bot_fs -= sp(0.5)
            lbl_bot = CoreLabel(text=self.sub_text, font_size=bot_fs, bold=self.is_active, color=s_col)
            lbl_bot.refresh()

        with self.canvas:
            t1 = lbl_top.texture
            if t1:
                Color(1, 1, 1, 1)
                Rectangle(
                    texture=t1,
                    pos=(round(kx + kw * 0.5 - t1.width * 0.5), round(ky + kh * 0.65 - t1.height * 0.5)),
                    size=t1.size,
                )

            t2 = lbl_bot.texture
            if t2:
                Color(1, 1, 1, 1)
                Rectangle(
                    texture=t2,
                    pos=(round(kx + kw * 0.5 - t2.width * 0.5), round(ky + kh * 0.27 - t2.height * 0.5)),
                    size=t2.size,
                )


class StatsTabPaginatedWell(MDBoxLayout):
    """Пагинация наборов или типов аккордов < [2 широкие клавиши] >."""

    PER_PAGE = 2

    def __init__(self, on_select=None, **kwargs):
        super().__init__(**kwargs)
        self.on_select = on_select
        self.active_tab = None
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.height = dp(86)
        self.spacing = dp(4)

        info_row = MDBoxLayout(orientation="horizontal", size_hint=(1, None), height=dp(16), padding=[dp(4), 0, dp(4), 0])
        self.caption_lbl = _make_single_line_label(
            text="Наборы",
            font_size=sp(11.5),
            bold=True,
            halign="left",
            valign="middle",
            size_hint=(1, 1),
        )
        self.page_lbl = _make_single_line_label(
            text="1 / 1",
            font_size=sp(11),
            bold=True,
            halign="right",
            valign="middle",
            size_hint=(None, 1),
            width=dp(56),
        )
        info_row.add_widget(self.caption_lbl)
        info_row.add_widget(self.page_lbl)
        self.add_widget(info_row)

        self.well = MDBoxLayout(
            orientation="horizontal",
            size_hint=(1, None),
            height=dp(66),
            padding=[dp(5), dp(5), dp(5), dp(5)],
            spacing=dp(4),
        )
        with self.well.canvas.before:
            self._well_bg = Color(0.06, 0.08, 0.09, 0.95)
            self._well_rect = RoundedRectangle(pos=self.well.pos, size=self.well.size, radius=[dp(12)])
        with self.well.canvas.after:
            self._well_line_col = Color(0.3, 0.3, 0.3, 0.5)
            self._well_line = Line(
                rounded_rectangle=(self.well.x, self.well.y, self.well.width, self.well.height, dp(12)),
                width=dp(1.1),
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

        self.tab_keys = {}
        self.slides = []
        self.update_theme_colors()

    def _sync_well(self, *args):
        self._well_rect.pos = self.well.pos
        self._well_rect.size = self.well.size
        self._well_line.rounded_rectangle = (self.well.x, self.well.y, self.well.width, self.well.height, dp(12))

    def set_tabs(self, caption_title, tab_items, active_tab=None):
        """tab_items: список кортежей (tab_id, title_text, sub_text)"""
        self.caption_lbl.text = caption_title
        self.active_tab = active_tab
        self.carousel.clear_widgets()
        self.tab_keys = {}
        self.slides = []

        if not tab_items:
            empty_box = AnchorLayout(anchor_x="center", anchor_y="center", size_hint=(1, 1))
            empty_lbl = _make_single_line_label(
                text="Нет данных",
                font_size=sp(12),
                halign="center",
                valign="middle",
                size_hint=(1, 1),
            )
            empty_lbl.text_color = get_settings_palette(settings_manager.theme)["text_secondary"]
            empty_box.add_widget(empty_lbl)
            self.carousel.add_widget(empty_box)
            self.slides.append((0, empty_box))
            self.page_lbl.text = "0 / 0"
            return

        chunks = [tab_items[i:i + self.PER_PAGE] for i in range(0, len(tab_items), self.PER_PAGE)]

        for page_idx, chunk in enumerate(chunks):
            page_row = MDBoxLayout(
                orientation="horizontal",
                size_hint=(1, 1),
                spacing=dp(6),
                padding=[dp(2), dp(2), dp(2), dp(2)],
            )
            for tab_id, title, sub_text in chunk:
                key = StatsTabKey(
                    tab_id=tab_id,
                    title_text=title,
                    sub_text=sub_text,
                    is_active=(tab_id == self.active_tab),
                    on_select=self._handle_select,
                )
                self.tab_keys[tab_id] = key
                page_row.add_widget(key)

            for _ in range(self.PER_PAGE - len(chunk)):
                page_row.add_widget(Widget(size_hint=(1, 1)))

            self.carousel.add_widget(page_row)
            self.slides.append((page_idx, page_row))

        self.page_lbl.text = f"1 / {len(chunks)}"

    def _handle_select(self, tab_id):
        self.set_active_tab(tab_id)
        if self.on_select:
            self.on_select(tab_id)

    def set_active_tab(self, tab_id):
        self.active_tab = tab_id
        for tid, key in self.tab_keys.items():
            key.is_active = (tid == tab_id)

    def _step(self, direction):
        if len(self.slides) <= 1:
            return
        if direction > 0:
            self.carousel.load_next(mode="next")
        else:
            self.carousel.load_previous()

    def _on_slide_changed(self, instance, slide):
        total = len(self.slides)
        if total == 0:
            return
        for idx, slide_w in self.slides:
            if slide_w is slide:
                self.page_lbl.text = f"{idx + 1} / {total}"
                break

    def update_theme_colors(self):
        pal = get_settings_palette(settings_manager.theme)
        self.caption_lbl.text_color = pal["text_primary"]
        self.page_lbl.text_color = pal["text_secondary"]
        self._well_bg.rgba = pal["well_bg"]
        self._well_line_col.rgba = pal["well_line"]
        self.left_btn.update_theme_colors()
        self.right_btn.update_theme_colors()
        for key in self.tab_keys.values():
            key.update_theme_colors()


class LetterStatCell(Widget):
    """Карточка буквы/символа/аккорда в едином стиле с клавишами наборов: сверху заголовок, снизу значение."""

    title_text = StringProperty("")
    sub_text = StringProperty("0")
    is_lit = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.92, 0.40, 1.0])

    def __init__(self, title_text, sub_text, is_lit=False, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (1, 1)
        self.title_text = str(title_text)
        self.sub_text = str(sub_text)
        self.is_lit = bool(is_lit)

        self.bind(
            pos=self._redraw,
            size=self._redraw,
            title_text=self._redraw,
            sub_text=self._redraw,
            is_lit=self._redraw,
            accent_color=self._redraw,
        )
        self.update_theme_colors()

    def update_theme_colors(self):
        pal = get_settings_palette(settings_manager.theme)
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
            radius=dp(11),
            is_light=is_light,
            pressed=False,
            r=r,
            g=g,
            b=b,
            lit_rim=self.is_lit,
        )

        if self.is_lit:
            t_col = (
                (0.06, 0.48, 0.24, 1.0)
                if is_light
                else (min(1.0, r + 0.26), min(1.0, g + 0.26), min(1.0, b + 0.26), 1.0)
            )
            s_col = (0.12, 0.36, 0.22, 0.95) if is_light else (0.94, 0.98, 0.96, 0.95)
        else:
            t_col = (0.24, 0.30, 0.27, 0.88) if is_light else (0.82, 0.86, 0.90, 0.85)
            s_col = (0.38, 0.44, 0.41, 0.80) if is_light else (0.64, 0.70, 0.75, 0.82)

        max_text_w = max(dp(20), kw - dp(10))

        top_fs = sp(13.5)
        lbl_top = CoreLabel(text=self.title_text, font_size=top_fs, bold=True, color=t_col)
        lbl_top.refresh()
        while lbl_top.texture and lbl_top.texture.width > max_text_w and top_fs > sp(9.0):
            top_fs -= sp(0.5)
            lbl_top = CoreLabel(text=self.title_text, font_size=top_fs, bold=True, color=t_col)
            lbl_top.refresh()

        bot_fs = sp(11.5)
        lbl_bot = CoreLabel(text=self.sub_text, font_size=bot_fs, bold=self.is_lit, color=s_col)
        lbl_bot.refresh()
        while lbl_bot.texture and lbl_bot.texture.width > max_text_w and bot_fs > sp(8.0):
            bot_fs -= sp(0.5)
            lbl_bot = CoreLabel(text=self.sub_text, font_size=bot_fs, bold=self.is_lit, color=s_col)
            lbl_bot.refresh()

        with self.canvas:
            t1 = lbl_top.texture
            if t1:
                Color(1, 1, 1, 1)
                Rectangle(
                    texture=t1,
                    pos=(round(kx + kw * 0.5 - t1.width * 0.5), round(ky + kh * 0.65 - t1.height * 0.5)),
                    size=t1.size,
                )

            t2 = lbl_bot.texture
            if t2:
                Color(1, 1, 1, 1)
                Rectangle(
                    texture=t2,
                    pos=(round(kx + kw * 0.5 - t2.width * 0.5), round(ky + kh * 0.27 - t2.height * 0.5)),
                    size=t2.size,
                )


class LetterPaginatedWell(MDBoxLayout):
    """Утопленный колодец с пагинацией < [2 широкие карточки в 1 ряд] >."""

    PER_PAGE = 2

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.height = dp(86)
        self.spacing = dp(4)

        info_row = MDBoxLayout(orientation="horizontal", size_hint=(1, None), height=dp(16), padding=[dp(4), 0, dp(4), 0])
        self.group_lbl = _make_single_line_label(
            text="А–Я",
            font_size=sp(11.5),
            bold=True,
            halign="left",
            valign="middle",
            size_hint=(1, 1),
        )
        self.page_lbl = _make_single_line_label(
            text="1 / 1",
            font_size=sp(11),
            bold=True,
            halign="right",
            valign="middle",
            size_hint=(None, 1),
            width=dp(56),
        )
        info_row.add_widget(self.group_lbl)
        info_row.add_widget(self.page_lbl)
        self.add_widget(info_row)

        self.well = MDBoxLayout(
            orientation="horizontal",
            size_hint=(1, None),
            height=dp(66),
            padding=[dp(5), dp(5), dp(5), dp(5)],
            spacing=dp(4),
        )
        with self.well.canvas.before:
            self._well_bg = Color(0.06, 0.08, 0.09, 0.95)
            self._well_rect = RoundedRectangle(pos=self.well.pos, size=self.well.size, radius=[dp(12)])
        with self.well.canvas.after:
            self._well_line_col = Color(0.3, 0.3, 0.3, 0.5)
            self._well_line = Line(
                rounded_rectangle=(self.well.x, self.well.y, self.well.width, self.well.height, dp(12)),
                width=dp(1.1),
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
        self.cells = []
        self.update_theme_colors()

    def _sync_well(self, *args):
        self._well_rect.pos = self.well.pos
        self._well_rect.size = self.well.size
        self._well_line.rounded_rectangle = (self.well.x, self.well.y, self.well.width, self.well.height, dp(12))

    def set_cards(self, group_title, cards_data):
        """cards_data: список кортежей (title_text, sub_text, is_lit)"""
        self.group_lbl.text = group_title
        self.carousel.clear_widgets()
        self.slides = []
        self.cells = []

        if not cards_data:
            empty_box = AnchorLayout(anchor_x="center", anchor_y="center", size_hint=(1, 1))
            empty_lbl = _make_single_line_label(
                text="Нет записей в этой категории",
                font_size=sp(12),
                halign="center",
                valign="middle",
                size_hint=(1, 1),
            )
            pal = get_settings_palette(settings_manager.theme)
            empty_lbl.text_color = pal["text_secondary"]
            empty_box.add_widget(empty_lbl)
            self.carousel.add_widget(empty_box)
            self.slides.append((0, empty_box))
            self.page_lbl.text = "0 / 0"
            return

        chunks = [cards_data[i:i + self.PER_PAGE] for i in range(0, len(cards_data), self.PER_PAGE)]

        for page_idx, chunk in enumerate(chunks):
            page_row = MDBoxLayout(
                orientation="horizontal",
                size_hint=(1, 1),
                spacing=dp(6),
                padding=[dp(2), dp(2), dp(2), dp(2)],
            )
            for title_text, sub_text, is_lit in chunk:
                cell = LetterStatCell(
                    title_text=title_text,
                    sub_text=sub_text,
                    is_lit=is_lit,
                )
                page_row.add_widget(cell)
                self.cells.append(cell)

            for _ in range(self.PER_PAGE - len(chunk)):
                page_row.add_widget(Widget(size_hint=(1, 1)))

            self.carousel.add_widget(page_row)
            self.slides.append((page_idx, page_row))

        self.page_lbl.text = f"1 / {len(chunks)}"

    def _step(self, direction):
        if len(self.slides) <= 1:
            return
        if direction > 0:
            self.carousel.load_next(mode="next")
        else:
            self.carousel.load_previous()

    def _on_slide_changed(self, instance, slide):
        total = len(self.slides)
        if total == 0:
            return
        for idx, slide_w in self.slides:
            if slide_w is slide:
                self.page_lbl.text = f"{idx + 1} / {total}"
                break

    def update_theme_colors(self):
        pal = get_settings_palette(settings_manager.theme)
        self.group_lbl.text_color = pal["text_primary"]
        self.page_lbl.text_color = pal["text_secondary"]
        self._well_bg.rgba = pal["well_bg"]
        self._well_line_col.rgba = pal["well_line"]
        self.left_btn.update_theme_colors()
        self.right_btn.update_theme_colors()
        for cell in self.cells:
            cell.update_theme_colors()