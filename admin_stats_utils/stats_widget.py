# admin_stats_utils/stats_widget.py
import base64
import io

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.text import Label as CoreLabel
from kivy.graphics import Color, Ellipse, InstructionGroup, Line, Mesh, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, ListProperty, NumericProperty, StringProperty
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.carousel import Carousel
from kivy.uix.widget import Widget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel

from settings_utils.settings_widget import get_settings_palette
from songs_alfa_utils.menu_widget import (
    AlfaArrowPad,
    _draw_crisp_hardware_key,
    draw_songs_bay_rim,
    draw_songs_screws,
)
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
    """Компактная пара 'группы / песни'."""
    try:
        a = int(artists_val)
    except (TypeError, ValueError):
        a = 0
    try:
        s = int(songs_val)
    except (TypeError, ValueError):
        s = 0
    return f"{a} / {s}"


def _format_pct(part, total):
    """Форматирует долю в процентах от общего количества."""
    try:
        p = float(part or 0)
        t = float(total or 0)
    except (TypeError, ValueError):
        return "0%"
    if t <= 0 or p <= 0:
        return "0%"
    pct = (p / t) * 100.0
    if pct >= 100.0:
        return "100%"
    if pct >= 10.0:
        return f"{pct:.1f}".rstrip("0").rstrip(".") + "%"
    if pct >= 0.1:
        return f"{pct:.2f}".rstrip("0").rstrip(".") + "%"
    return "<0.1%"


def _make_single_line_label(**kwargs):
    """Создаёт MDLabel, который гарантированно не переносит слова на вторую строку."""
    kwargs.setdefault("shorten", True)
    kwargs.setdefault("shorten_from", "right")
    kwargs.setdefault("max_lines", 1)
    kwargs.setdefault("theme_text_color", "Custom")
    lbl = MDLabel(**kwargs)
    lbl.bind(size=lambda w, s: setattr(w, "text_size", (max(1, s[0]), None)))
    return lbl


def _fit_core_label(text, max_w, start_sp, min_sp=7.0, bold=True, color=(1, 1, 1, 1)):
    """Подбирает кегль так, чтобы текст гарантированно помещался в max_w без выхода за рамки."""
    safe_w = max(dp(12), max_w)
    fs = sp(start_sp)
    min_fs = sp(min_sp)
    lbl = CoreLabel(text=str(text), font_size=fs, bold=bold, color=color)
    lbl.refresh()
    while lbl.texture and lbl.texture.width > safe_w and fs > min_fs:
        fs -= sp(0.5)
        lbl = CoreLabel(text=str(text), font_size=fs, bold=bold, color=color)
        lbl.refresh()
    if lbl.texture and lbl.texture.width > safe_w:
        lbl = CoreLabel(
            text=str(text),
            font_size=min_fs,
            bold=bold,
            color=color,
            text_size=(safe_w, None),
            shorten=True,
            shorten_from="right",
            max_lines=1,
        )
        lbl.refresh()
    return lbl


