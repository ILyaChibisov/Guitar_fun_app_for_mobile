# screens/admin/admin_stats_screen.py
from io import BytesIO

from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.widget import Widget
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDIcon
from kivymd.uix.screen import MDScreen

from admin_stats_utils.stats_widget import (
    LetterPaginatedWell,
    StatsLedCounterBox,
    StatsStudioConsole,
    StatsTabPaginatedWell,
    _make_single_line_label,
)
from api import statistics_client
from config.layout_config import layout_config
from config.logger_config import screen_logger
from settings_utils.settings_widget import StudioSectionDivider, get_settings_palette
from state.settings_state import settings_state
from utils.notifications import notify

try:
    from data import load_asset_as_bytes
    HAS_ASSETS = True
except ImportError:
    HAS_ASSETS = False

logger = screen_logger("AdminStatsScreen")


class AdminStatsScreen(MDScreen):
    """Экран статистики песен в единой студийной консоли с двойной пагинацией."""

    TAB_SPECS = [
        ("ru", "А–Я"),
        ("en", "A–Z"),
        ("digits", "0–9"),
        ("other", "# Прочее"),
    ]

    GROUP_TITLES = {
        "ru": "А–Я",
        "en": "A–Z",
        "digits": "0–9",
        "other": "# Прочее",
    }

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = "admin_stats"
        self.current_theme = settings_state.theme
        self.active_tab = "ru"
        self.stats_data = {
            "total_songs": 0,
            "total_artists": 0,
            "ru_total": 0,
            "ru_artists": 0,
            "en_total": 0,
            "en_artists": 0,
            "digits_total": 0,
            "digits_artists": 0,
            "other_total": 0,
            "other_artists": 0,
            "ru": [],
            "en": [],
            "digits": [],
            "other": [],
        }

        self.bg_color_inst = None
        self.bg_rect = None
        self.texture = None

        self.console = None
        self.header_icon = None
        self.header_title = None
        self.songs_counter = None
        self.artists_counter = None
        self.tabs_well = None
        self.paginated_well = None
        self.dividers = []

        self.load_background()
        self.init_ui()
        logger.info("AdminStatsScreen инициализирован")

    def load_background(self):
        with self.canvas.before:
            self.bg_color_inst = Color(0, 0, 0, 0)
            self.bg_rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_rect, size=self._update_rect)

        try:
            if HAS_ASSETS:
                for name in ("background_jpg", "background", "bg", "BACKGROUND_JPG"):
                    bg_data = load_asset_as_bytes(name)
                    if bg_data:
                        self.texture = CoreImage(BytesIO(bg_data), ext="jpg").texture
                        break
        except Exception as e:
            logger.error(f"Ошибка загрузки фона: {e}")

        self.update_screen_background()

    def _update_rect(self, *args):
        if self.bg_rect:
            self.bg_rect.pos = self.pos
            self.bg_rect.size = self.size

    def update_screen_background(self):
        if not self.bg_color_inst or not self.bg_rect:
            return
        theme_id = settings_state.theme
        if theme_id == "green":
            if self.texture:
                self.bg_rect.texture = self.texture
                self.bg_color_inst.rgba = (1, 1, 1, 1)
            else:
                self.bg_rect.texture = None
                self.bg_color_inst.rgba = (0.1, 0.3, 0.2, 1)
        elif theme_id == "dark":
            self.bg_rect.texture = None
            self.bg_color_inst.rgba = (0.07, 0.07, 0.07, 1)
        elif theme_id == "light":
            self.bg_rect.texture = None
            self.bg_color_inst.rgba = (0.969, 0.976, 0.969, 1)

    def init_ui(self):
        top_offset = layout_config.get_top_padding()
        bottom_offset = layout_config.get_bottom_nav_total_height()
        pad_val = layout_config.get_content_padding()
        side_pad = pad_val[0] if isinstance(pad_val, (list, tuple)) else pad_val

        root_box = MDBoxLayout(
            orientation="vertical",
            size_hint=(1, 1),
            padding=[side_pad, top_offset + dp(8), side_pad, bottom_offset + dp(10)],
        )

        self.console = StatsStudioConsole()
        self.console.height = dp(350)

        # 1. Заголовок строго по центру консоли
        title_anchor = AnchorLayout(anchor_x="center", anchor_y="center", size_hint=(1, None), height=dp(24))
        title_row = MDBoxLayout(
            orientation="horizontal",
            size_hint=(None, 1),
            width=dp(178),
            spacing=dp(6),
        )
        self.header_icon = MDIcon(
            icon="chart-box-outline",
            font_size=sp(19),
            halign="center",
            valign="middle",
            size_hint=(None, 1),
            width=dp(22),
            theme_text_color="Custom",
        )
        self.header_title = _make_single_line_label(
            text="Статистика песен",
            font_size=sp(15),
            bold=True,
            halign="center",
            valign="middle",
            size_hint=(1, 1),
        )
        title_row.add_widget(self.header_icon)
        title_row.add_widget(self.header_title)
        title_anchor.add_widget(title_row)
        self.console.add_widget(title_anchor)

        # 2. Верхний LED-блок: Всего песен и Исполнителей
        counters_row = MDBoxLayout(orientation="horizontal", size_hint=(1, None), height=dp(68), spacing=dp(10))
        self.songs_counter = StatsLedCounterBox(caption="ВСЕГО ПЕСЕН", initial_value=0)
        self.artists_counter = StatsLedCounterBox(caption="ИСПОЛНИТЕЛЕЙ", initial_value=0)
        counters_row.add_widget(self.songs_counter)
        counters_row.add_widget(self.artists_counter)
        self.console.add_widget(counters_row)

        div1 = StudioSectionDivider()
        self.dividers.append(div1)
        self.console.add_widget(div1)

        # 3. Колодец с пагинацией наборов букв
        self.tabs_well = StatsTabPaginatedWell(
            tab_specs=self.TAB_SPECS,
            active_tab=self.active_tab,
            on_select=self.on_tab_selected,
        )
        self.console.add_widget(self.tabs_well)

        div2 = StudioSectionDivider()
        self.dividers.append(div2)
        self.console.add_widget(div2)

        # 4. Колодец с пагинацией отдельных букв/символов в том же стиле
        self.paginated_well = LetterPaginatedWell()
        self.console.add_widget(self.paginated_well)

        root_box.add_widget(self.console)
        root_box.add_widget(Widget(size_hint_y=1))
        self.add_widget(root_box)
        self.refresh_theme_colors()

    def on_tab_selected(self, tab_id):
        if self.active_tab == tab_id:
            return
        self.active_tab = tab_id
        if self.tabs_well:
            self.tabs_well.set_active_tab(tab_id)
        self._render_active_tab()

    def _render_active_tab(self):
        if not self.paginated_well:
            return
        items = self.stats_data.get(self.active_tab, []) or []
        group_title = self.GROUP_TITLES.get(self.active_tab, "")
        self.paginated_well.set_items(group_title=group_title, items=items)

    def load_statistics(self):
        statistics_client.get_songs_statistics(
            on_success=self._on_stats_loaded,
            on_failure=self._on_stats_failed,
        )

    def _on_stats_loaded(self, result):
        if not isinstance(result, dict):
            return
        self.stats_data = result
        self.songs_counter.set_value(result.get("total_songs", 0))
        self.artists_counter.set_value(result.get("total_artists", 0))

        if self.tabs_well:
            self.tabs_well.set_tab_counts("ru", result.get("ru_artists", 0), result.get("ru_total", 0))
            self.tabs_well.set_tab_counts("en", result.get("en_artists", 0), result.get("en_total", 0))
            self.tabs_well.set_tab_counts("digits", result.get("digits_artists", 0), result.get("digits_total", 0))
            self.tabs_well.set_tab_counts("other", result.get("other_artists", 0), result.get("other_total", 0))

        self._render_active_tab()

    def _on_stats_failed(self, error):
        logger.error(f"Не удалось загрузить статистику песен: {error}")
        notify.error("Не удалось загрузить статистику")

    def refresh_theme_colors(self):
        self.current_theme = settings_state.theme
        pal = get_settings_palette(self.current_theme)
        self.update_screen_background()
        if self.console:
            self.console.update_theme_colors()
        if self.header_icon:
            self.header_icon.text_color = pal["accent"]
        if self.header_title:
            self.header_title.text_color = pal["text_primary"]
        if self.songs_counter:
            self.songs_counter.update_theme_colors()
        if self.artists_counter:
            self.artists_counter.update_theme_colors()
        if self.tabs_well:
            self.tabs_well.update_theme_colors()
        for d in self.dividers:
            d._redraw()
        if self.paginated_well:
            self.paginated_well.update_theme_colors()

    def on_enter(self):
        super().on_enter()
        self.refresh_theme_colors()
        self.load_statistics()
        logger.info("Вход на экран статистики")

    def on_leave(self):
        logger.info("Выход с экрана статистики")
        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.clear_custom_title_widget()

    def go_back(self):
        if self.manager and self.manager.has_screen("admin"):
            self.manager.current = "admin"