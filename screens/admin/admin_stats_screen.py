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
    StatsCategorySelectorBar,
    StatsLedCounterBox,
    StatsStudioConsole,
    StatsTabPaginatedWell,
    StatsUsersAnalyticsPanel,
    _format_int,
    _format_ratio_pair,
    _make_single_line_label,
)
from api import statistics_client
from config.layout_config import layout_config
from config.logger_config import screen_logger
from settings_utils.settings_widget import StudioSectionDivider, get_settings_palette
from state.admin_stats_state import admin_stats_state
from state.settings_state import settings_state
from utils.notifications import notify

try:
    from data import load_asset_as_bytes
    HAS_ASSETS = True
except ImportError:
    HAS_ASSETS = False

logger = screen_logger("AdminStatsScreen")

SOURCE_DISPLAY_NAMES = {
    "amdm.ru": "AmDm",
    "mytabs.ru": "MyTabs",
    "akkords.pro": "AkkordsPro",
    "accord.pro": "AkkordsPro",
    "akkordus.ru": "Akkordus",
    "muzland.ru": "Muzland",
    "chordie.com": "Chordie",
    "5lad.net": "5Lad",
    "varnava.org": "Domhve",
    "domhve": "Domhve",
    "akkordov.net": "Akkordov",
    "rush-sound.ru": "Akkordov",
}


def _calc_pct(part, total):
    try:
        p = float(part or 0)
        t = float(total or 0)
    except (TypeError, ValueError):
        return 0.0
    if t <= 0:
        return 0.0
    return max(0.0, min(100.0, (p / t) * 100.0))