def _draw_key_content_with_gauge(
    canvas,
    kx,
    ky,
    kw,
    kh,
    title_text,
    sub_text,
    progress_pct,
    t_col,
    s_col,
    accent_rgb,
    is_light,
    is_lit,
):
    """Отрисовывает содержимое клавиши: либо по центру, либо [текст слева | % и шкала справа]."""
    has_sub = bool(sub_text and str(sub_text).strip())
    has_gauge = progress_pct is not None and progress_pct >= 0
    r, g, b = accent_rgb

    if not has_gauge:
        max_text_w = max(dp(16), kw - dp(16))
        lbl_top = _fit_core_label(
            title_text,
            max_w=max_text_w,
            start_sp=13.0 if not has_sub else 12.5,
            min_sp=7.5,
            bold=True,
            color=t_col,
        )
        with canvas:
            t1 = lbl_top.texture
            if t1:
                Color(1, 1, 1, 1)
                y1 = ky + kh * (0.65 if has_sub else 0.50) - t1.height * 0.5
                Rectangle(
                    texture=t1,
                    pos=(round(kx + kw * 0.5 - t1.width * 0.5), round(y1)),
                    size=t1.size,
                )

            if has_sub:
                lbl_bot = _fit_core_label(
                    sub_text,
                    max_w=max_text_w,
                    start_sp=11.0,
                    min_sp=7.0,
                    bold=is_lit,
                    color=s_col,
                )
                t2 = lbl_bot.texture
                if t2:
                    Color(1, 1, 1, 1)
                    Rectangle(
                        texture=t2,
                        pos=(round(kx + kw * 0.5 - t2.width * 0.5), round(ky + kh * 0.27 - t2.height * 0.5)),
                        size=t2.size,
                    )
        return

    # Режим со шкалой прогресса и процентом справа
    pad_x = dp(9)
    gap_x = dp(7)
    inner_w = max(dp(30), kw - pad_x * 2)
    right_w = max(dp(38), min(dp(56), inner_w * 0.37))
    left_w = max(dp(24), inner_w - right_w - gap_x)

    left_x = kx + pad_x
    right_x = left_x + left_w + gap_x

    pct_val = max(0.0, min(100.0, float(progress_pct)))
    pct_str = _format_pct(pct_val, 100.0)

    lbl_top = _fit_core_label(title_text, max_w=left_w, start_sp=12.0, min_sp=7.5, bold=True, color=t_col)
    lbl_bot = _fit_core_label(sub_text, max_w=left_w, start_sp=10.5, min_sp=7.0, bold=is_lit, color=s_col) if has_sub else None
    lbl_pct = _fit_core_label(pct_str, max_w=right_w, start_sp=10.5, min_sp=7.5, bold=True, color=t_col)

    with canvas:
        t1 = lbl_top.texture
        if t1:
            Color(1, 1, 1, 1)
            y1 = ky + kh * (0.66 if has_sub else 0.50) - t1.height * 0.5
            Rectangle(texture=t1, pos=(round(left_x), round(y1)), size=t1.size)

        if lbl_bot and lbl_bot.texture:
            t2 = lbl_bot.texture
            Color(1, 1, 1, 1)
            y2 = ky + kh * 0.28 - t2.height * 0.5
            Rectangle(texture=t2, pos=(round(left_x), round(y2)), size=t2.size)

        tp = lbl_pct.texture
        if tp:
            Color(1, 1, 1, 1)
            px = right_x + right_w - tp.width
            py = ky + kh * 0.66 - tp.height * 0.5
            Rectangle(texture=tp, pos=(round(px), round(py)), size=tp.size)

        bar_h = dp(6.5)
        bar_y = round(ky + kh * 0.28 - bar_h * 0.5)
        bar_r = bar_h * 0.5

        Color(*(0.15, 0.22, 0.18, 0.22) if is_light else (0.04, 0.06, 0.08, 0.88))
        RoundedRectangle(pos=(right_x, bar_y), size=(right_w, bar_h), radius=[bar_r], segments=32)

        if pct_val > 0:
            fill_w = max(bar_h, right_w * (pct_val / 100.0))
            fill_w = min(right_w, fill_w)
            Color(r, g, b, 0.95 if is_lit else 0.65)
            RoundedRectangle(pos=(right_x, bar_y), size=(fill_w, bar_h), radius=[bar_r], segments=32)

        Color(*(0.15, 0.25, 0.20, 0.35) if is_light else (r, g, b, 0.35))
        Line(rounded_rectangle=(right_x, bar_y, right_w, bar_h, bar_r, 48), width=dp(0.9))


