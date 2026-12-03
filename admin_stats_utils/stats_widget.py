# admin_stats_utils/stats_widget.py
import base64
import io

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.text import Label as CoreLabel
from kivy.graphics import Color, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, ListProperty, NumericProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDIcon, MDLabel

from settings_utils.settings_widget import StudioSectionDivider, get_settings_palette
from songs_alfa_utils.menu_widget import _draw_crisp_hardware_key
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


class StatsStudioConsole(MDBoxLayout):
    """Единая студийная рэковая консоль статистики с симметричными полями ниши."""

    _dark_tex = None
    _green_tex = None
    _light_tex = None

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.size_hint = (1, 1)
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


class StatsLedCounterBox(MDBoxLayout):
    """Утопленный LED-дисплей для ключевого счётчика (Всего песен / Исполнителей)."""

    value_text = StringProperty("0")
    caption_text = StringProperty("")
    accent_color = ListProperty([0.18, 0.92, 0.40, 1.0])

    _led_dark = None
    _led_light = None

    def __init__(self, caption="", initial_value=0, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.height = dp(62)
        self.padding = [dp(8), dp(6), dp(8), dp(6)]
        self.spacing = dp(2)
        self.caption_text = caption
        self.value_text = _format_int(initial_value)

        if StatsLedCounterBox._led_dark is None:
            StatsLedCounterBox._led_dark = CoreImage(
                io.BytesIO(base64.b64decode(stats_assets.LED_DARK_B64)), ext="png"
            ).texture
            StatsLedCounterBox._led_light = CoreImage(
                io.BytesIO(base64.b64decode(stats_assets.LED_LIGHT_B64)), ext="png"
            ).texture

        self.val_lbl = MDLabel(
            text=self.value_text,
            font_size=sp(21),
            bold=True,
            halign="center",
            valign="middle",
            size_hint=(1, None),
            height=dp(30),
            theme_text_color="Custom",
        )
        self.cap_lbl = MDLabel(
            text=self.caption_text,
            font_size=sp(11),
            bold=True,
            halign="center",
            valign="middle",
            size_hint=(1, None),
            height=dp(16),
            theme_text_color="Custom",
        )
        self.add_widget(self.val_lbl)
        self.add_widget(self.cap_lbl)

        self.bind(pos=self._redraw, size=self._redraw, accent_color=self._redraw)
        self.update_theme_colors()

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
    """Аппаратная клавиша выбора группы алфавита ('ru', 'en', 'digits', 'other')."""

    tab_id = StringProperty("ru")
    title_text = StringProperty("")
    sub_text = StringProperty("")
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

    def set_count(self, count_val):
        self.sub_text = _format_int(count_val)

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
            s_col = (0.12, 0.36, 0.22, 0.95) if is_light else (0.92, 0.96, 0.94, 0.92)
        else:
            t_col = (0.24, 0.30, 0.27, 0.88) if is_light else (0.82, 0.86, 0.90, 0.85)
            s_col = (0.38, 0.44, 0.41, 0.80) if is_light else (0.62, 0.67, 0.72, 0.78)

        with self.canvas:
            lbl_top = CoreLabel(text=self.title_text, font_size=sp(12.5), bold=True, color=t_col)
            lbl_top.refresh()
            t1 = lbl_top.texture
            if t1:
                Color(1, 1, 1, 1)
                Rectangle(
                    texture=t1,
                    pos=(round(kx + kw * 0.5 - t1.width * 0.5), round(ky + kh * 0.62 - t1.height * 0.5)),
                    size=t1.size,
                )

            lbl_bot = CoreLabel(text=self.sub_text, font_size=sp(10.5), bold=self.is_active, color=s_col)
            lbl_bot.refresh()
            t2 = lbl_bot.texture
            if t2:
                Color(1, 1, 1, 1)
                Rectangle(
                    texture=t2,
                    pos=(round(kx + kw * 0.5 - t2.width * 0.5), round(ky + kh * 0.28 - t2.height * 0.5)),
                    size=t2.size,
                )


class LetterStatCell(MDBoxLayout):
    """Ячейка статистики по одной букве: буква слева, счётчики и LED-шкала справа."""

    ratio = NumericProperty(0.0)

    def __init__(self, letter, songs_count, artists_count, max_songs, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.height = dp(52)
        self.padding = [dp(9), dp(6), dp(9), dp(6)]
        self.spacing = dp(4)
        self.ratio = min(1.0, songs_count / max(1, max_songs)) if songs_count > 0 else 0.0

        top_row = MDBoxLayout(orientation="horizontal", size_hint=(1, None), height=dp(26), spacing=dp(6))
        self.letter_badge = MDLabel(
            text=str(letter),
            font_size=sp(16),
            bold=True,
            halign="center",
            valign="middle",
            size_hint=(None, 1),
            width=dp(26),
            theme_text_color="Custom",
        )
        top_row.add_widget(self.letter_badge)

        nums_col = MDBoxLayout(orientation="vertical", size_hint=(1, 1), spacing=0)
        self.songs_lbl = MDLabel(
            text=_format_int(songs_count),
            font_size=sp(13),
            bold=True,
            halign="right",
            valign="middle",
            size_hint=(1, None),
            height=dp(15),
            theme_text_color="Custom",
        )
        self.artists_lbl = MDLabel(
            text=f"{_format_int(artists_count)} исп.",
            font_size=sp(9.5),
            halign="right",
            valign="middle",
            size_hint=(1, None),
            height=dp(11),
            theme_text_color="Custom",
        )
        nums_col.add_widget(self.songs_lbl)
        nums_col.add_widget(self.artists_lbl)
        top_row.add_widget(nums_col)
        self.add_widget(top_row)

        # Нижняя LED-шкала заполнения
        self.bar_widget = Widget(size_hint=(1, None), height=dp(5))
        self.add_widget(self.bar_widget)

        self.bind(pos=self._redraw, size=self._redraw)
        self.bar_widget.bind(pos=self._redraw, size=self._redraw)
        self.update_theme_colors()

    def update_theme_colors(self):
        pal = get_settings_palette(settings_manager.theme)
        self.letter_badge.text_color = pal["accent"]
        self.songs_lbl.text_color = pal["text_primary"]
        self.artists_lbl.text_color = pal["text_secondary"]
        self._redraw()

    def _redraw(self, *args):
        self.canvas.before.clear()
        self.bar_widget.canvas.clear()
        if self.width <= 4 or self.height <= 4:
            return

        pal = get_settings_palette(settings_manager.theme)
        r, g, b, _ = pal["accent"]

        with self.canvas.before:
            Color(*pal["well_bg"])
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(10)])
            Color(*pal["well_line"])
            Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(10)), width=dp(1.0))

        bx, by = self.bar_widget.pos
        bw, bh = self.bar_widget.size
        if bw > 4 and bh > 1:
            with self.bar_widget.canvas:
                Color(r, g, b, 0.14)
                RoundedRectangle(pos=(bx, by), size=(bw, bh), radius=[bh * 0.5])
                if self.ratio > 0.005:
                    fill_w = max(bh, bw * float(self.ratio))
                    Color(r, g, b, 0.90)
                    RoundedRectangle(pos=(bx, by), size=(fill_w, bh), radius=[bh * 0.5])