class AdminStatsScreen(MDScreen):
    """Экран статистики админки без прокрутки: Песни / Аккорды / Термины / Пользователи + кэш admin_stats_state."""

    CATEGORY_HEADERS = {
        "songs": ("chart-box-outline", "Статистика песен"),
        "chords": ("guitar-acoustic", "Статистика аккордов"),
        "terms": ("book-open-variant", "Статистика терминов"),
        "users": ("account-group-outline", "Статистика пользователей"),
    }

    CONSOLE_HEIGHT_EXTENDED = dp(432)  # Песни и Аккорды (LED + 3 колодца)
    CONSOLE_HEIGHT_DEFAULT = dp(332)   # Термины (LED + 2 колодца)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = "admin_stats"
        self.current_theme = settings_state.theme

        self.active_category = admin_stats_state.active_category
        self.active_subtab = {
            "songs": admin_stats_state.get_subtab("songs") or "ru",
            "terms": admin_stats_state.get_subtab("terms") or "ru",
            "chords": admin_stats_state.get_subtab("chords"),
            "users": admin_stats_state.get_subtab("users") or "registrations",
        }
        self._loading_cats = set()

        self.bg_color_inst = None
        self.bg_rect = None
        self.texture = None

        self.category_bar = None
        self.console_holder = None
        self.console = None
        self.title_anchor = None
        self.header_icon = None
        self.header_title = None
        self.counters_row = None
        self.left_counter = None
        self.right_counter = None
        self.extra_well = None
        self.tabs_well = None
        self.paginated_well = None
        self.users_chart_panel = None
        self.dividers = []

        self.load_background()
        self.init_ui()
        settings_state.add_theme_listener(self._on_theme_changed)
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
            spacing=dp(8),
            padding=[side_pad, top_offset + dp(8), side_pad, bottom_offset + dp(8)],
        )

        # 0. Верхний селектор разделов статистики
        self.category_bar = StatsCategorySelectorBar(
            active_category=self.active_category,
            on_select=self.on_category_selected,
        )
        root_box.add_widget(self.category_bar)

        # Фиксированный контейнер без прокрутки
        self.console_holder = MDBoxLayout(
            orientation="vertical",
            size_hint=(1, 1),
            spacing=0,
        )

        # Единая студийная консоль выбранного раздела
        self.console = StatsStudioConsole()

        # 1. Заголовок по центру консоли
        self.title_anchor = AnchorLayout(anchor_x="center", anchor_y="center", size_hint=(1, None), height=dp(24))
        title_row = MDBoxLayout(
            orientation="horizontal",
            size_hint=(None, 1),
            width=dp(240),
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
        self.title_anchor.add_widget(title_row)

        # 2. Верхний LED-блок: 2 ключевых счётчика
        self.counters_row = MDBoxLayout(orientation="horizontal", size_hint=(1, None), height=dp(64), spacing=dp(8))
        self.left_counter = StatsLedCounterBox(caption="ВСЕГО ПЕСЕН", initial_value=0)
        self.right_counter = StatsLedCounterBox(caption="ИСПОЛНИТЕЛЕЙ", initial_value=0)
        self.counters_row.add_widget(self.left_counter)
        self.counters_row.add_widget(self.right_counter)

        # 3. Дополнительный колодец (Источники в «Песнях» / Тональности в «Аккордах»)
        self.extra_well = LetterPaginatedWell()

        # 4. Колодец наборов / типов аккордов / отчётов пользователей
        self.tabs_well = StatsTabPaginatedWell(on_select=self.on_subtab_selected)

        # 5а. Колодец отдельных букв / символов / аккордов
        self.paginated_well = LetterPaginatedWell()

        # 5б. Интерактивный график / гистограмма для раздела «Пользователи»
        self.users_chart_panel = StatsUsersAnalyticsPanel()

        self._rebuild_console_children(self.active_category)

        root_box.add_widget(self.console_holder)
        self.add_widget(root_box)
        self.refresh_theme_colors()

    def _make_divider(self):
        d = StudioSectionDivider()
        self.dividers.append(d)
        return d

    def _rebuild_console_children(self, cat_id):
        """Собирает внутри консоли актуальные виджеты; в «Пользователях» тянет панель до bottom_nav."""
        if not self.console or not self.console_holder:
            return
        self.console_holder.clear_widgets()
        self.console.clear_widgets()
        self.dividers = []

        icon_name, title = self.CATEGORY_HEADERS.get(cat_id, ("chart-box-outline", "Статистика"))
        self.header_icon.icon = icon_name
        self.header_title.text = title

        self.console.add_widget(self.title_anchor)
        self.console.add_widget(self.counters_row)
        self.console.add_widget(self._make_divider())

        if cat_id in ("songs", "chords"):
            self.console.add_widget(self.extra_well)
            self.console.add_widget(self._make_divider())

        self.console.add_widget(self.tabs_well)
        self.console.add_widget(self._make_divider())

        if cat_id == "users":
            self.console.add_widget(self.users_chart_panel)
            self.console.size_hint = (1, 1)
            self.console_holder.add_widget(self.console)
        elif cat_id in ("songs", "chords"):
            self.console.add_widget(self.paginated_well)
            self.console.size_hint = (1, None)
            self.console.height = self.CONSOLE_HEIGHT_EXTENDED
            self.console_holder.add_widget(self.console)
            self.console_holder.add_widget(Widget(size_hint=(1, 1)))
        else:
            self.console.add_widget(self.paginated_well)
            self.console.size_hint = (1, None)
            self.console.height = self.CONSOLE_HEIGHT_DEFAULT
            self.console_holder.add_widget(self.console)
            self.console_holder.add_widget(Widget(size_hint=(1, 1)))

    # ============ НАВИГАЦИЯ ПО РАЗДЕЛАМ И ВКЛАДКАМ ============

    def on_category_selected(self, cat_id):
        if self.active_category == cat_id:
            return
        self.active_category = cat_id
        admin_stats_state.set_active_category(cat_id)
        self._rebuild_console_children(cat_id)

        cached = admin_stats_state.get_category(cat_id, allow_stale=True)
        if cached is not None:
            self._render_category(cat_id)
            if not admin_stats_state.is_fresh(cat_id):
                self._fetch_category(cat_id)
        else:
            self._render_loading_state(cat_id)
            self._fetch_category(cat_id)

    def on_subtab_selected(self, sub_id):
        self.active_subtab[self.active_category] = sub_id
        admin_stats_state.set_subtab(self.active_category, sub_id)
        self._render_bottom_cards(self.active_category)

    # ============ ЗАГРУЗКА ДАННЫХ ============

    def _fetch_category(self, cat_id, force=False):
        if cat_id in self._loading_cats and not force:
            return
        self._loading_cats.add(cat_id)

        if cat_id == "songs":
            statistics_client.get_songs_statistics(
                on_success=lambda res: self._on_loaded("songs", res),
                on_failure=lambda err: self._on_failed("songs", err),
            )
        elif cat_id == "terms":
            statistics_client.get_terms_statistics(
                on_success=lambda res: self._on_loaded("terms", res),
                on_failure=lambda err: self._on_failed("terms", err),
            )
        elif cat_id == "chords":
            statistics_client.get_chords_statistics(
                on_success=lambda res: self._on_loaded("chords", res),
                on_failure=lambda err: self._on_failed("chords", err),
            )
        elif cat_id == "users":
            statistics_client.get_users_statistics(
                on_success=lambda res: self._on_loaded("users", res),
                on_failure=lambda err: self._on_failed("users", err),
            )
        else:
            self._loading_cats.discard(cat_id)

    def _on_loaded(self, cat_id, result):
        self._loading_cats.discard(cat_id)
        if not isinstance(result, dict):
            return
        admin_stats_state.save_category(cat_id, result)
        if self.active_category == cat_id:
            self._render_category(cat_id)

    def _on_failed(self, cat_id, error):
        self._loading_cats.discard(cat_id)
        logger.error(f"Ошибка загрузки статистики ({cat_id}): {error}")
        if self.active_category == cat_id and admin_stats_state.get_category(cat_id, allow_stale=True) is None:
            notify.error("Не удалось загрузить статистику")

    # ============ ОТРИСОВКА КАТЕГОРИЙ ============

    def _render_loading_state(self, cat_id):
        if cat_id == "songs":
            self.left_counter.set_data("ВСЕГО ПЕСЕН", 0)
            self.right_counter.set_data("ИСПОЛНИТЕЛЕЙ", 0)
            self.extra_well.set_cards("Источники", [])
        elif cat_id == "terms":
            self.left_counter.set_data("ВСЕГО ТЕРМИНОВ", 0)
            self.right_counter.set_data("АЛФАВИТОВ", 2)
        elif cat_id == "chords":
            self.left_counter.set_data("ВСЕГО АККОРДОВ", 0)
            self.right_counter.set_data("ВАРИАНТОВ", 0)
            self.extra_well.set_cards("Тональности", [])
        elif cat_id == "users":
            self.left_counter.set_data("ВСЕГО ПОЛЬЗОВАТЕЛЕЙ", 0)
            self.right_counter.set_data("С ПОДПИСКОЙ", 0)
            self.users_chart_panel.set_report("Загрузка...", {})

        self.tabs_well.set_tabs("Загрузка...", [])
        self.paginated_well.set_cards("Загрузка...", [])

    def _format_source_name(self, raw_domain: str) -> str:
        clean = (raw_domain or "").strip().lower()
        if clean.startswith("www."):
            clean = clean[4:]
        if clean in SOURCE_DISPLAY_NAMES:
            return SOURCE_DISPLAY_NAMES[clean]
        base = clean.split(".")[0] if "." in clean else clean
        return base.capitalize() if base else "Прочее"

    def _render_category(self, cat_id):
        data = admin_stats_state.get_category(cat_id, allow_stale=True) or {}

        if cat_id == "songs":
            total_songs = int(data.get("total_songs", 0) or 0)
            self.left_counter.set_data("ВСЕГО ПЕСЕН", total_songs)
            self.right_counter.set_data("ИСПОЛНИТЕЛЕЙ", data.get("total_artists", 0))

            sources_list = data.get("sources", []) or []
            source_cards = []
            for src in sources_list:
                cnt = int(src.get("songs_count", 0) or 0)
                source_cards.append(
                    (
                        self._format_source_name(src.get("domain", "")),
                        _format_int(cnt),
                        cnt > 0,
                        _calc_pct(cnt, total_songs),
                    )
                )
            self.extra_well.set_cards("Источники", source_cards)

            tab_items = [
                (
                    "ru",
                    "А–Я",
                    _format_ratio_pair(data.get("ru_artists", 0), data.get("ru_total", 0)),
                    _calc_pct(data.get("ru_total", 0), total_songs),
                ),
                (
                    "en",
                    "A–Z",
                    _format_ratio_pair(data.get("en_artists", 0), data.get("en_total", 0)),
                    _calc_pct(data.get("en_total", 0), total_songs),
                ),
                (
                    "digits",
                    "0–9",
                    _format_ratio_pair(data.get("digits_artists", 0), data.get("digits_total", 0)),
                    _calc_pct(data.get("digits_total", 0), total_songs),
                ),
                (
                    "other",
                    "# Прочее",
                    _format_ratio_pair(data.get("other_artists", 0), data.get("other_total", 0)),
                    _calc_pct(data.get("other_total", 0), total_songs),
                ),
            ]
            cur_sub = self.active_subtab.get("songs") or "ru"
            self.tabs_well.set_tabs("Наборы", tab_items, active_tab=cur_sub)
            self._render_bottom_cards("songs")

        elif cat_id == "terms":
            self.left_counter.set_data("ВСЕГО ТЕРМИНОВ", data.get("total_terms", 0))
            self.right_counter.set_data("АЛФАВИТОВ", 2)
            tab_items = [
                ("ru", "А–Я", _format_int(data.get("ru_total", 0))),
                ("en", "A–Z", _format_int(data.get("en_total", 0))),
            ]
            cur_sub = self.active_subtab.get("terms") or "ru"
            self.tabs_well.set_tabs("Наборы", tab_items, active_tab=cur_sub)
            self._render_bottom_cards("terms")

        elif cat_id == "chords":
            self.left_counter.set_data("ВСЕГО АККОРДОВ", data.get("total_chords", 0))
            self.right_counter.set_data("ВАРИАНТОВ", data.get("total_variants", 0))

            tonalities_list = data.get("tonalities", []) or []
            tonality_cards = [
                (
                    ton.get("tonality", ""),
                    _format_int(ton.get("variants_count", 0)),
                    int(ton.get("variants_count", 0) or 0) > 0,
                )
                for ton in tonalities_list
            ]
            self.extra_well.set_cards("Тональности", tonality_cards)

            types_list = data.get("types", []) or []
            tab_items = [
                (
                    t.get("chord_type", "Other"),
                    t.get("chord_type", "Other"),
                    _format_int(t.get("chords_count", 0)),
                )
                for t in types_list
            ]
            cur_sub = self.active_subtab.get("chords")
            valid_ids = {t.get("chord_type") for t in types_list}
            if (not cur_sub or cur_sub not in valid_ids) and types_list:
                cur_sub = types_list[0].get("chord_type")
            self.active_subtab["chords"] = cur_sub
            admin_stats_state.set_subtab("chords", cur_sub)
            self.tabs_well.set_tabs("Типы аккордов", tab_items, active_tab=cur_sub)
            self._render_bottom_cards("chords")


        elif cat_id == "users":
            self.left_counter.set_data("ВСЕГО ПОЛЬЗОВАТЕЛЕЙ", data.get("total_users", 0))
            self.right_counter.set_data("С ПОДПИСКОЙ", data.get("active_subscriptions", 0))
            report_tabs = [
                ("registrations", "Новые", ""),
                ("logins", "Посещения", ""),
                ("favorites", "Избранное", ""),
                ("payments", "Подписки", ""),
                ("revenue", "Выручка", ""),
                ("song_views", "Просмотры", ""),
                ("promos", "Промокоды", ""),
                ("new_songs", "Новые песни", ""),
            ]
            cur_sub = self.active_subtab.get("users") or "registrations"
            self.tabs_well.set_tabs("Отчёты", report_tabs, active_tab=cur_sub)
            self._render_bottom_cards("users")

    def _render_bottom_cards(self, cat_id):
        data = admin_stats_state.get_category(cat_id, allow_stale=True) or {}
        cur_sub = self.active_subtab.get(cat_id)

        if cat_id == "songs":
            titles = {"ru": "А–Я", "en": "A–Z", "digits": "0–9", "other": "# Прочее"}
            items = data.get(cur_sub, []) or []
            cards = [
                (
                    item.get("letter", ""),
                    _format_ratio_pair(item.get("artists_count", 0), item.get("songs_count", 0)),
                    int(item.get("songs_count", 0) or 0) > 0,
                )
                for item in items
            ]
            self.paginated_well.set_cards(titles.get(cur_sub, "А–Я"), cards)

        elif cat_id == "terms":
            titles = {"ru": "А–Я", "en": "A–Z"}
            items = data.get(cur_sub, []) or []
            cards = [
                (
                    item.get("letter", ""),
                    _format_int(item.get("count", 0)),
                    int(item.get("count", 0) or 0) > 0,
                )
                for item in items
            ]
            self.paginated_well.set_cards(titles.get(cur_sub, "А–Я"), cards)

        elif cat_id == "chords":
            types_list = data.get("types", []) or []
            selected = next((t for t in types_list if t.get("chord_type") == cur_sub), None)
            chords = (selected.get("chords", []) if selected else []) or []
            cards = [
                (
                    ch.get("main_name", ""),
                    _format_int(ch.get("variants_count", 0)),
                    int(ch.get("variants_count", 0) or 0) > 0,
                )
                for ch in chords
            ]
            self.paginated_well.set_cards(cur_sub or "Аккорды", cards)


        elif cat_id == "users":
            report_titles = {
                "registrations": "Новые",
                "logins": "Посещения",
                "favorites": "Избранное",
                "payments": "Подписки",
                "revenue": "Выручка",
                "song_views": "Просмотры",
                "promos": "Промокоды",
                "new_songs": "Новые песни",
            }
            bundle = data.get(cur_sub, {}) or {}
            self.users_chart_panel.set_report(
                report_titles.get(cur_sub, "Отчёт"),
                bundle,
                is_currency=(cur_sub == "revenue"),
            )
    # ============ ЖИЗНЕННЫЙ ЦИКЛ И ТЕМЫ ============

    def _on_theme_changed(self, theme_id):
        self.refresh_theme_colors()

    def refresh_theme_colors(self):
        self.current_theme = settings_state.theme
        pal = get_settings_palette(self.current_theme)

        self.update_screen_background()

        if self.category_bar:
            self.category_bar.update_theme_colors()
        if self.console:
            self.console.update_theme_colors()
        if self.header_icon:
            self.header_icon.text_color = pal["accent"]
        if self.header_title:
            self.header_title.text_color = pal["text_primary"]
        if self.left_counter:
            self.left_counter.update_theme_colors()
        if self.right_counter:
            self.right_counter.update_theme_colors()
        if self.extra_well:
            self.extra_well.update_theme_colors()
        if self.tabs_well:
            self.tabs_well.update_theme_colors()

        for d in self.dividers:
            d._redraw()

        if self.paginated_well:
            self.paginated_well.update_theme_colors()
        if self.users_chart_panel:
            self.users_chart_panel.update_theme_colors()

    def on_enter(self):
        super().on_enter()
        self.refresh_theme_colors()

        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.set_custom_back_callback(self.go_back)

        self.active_category = admin_stats_state.active_category
        if self.category_bar:
            self.category_bar.active_category = self.active_category
            for cid, key in self.category_bar.cat_keys.items():
                key.is_active = (cid == self.active_category)

        self._rebuild_console_children(self.active_category)

        cached = admin_stats_state.get_category(self.active_category, allow_stale=True)
        if cached is not None:
            self._render_category(self.active_category)
            if not admin_stats_state.is_fresh(self.active_category):
                self._fetch_category(self.active_category)
        else:
            self._render_loading_state(self.active_category)
            self._fetch_category(self.active_category)

        logger.info("Вход на экран статистики")

    def go_back(self, instance=None):
        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.clear_custom_back_callback()
        if self.manager and self.manager.has_screen("admin"):
            self.manager.current = "admin"

    def on_leave(self):
        logger.info("Выход с экрана статистики")
        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.clear_custom_title_widget()