class StatsCategoryKey(ButtonBehavior, Widget):
    """Однострочная аппаратная клавиша выбора раздела, периода или вида отображения."""

    cat_id = StringProperty("songs")
    title_text = StringProperty("")
    is_active = BooleanProperty(False)
    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.92, 0.40, 1.0])

    def __init__(self, cat_id, title_text, is_active=False, on_select=None, font_sp=12.0, **kwargs):
        kwargs.setdefault("always_release", True)
        super().__init__(**kwargs)
        self.cat_id = cat_id
        self.title_text = title_text
        self.is_active = is_active
        self.on_select = on_select
        self._base_font_sp = font_sp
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
            radius=dp(9),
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

        max_w = max(dp(14), kw - dp(12))
        lbl = _fit_core_label(
            self.title_text,
            max_w=max_w,
            start_sp=self._base_font_sp,
            min_sp=7.5,
            bold=True,
            color=t_col,
        )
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
    """Верхний селектор разделов статистики < [Песни | Аккорды] > (без свайп-смещения)."""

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
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(14)], segments=48)
        with self.canvas.after:
            self._line_col = Color(0.2, 0.8, 0.4, 0.4)
            self._line = Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, dp(14), 64),
                width=dp(1.0),
            )
        self.bind(pos=self._sync_bg, size=self._sync_bg)

        self.left_btn = AlfaArrowPad(direction="left", on_release=lambda: self._step(-1))
        self.left_btn.width = dp(30)

        self.carousel = Carousel(
            direction="right",
            loop=True,
            size_hint=(1, 1),
            anim_move_duration=0.18,
            scroll_distance=dp(9999),
        )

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
        self._line.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(14), 64)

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
    """Единая студийная рэковая консоль статистики с векторными винтами и тонкой рамкой ниши."""

    _dark_tex = None
    _green_tex = None
    _light_tex = None

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.padding = [dp(28), dp(20), dp(28), dp(20)]
        self.spacing = dp(8)

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)

        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

        if StatsStudioConsole._dark_tex is None:
            StatsStudioConsole._dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(stats_assets.PANEL_DARK_B64)), ext="png", mipmap=True
            ).texture
            StatsStudioConsole._green_tex = CoreImage(
                io.BytesIO(base64.b64decode(stats_assets.PANEL_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StatsStudioConsole._light_tex = CoreImage(
                io.BytesIO(base64.b64decode(stats_assets.PANEL_LIGHT_B64)), ext="png", mipmap=True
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

        bx_n, by_n, bw_n, bh_n = stats_assets.STATS_PANEL_META["bay_box_norm"]
        bx = self.x + bx_n * self.width
        by = self.y + by_n * self.height
        bw = bw_n * self.width
        bh = bh_n * self.height

        inset_x = dp(11)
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


class StatsLedCounterBox(AnchorLayout):
    """Утопленный LED-дисплей для ключевого счётчика (с жёстким контролем ширины)."""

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
        self.height = dp(64)
        self.caption_text = caption
        self.value_text = _format_int(initial_value)

        if StatsLedCounterBox._led_dark is None:
            StatsLedCounterBox._led_dark = CoreImage(
                io.BytesIO(base64.b64decode(stats_assets.LED_DARK_B64)), ext="png", mipmap=True
            ).texture
            StatsLedCounterBox._led_light = CoreImage(
                io.BytesIO(base64.b64decode(stats_assets.LED_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        self.inner = MDBoxLayout(
            orientation="vertical",
            size_hint=(None, None),
            height=dp(46),
            padding=[dp(8), 0, dp(8), 0],
            spacing=dp(2),
        )

        self.val_lbl = _make_single_line_label(
            text=self.value_text,
            font_size=sp(19),
            bold=True,
            halign="center",
            valign="middle",
            size_hint=(1, None),
            height=dp(26),
        )
        self.cap_lbl = _make_single_line_label(
            text=self.caption_text,
            font_size=sp(10),
            bold=True,
            halign="center",
            valign="middle",
            size_hint=(1, None),
            height=dp(16),
        )

        self.inner.add_widget(self.val_lbl)
        self.inner.add_widget(self.cap_lbl)
        self.add_widget(self.inner)

        self.bind(pos=self._redraw, size=self._on_box_resize, accent_color=self._redraw)
        self.update_theme_colors()

    def _on_box_resize(self, *args):
        self.inner.width = max(dp(20), self.width - dp(6))
        self._fit_fonts()
        self._redraw()

    def _fit_fonts(self):
        avail_w = max(dp(20), self.width - dp(22))

        vfs = sp(19)
        vl = CoreLabel(text=self.value_text, font_size=vfs, bold=True)
        vl.refresh()
        while vl.texture and vl.texture.width > avail_w and vfs > sp(11):
            vfs -= sp(0.5)
            vl = CoreLabel(text=self.value_text, font_size=vfs, bold=True)
            vl.refresh()
        self.val_lbl.font_size = vfs

        cfs = sp(10)
        cl = CoreLabel(text=self.caption_text, font_size=cfs, bold=True)
        cl.refresh()
        while cl.texture and cl.texture.width > avail_w and cfs > sp(7.0):
            cfs -= sp(0.5)
            cl = CoreLabel(text=self.caption_text, font_size=cfs, bold=True)
            cl.refresh()
        self.cap_lbl.font_size = cfs

    def set_data(self, caption, val):
        self.caption_text = caption
        self.cap_lbl.text = caption
        self.value_text = _format_int(val)
        self.val_lbl.text = self.value_text
        self._fit_fonts()

    def set_value(self, val):
        self.value_text = _format_int(val)
        self.val_lbl.text = self.value_text
        self._fit_fonts()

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
                rounded_rectangle=(self.x + dp(2), self.y + dp(2), self.width - dp(4), self.height - dp(4), dp(10), 64),
                width=dp(1.0),
            )


class StatsTabKey(ButtonBehavior, Widget):
    """Аппаратная клавиша выбора набора / типа аккорда / отчёта (с опциональной шкалой доли)."""

    tab_id = StringProperty("ru")
    title_text = StringProperty("")
    sub_text = StringProperty("0")
    progress_pct = NumericProperty(-1.0)
    is_active = BooleanProperty(False)
    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.92, 0.40, 1.0])

    def __init__(
        self,
        tab_id,
        title_text,
        sub_text="0",
        is_active=False,
        on_select=None,
        progress_pct=None,
        **kwargs,
    ):
        kwargs.setdefault("always_release", True)
        super().__init__(**kwargs)
        self.tab_id = tab_id
        self.title_text = title_text
        self.sub_text = sub_text
        self.progress_pct = float(progress_pct) if progress_pct is not None else -1.0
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
            progress_pct=self._redraw,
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

        _draw_key_content_with_gauge(
            self.canvas,
            kx=kx,
            ky=ky,
            kw=kw,
            kh=kh,
            title_text=self.title_text,
            sub_text=self.sub_text,
            progress_pct=self.progress_pct if self.progress_pct >= 0 else None,
            t_col=t_col,
            s_col=s_col,
            accent_rgb=(r, g, b),
            is_light=is_light,
            is_lit=self.is_active,
        )


class StatsTabPaginatedWell(MDBoxLayout):
    """Пагинация наборов, типов аккордов или отчётов < [2 широкие клавиши] > (без свайп-смещения)."""

    PER_PAGE = 2

    def __init__(self, on_select=None, **kwargs):
        super().__init__(**kwargs)
        self.on_select = on_select
        self.active_tab = None
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.height = dp(82)
        self.spacing = dp(3)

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
            height=dp(63),
            padding=[dp(5), dp(5), dp(5), dp(5)],
            spacing=dp(4),
        )
        with self.well.canvas.before:
            self._well_bg = Color(0.06, 0.08, 0.09, 0.95)
            self._well_rect = RoundedRectangle(pos=self.well.pos, size=self.well.size, radius=[dp(12)], segments=48)
        with self.well.canvas.after:
            self._well_line_col = Color(0.3, 0.3, 0.3, 0.5)
            self._well_line = Line(
                rounded_rectangle=(self.well.x, self.well.y, self.well.width, self.well.height, dp(12), 64),
                width=dp(0.9),
            )
        self.well.bind(pos=self._sync_well, size=self._sync_well)

        self.left_btn = AlfaArrowPad(direction="left", on_release=lambda: self._step(-1))
        self.left_btn.width = dp(26)

        self.carousel = Carousel(
            direction="right",
            loop=True,
            size_hint=(1, 1),
            anim_move_duration=0.18,
            scroll_distance=dp(9999),
        )
        self.carousel.bind(current_slide=self._on_slide_changed)

        self.right_btn = AlfaArrowPad(direction="right", on_release=lambda: self._step(1))
        self.right_btn.width = dp(26)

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
        self._well_line.rounded_rectangle = (self.well.x, self.well.y, self.well.width, self.well.height, dp(12), 64)

    def set_tabs(self, caption_title, tab_items, active_tab=None):
        """tab_items: список кортежей (tab_id, title_text, sub_text) или (tab_id, title_text, sub_text, progress_pct)"""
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
            for item in chunk:
                tab_id, title, sub_text = item[0], item[1], item[2]
                pct = item[3] if len(item) > 3 else None
                key = StatsTabKey(
                    tab_id=tab_id,
                    title_text=title,
                    sub_text=sub_text,
                    is_active=(tab_id == self.active_tab),
                    on_select=self._handle_select,
                    progress_pct=pct,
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
    """Карточка буквы/источника/аккорда (поддерживает правую шкалу прогресса и %)."""

    title_text = StringProperty("")
    sub_text = StringProperty("0")
    progress_pct = NumericProperty(-1.0)
    is_lit = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.92, 0.40, 1.0])

    def __init__(self, title_text, sub_text, is_lit=False, progress_pct=None, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (1, 1)
        self.title_text = str(title_text)
        self.sub_text = str(sub_text)
        self.is_lit = bool(is_lit)
        self.progress_pct = float(progress_pct) if progress_pct is not None else -1.0

        self.bind(
            pos=self._redraw,
            size=self._redraw,
            title_text=self._redraw,
            sub_text=self._redraw,
            progress_pct=self._redraw,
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

        _draw_key_content_with_gauge(
            self.canvas,
            kx=kx,
            ky=ky,
            kw=kw,
            kh=kh,
            title_text=self.title_text,
            sub_text=self.sub_text,
            progress_pct=self.progress_pct if self.progress_pct >= 0 else None,
            t_col=t_col,
            s_col=s_col,
            accent_rgb=(r, g, b),
            is_light=is_light,
            is_lit=self.is_lit,
        )


class LetterPaginatedWell(MDBoxLayout):
    """Утопленный колодец с пагинацией < [2 широкие карточки в 1 ряд] > (без свайп-смещения)."""

    PER_PAGE = 2

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.height = dp(82)
        self.spacing = dp(3)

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
            height=dp(63),
            padding=[dp(5), dp(5), dp(5), dp(5)],
            spacing=dp(4),
        )
        with self.well.canvas.before:
            self._well_bg = Color(0.06, 0.08, 0.09, 0.95)
            self._well_rect = RoundedRectangle(pos=self.well.pos, size=self.well.size, radius=[dp(12)], segments=48)
        with self.well.canvas.after:
            self._well_line_col = Color(0.3, 0.3, 0.3, 0.5)
            self._well_line = Line(
                rounded_rectangle=(self.well.x, self.well.y, self.well.width, self.well.height, dp(12), 64),
                width=dp(0.9),
            )
        self.well.bind(pos=self._sync_well, size=self._sync_well)

        self.left_btn = AlfaArrowPad(direction="left", on_release=lambda: self._step(-1))
        self.left_btn.width = dp(26)

        self.carousel = Carousel(
            direction="right",
            loop=True,
            size_hint=(1, 1),
            anim_move_duration=0.18,
            scroll_distance=dp(9999),
        )
        self.carousel.bind(current_slide=self._on_slide_changed)

        self.right_btn = AlfaArrowPad(direction="right", on_release=lambda: self._step(1))
        self.right_btn.width = dp(26)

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
        self._well_line.rounded_rectangle = (self.well.x, self.well.y, self.well.width, self.well.height, dp(12), 64)

    def set_cards(self, group_title, cards_data):
        """cards_data: список кортежей (title_text, sub_text, is_lit) или (title_text, sub_text, is_lit, progress_pct)"""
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
            for item in chunk:
                title_text, sub_text, is_lit = item[0], item[1], item[2]
                pct = item[3] if len(item) > 3 else None
                cell = LetterStatCell(
                    title_text=title_text,
                    sub_text=sub_text,
                    is_lit=is_lit,
                    progress_pct=pct,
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


class StatsChartCanvas(Widget):
    """Интерактивный холст отрисовки линейного графика или гистограммы."""

    chart_mode = StringProperty("line")  # 'line' | 'bar'
    selected_index = NumericProperty(-1)
    accent_color = ListProperty([0.18, 0.92, 0.40, 1.0])

    def __init__(self, on_point_selected=None, **kwargs):
        super().__init__(**kwargs)
        self.points = []
        self.on_point_selected = on_point_selected
        self._point_coords = []
        self.bind(pos=self._redraw, size=self._redraw, chart_mode=self._redraw, selected_index=self._redraw)
        self.update_theme_colors()

    def set_series(self, points):
        self.points = points or []
        if not self.points:
            self.selected_index = -1
        else:
            non_zero = [i for i, p in enumerate(self.points) if int(p.get("value", 0) or 0) > 0]
            self.selected_index = non_zero[-1] if non_zero else (len(self.points) - 1)
        self._redraw()
        self._notify_selected()

    def _notify_selected(self):
        if self.on_point_selected and 0 <= self.selected_index < len(self.points):
            self.on_point_selected(self.points[self.selected_index])

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos) or not self._point_coords:
            return super().on_touch_down(touch)
        best_idx = 0
        best_dist = float("inf")
        for idx, (px, _) in enumerate(self._point_coords):
            d = abs(touch.x - px)
            if d < best_dist:
                best_dist = d
                best_idx = idx
        self.selected_index = best_idx
        self._notify_selected()
        return True

    def update_theme_colors(self):
        pal = get_settings_palette(settings_manager.theme)
        self.accent_color = pal["accent"]
        self._redraw()

    def _redraw(self, *args):
        self.canvas.clear()
        self._point_coords = []
        if self.width <= 20 or self.height <= 20:
            return

        is_light = settings_manager.theme == "light"
        r, g, b, _ = self.accent_color
        pad_l = dp(38)
        pad_r = dp(10)
        pad_b = dp(20)
        pad_t = dp(10)
        gx = self.x + pad_l
        gy = self.y + pad_b
        gw = max(dp(10), self.width - pad_l - pad_r)
        gh = max(dp(10), self.height - pad_b - pad_t)

        grid_col = (0.15, 0.25, 0.20, 0.14) if is_light else (1.0, 1.0, 1.0, 0.08)
        axis_lbl_col = (0.28, 0.36, 0.32, 0.85) if is_light else (0.68, 0.75, 0.72, 0.85)

        if not self.points:
            with self.canvas:
                lbl = CoreLabel(text="Нет данных за период", font_size=sp(12), color=axis_lbl_col)
                lbl.refresh()
                if lbl.texture:
                    Color(1, 1, 1, 1)
                    Rectangle(
                        texture=lbl.texture,
                        pos=(self.center_x - lbl.texture.width * 0.5, self.center_y - lbl.texture.height * 0.5),
                        size=lbl.texture.size,
                    )
            return

        vals = [int(p.get("value", 0) or 0) for p in self.points]
        max_val = max(vals) if vals else 0
        top_val = max(1, max_val)

        if max_val <= 1:
            y_ticks = [(0.0, 0), (1.0, 1)]
        else:
            mid_val = top_val // 2
            raw_ticks = [(0.0, 0), (mid_val / top_val, mid_val), (1.0, top_val)]
            y_ticks = []
            seen_vals = set()
            for frac, tv in raw_ticks:
                if tv not in seen_vals:
                    seen_vals.add(tv)
                    y_ticks.append((frac, tv))

        n = len(self.points)
        coords = []
        for i, val in enumerate(vals):
            if n == 1:
                px = gx + gw * 0.5
            elif self.chart_mode == "bar":
                slot_w = gw / n
                px = gx + slot_w * (i + 0.5)
            else:
                px = gx + gw * (i / (n - 1))
            py = gy + (val / top_val) * gh if max_val > 0 else gy
            coords.append((px, py))
        self._point_coords = coords

        with self.canvas:
            # 1. Горизонтальная сетка и подписи оси Y
            for frac, tick_v in y_ticks:
                ly = gy + gh * frac
                Color(*grid_col)
                Line(points=[gx, ly, gx + gw, ly], width=dp(1.0))
                tl = CoreLabel(text=str(tick_v), font_size=sp(9.5), bold=True, color=axis_lbl_col)
                tl.refresh()
                if tl.texture:
                    Color(1, 1, 1, 1)
                    Rectangle(
                        texture=tl.texture,
                        pos=(round(gx - tl.texture.width - dp(5)), round(ly - tl.texture.height * 0.5)),
                        size=tl.texture.size,
                    )

            # 2. Гистограмма или линейный график
            if self.chart_mode == "bar":
                slot_w = gw / max(1, n)
                bar_w = max(dp(3.5), min(dp(22), slot_w * 0.68))
                for i, (px, py) in enumerate(coords):
                    is_sel = (i == self.selected_index)
                    if vals[i] > 0:
                        bh = max(dp(5), py - gy)
                        bx = px - bar_w * 0.5
                        rad_top = min(dp(3), bh * 0.45)
                        Color(r, g, b, 0.95 if is_sel else 0.58)
                        RoundedRectangle(pos=(bx, gy), size=(bar_w, bh), radius=[rad_top, rad_top, 0, 0])
                        if is_sel:
                            Color(1, 1, 1, 0.80)
                            Line(rounded_rectangle=(bx, gy, bar_w, bh, rad_top, rad_top, 0, 0), width=dp(1.1))
                    elif is_sel:
                        bx = px - bar_w * 0.5
                        Color(1, 1, 1, 0.45)
                        Rectangle(pos=(bx, gy), size=(bar_w, dp(2)))
            else:
                if n >= 2:
                    verts = []
                    indices = []
                    for i, (px, py) in enumerate(coords):
                        verts.extend([px, py, 0, 0, px, gy, 0, 0])
                        if i < n - 1:
                            b_idx = i * 2
                            indices.extend([b_idx, b_idx + 1, b_idx + 2, b_idx + 1, b_idx + 3, b_idx + 2])
                    Color(r, g, b, 0.18 if is_light else 0.22)
                    Mesh(vertices=verts, indices=indices, mode="triangles")

                flat_pts = []
                for px, py in coords:
                    flat_pts.extend([px, py])
                Color(r, g, b, 0.95)
                Line(points=flat_pts, width=dp(1.8))

                dot_step = 1 if n <= 14 else 3
                for i, (px, py) in enumerate(coords):
                    is_sel = (i == self.selected_index)
                    has_val = vals[i] > 0
                    if is_sel or has_val or (i % dot_step == 0) or (i == n - 1):
                        rad = dp(4.5) if is_sel else (dp(3.2) if has_val else dp(2.4))
                        Color(1, 1, 1, 1) if is_sel else Color(r, g, b, 1)
                        Ellipse(pos=(px - rad, py - rad), size=(rad * 2, rad * 2))
                        if is_sel:
                            Color(r, g, b, 0.5)
                            Ellipse(pos=(px - rad * 1.6, py - rad * 1.6), size=(rad * 3.2, rad * 3.2))

            # 3. Подписи оси X
            if n <= 6:
                label_indices = list(range(n))
            else:
                label_indices = sorted({0, n // 4, n // 2, (3 * n) // 4, n - 1})

            for idx in label_indices:
                px, _ = coords[idx]
                txt = str(self.points[idx].get("label", ""))
                xl = CoreLabel(text=txt, font_size=sp(9.5), bold=(idx == self.selected_index), color=axis_lbl_col)
                xl.refresh()
                if xl.texture:
                    Color(1, 1, 1, 1)
                    lx = max(gx, min(gx + gw - xl.texture.width, px - xl.texture.width * 0.5))
                    Rectangle(texture=xl.texture, pos=(round(lx), round(self.y + dp(3))), size=xl.texture.size)


class StatsUsersAnalyticsPanel(MDBoxLayout):
    """Панель визуализации отчёта пользователей: растягивается на всю доступную высоту."""

    PERIODS = [
        ("day", "День"),
        ("month", "Месяц"),
        ("year", "Год"),
        ("all_time", "Всё"),
    ]
    MODES = [
        ("line", "График"),
        ("bar", "Гистограмма"),
    ]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.size_hint = (1, 1)
        self.spacing = dp(6)
        self.active_period = "day"
        self.active_mode = "line"
        self._bundle = {"day": [], "month": [], "year": [], "all_time": []}
        self._report_title = "Новые"
        self._is_currency = False

        period_row = MDBoxLayout(orientation="horizontal", size_hint=(1, None), height=dp(30), spacing=dp(5))
        self.period_keys = {}
        for pid, title in self.PERIODS:
            k = StatsCategoryKey(
                cat_id=pid,
                title_text=title,
                is_active=(pid == self.active_period),
                on_select=self._on_period_select,
                font_sp=11.0,
            )
            self.period_keys[pid] = k
            period_row.add_widget(k)
        self.add_widget(period_row)

        mode_row = MDBoxLayout(orientation="horizontal", size_hint=(1, None), height=dp(30), spacing=dp(6))
        self.mode_keys = {}
        for mid, title in self.MODES:
            k = StatsCategoryKey(
                cat_id=mid,
                title_text=title,
                is_active=(mid == self.active_mode),
                on_select=self._on_mode_select,
                font_sp=11.0,
            )
            self.mode_keys[mid] = k
            mode_row.add_widget(k)
        self.add_widget(mode_row)

        self.well = MDBoxLayout(
            orientation="vertical",
            size_hint=(1, 1),
            padding=[dp(8), dp(6), dp(8), dp(6)],
            spacing=dp(2),
        )
        with self.well.canvas.before:
            self._well_bg = Color(0.06, 0.08, 0.09, 0.95)
            self._well_rect = RoundedRectangle(pos=self.well.pos, size=self.well.size, radius=[dp(12)], segments=48)
        with self.well.canvas.after:
            self._well_line_col = Color(0.3, 0.3, 0.3, 0.5)
            self._well_line = Line(
                rounded_rectangle=(self.well.x, self.well.y, self.well.width, self.well.height, dp(12), 64),
                width=dp(0.9),
            )
        self.well.bind(pos=self._sync_well, size=self._sync_well)

        info_row = MDBoxLayout(orientation="horizontal", size_hint=(1, None), height=dp(20), spacing=dp(4))
        self.report_lbl = _make_single_line_label(
            text="Новые: 0",
            font_size=sp(11.5),
            bold=True,
            halign="left",
            valign="middle",
            size_hint=(0.62, 1),
        )
        self.point_lbl = _make_single_line_label(
            text="",
            font_size=sp(11.5),
            bold=True,
            halign="right",
            valign="middle",
            size_hint=(0.38, 1),
        )
        info_row.add_widget(self.report_lbl)
        info_row.add_widget(self.point_lbl)
        self.well.add_widget(info_row)

        self.chart = StatsChartCanvas(on_point_selected=self._on_point_selected)
        self.well.add_widget(self.chart)
        self.add_widget(self.well)

        self.update_theme_colors()

    def _fit_header_labels(self):
        total_w = max(dp(60), self.well.width - dp(20))
        left_max = total_w * 0.61
        right_max = total_w * 0.37

        for lbl, max_w in ((self.report_lbl, left_max), (self.point_lbl, right_max)):
            txt = lbl.text or ""
            fs = sp(11.5)
            cl = CoreLabel(text=txt, font_size=fs, bold=True)
            cl.refresh()
            while cl.texture and cl.texture.width > max_w and fs > sp(8.0):
                fs -= sp(0.5)
                cl = CoreLabel(text=txt, font_size=fs, bold=True)
                cl.refresh()
            lbl.font_size = fs

    def _sync_well(self, *args):
        self._well_rect.pos = self.well.pos
        self._well_rect.size = self.well.size
        self._well_line.rounded_rectangle = (self.well.x, self.well.y, self.well.width, self.well.height, dp(12), 64)
        self._fit_header_labels()

    def set_report(self, title, series_bundle, is_currency=False):
        self._report_title = title
        self._is_currency = is_currency
        self._bundle = series_bundle or {"day": [], "month": [], "year": [], "all_time": []}
        self._refresh_chart()

    def _on_period_select(self, period_id):
        self.active_period = period_id
        for pid, key in self.period_keys.items():
            key.is_active = (pid == period_id)
        self._refresh_chart()

    def _on_mode_select(self, mode_id):
        self.active_mode = mode_id
        for mid, key in self.mode_keys.items():
            key.is_active = (mid == mode_id)
        self.chart.chart_mode = mode_id

    def _refresh_chart(self):
        pts = self._bundle.get(self.active_period, []) or []
        period_sum = sum(int(p.get("value", 0) or 0) for p in pts)
        suffix = " ₽" if self._is_currency else ""
        self.report_lbl.text = f"{self._report_title}: {_format_int(period_sum)}{suffix}"
        self._fit_header_labels()
        self.chart.chart_mode = self.active_mode
        self.chart.set_series(pts)

    def _on_point_selected(self, pt):
        if not pt:
            self.point_lbl.text = ""
            return
        lbl = pt.get("label", "")
        val = _format_int(pt.get("value", 0))
        suffix = " ₽" if self._is_currency else ""
        self.point_lbl.text = f"{lbl}: {val}{suffix}"
        self._fit_header_labels()

    def update_theme_colors(self):
        pal = get_settings_palette(settings_manager.theme)
        self.report_lbl.text_color = pal["text_primary"]
        self.point_lbl.text_color = pal["accent"]
        self._well_bg.rgba = pal["well_bg"]
        self._well_line_col.rgba = pal["well_line"]
        for k in self.period_keys.values():
            k.update_theme_colors()
        for k in self.mode_keys.values():
            k.update_theme_colors()
        self.chart.update_theme_colors()