class OtherCategoryCard(MDBoxLayout):
    """Карточка сводки для песен вне алфавитов (символы и прочее)."""

    def __init__(self, other_songs, other_artists, total_songs, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.height = dp(138)
        self.padding = [dp(16), dp(14), dp(16), dp(14)]
        self.spacing = dp(8)

        pct = (other_songs / total_songs * 100.0) if total_songs > 0 else 0.0

        head = MDBoxLayout(orientation="horizontal", size_hint=(1, None), height=dp(26), spacing=dp(8))
        self.icon_w = MDIcon(
            icon="pound-box-outline",
            font_size=sp(22),
            size_hint=(None, 1),
            width=dp(26),
            theme_text_color="Custom",
        )
        self.title_w = MDLabel(
            text="Вне алфавитов (символы и прочее)",
            font_size=sp(14),
            bold=True,
            valign="middle",
            theme_text_color="Custom",
        )
        head.add_widget(self.icon_w)
        head.add_widget(self.title_w)
        self.add_widget(head)

        self.main_val = MDLabel(
            text=f"{_format_int(other_songs)} песен",
            font_size=sp(22),
            bold=True,
            halign="left",
            valign="middle",
            size_hint=(1, None),
            height=dp(32),
            theme_text_color="Custom",
        )
        self.sub_val = MDLabel(
            text=f"Уникальных исполнителей: {_format_int(other_artists)}  •  Доля в базе: {pct:.2f}%",
            font_size=sp(12),
            halign="left",
            valign="middle",
            size_hint=(1, None),
            height=dp(20),
            theme_text_color="Custom",
        )
        self.desc_val = MDLabel(
            text="Сюда попадают треки, у которых первая буква не относится к А–Я, A–Z или 0–9.",
            font_size=sp(11),
            halign="left",
            valign="middle",
            size_hint=(1, None),
            height=dp(28),
            theme_text_color="Custom",
        )
        self.add_widget(self.main_val)
        self.add_widget(self.sub_val)
        self.add_widget(self.desc_val)

        self.bind(pos=self._redraw, size=self._redraw)
        self.update_theme_colors()

    def update_theme_colors(self):
        pal = get_settings_palette(settings_manager.theme)
        self.icon_w.text_color = pal["accent"]
        self.title_w.text_color = pal["text_primary"]
        self.main_val.text_color = pal["accent"]
        self.sub_val.text_color = pal["text_primary"]
        self.desc_val.text_color = pal["text_secondary"]
        self._redraw()

    def _redraw(self, *args):
        self.canvas.before.clear()
        if self.width <= 4 or self.height <= 4:
            return

        pal = get_settings_palette(settings_manager.theme)
        with self.canvas.before:
            Color(*pal["well_bg"])
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(12)])
            Color(*pal["well_line"])
            Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(12)), width=dp(1.1))