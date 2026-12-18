# screens/admin_screen.py
from io import BytesIO

from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.widget import Widget
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.screen import MDScreen

from admin_utils.admin_widget import (
    AdminCarouselSection,
    AdminStudioConsole,
    get_action_icon_texture,
    get_parser_icon_texture,
)
from config.layout_config import layout_config
from config.logger_config import screen_logger
from settings_utils.settings_widget import StudioSectionDivider
from state.settings_state import settings_state
from utils.notifications import notify

try:
    from data import load_asset_as_bytes
    HAS_ASSETS = True
except ImportError:
    HAS_ASSETS = False

logger = screen_logger("AdminScreen")


class AdminScreen(MDScreen):
    """Экран администратора в единой студийной консоли с поддержкой тем."""

    PARSERS = [
        ("amdm", "AmDm"),
        ("mytabs", "MyTabs"),
        ("accord_pro", "Akkords.Pro"),
        ("akkordus", "Akkordus"),
        ("muzland", "Muzland"),
        ("chordie", "Chordie"),
        ("fivelad", "5Lad"),
        ("domhve", "Domhve"),
        ("akkordov", "Akkordov.Net"),
    ]

    ACTIONS = [
        ("statistics", "Статистика"),
        ("promocodes", "Промокоды"),
        ("feedback", "Обращения"),
        ("paywall", "Тарифы"),
        ("roles", "Админы"),
    ]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = "admin"
        self.current_theme = settings_state.theme

        self.bg_color_inst = None
        self.bg_rect = None
        self.texture = None

        self.console = None
        self.parsers_section = None
        self.actions_section = None
        self._divider = None

        self.load_background()
        self.init_ui()
        logger.info("AdminScreen создан в единой студийной консоли")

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
            spacing=0,
            padding=[side_pad, top_offset + dp(8), side_pad, bottom_offset + dp(10)],
        )

        # Единая студийная консоль админки
        self.console = AdminStudioConsole()
        self.console.height = dp(264)

        # 1. Секция выбора парсеров с пагинацией
        self.parsers_section = AdminCarouselSection(
            section_title="Парсеры",
            section_icon="guitar-pick-outline",
            items=self.PARSERS,
            tex_loader=get_parser_icon_texture,
            current_theme=self.current_theme,
            on_item_open=self.on_parser_selected,
        )
        self.console.add_widget(self.parsers_section)

        # Разделитель
        self._divider = StudioSectionDivider()
        self.console.add_widget(self._divider)

        # 2. Секция выбора раздела (Статистика / Промокоды)
        self.actions_section = AdminCarouselSection(
            section_title="Разделы",
            section_icon="shield-crown-outline",
            items=self.ACTIONS,
            tex_loader=get_action_icon_texture,
            current_theme=self.current_theme,
            on_item_open=self.on_action_selected,
        )
        self.console.add_widget(self.actions_section)

        root_box.add_widget(self.console)
        root_box.add_widget(Widget(size_hint_y=1))
        self.add_widget(root_box)

    def on_parser_selected(self, parser_id):
        """Открывает экран выбранного парсера по клику на карточку в карусели."""
        logger.info(f"Выбран парсер: {parser_id}")
        navigation_map = {
            "amdm": "amdm_parser",
            "mytabs": "mytabs_parser",
            "accord_pro": "accord_pro_parser",
            "akkordus": "akkordus_parser",
            "muzland": "muzland_parser",
            "chordie": "chordie_parser",
            "fivelad": "fivelad_parser",
            "domhve": "domhve_parser",
            "akkordov": "akkordov_parser",
        }
        screen_name = navigation_map.get(parser_id)
        if screen_name and self.manager:
            if self.manager.has_screen(screen_name):
                self.manager.current = screen_name
            else:
                logger.error(f"Экран {screen_name} не найден")
                notify.error("Ошибка навигации")

    def on_action_selected(self, action_id):
        """Открывает выбранный раздел админки (Статистика или Промокоды)."""
        logger.info(f"Выбран раздел админки: {action_id}")
        if action_id == "statistics":
            if self.manager and self.manager.has_screen("admin_stats"):
                self.manager.current = "admin_stats"
            else:
                notify.info("Статистика будет доступна в следующей версии")

        elif action_id == "feedback":
            if self.manager and self.manager.has_screen("admin_feedback"):
                self.manager.current = "admin_feedback"
            else:
                logger.error("Экран admin_feedback не найден")
                notify.error("Ошибка навигации")

        elif action_id == "promocodes":
            if self.manager and self.manager.has_screen("admin_promo"):
                self.manager.current = "admin_promo"
            else:
                logger.error("Экран admin_promo не найден")
                notify.error("Ошибка навигации")

        elif action_id == "paywall":
            if self.manager and self.manager.has_screen("admin_paywall"):
                self.manager.current = "admin_paywall"
            else:
                logger.error("Экран admin_paywall не найден")
                notify.error("Ошибка навигации")

        elif action_id == "roles":
            if self.manager and self.manager.has_screen("admin_roles"):
                self.manager.current = "admin_roles"
            else:
                logger.error("Экран admin_roles не найден")
                notify.error("Ошибка навигации")




    def refresh_theme_colors(self):
        self.current_theme = settings_state.theme
        self.update_screen_background()
        if self.console:
            self.console.update_theme_colors()
        if self.parsers_section:
            self.parsers_section.update_visuals(self.current_theme)
        if self.actions_section:
            self.actions_section.update_visuals(self.current_theme)
        if self._divider:
            self._divider._redraw()

    def on_enter(self):
        super().on_enter()
        self.refresh_theme_colors()
        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.set_custom_back_callback(self.go_back)
        logger.info("Вход в админ панель")

    def go_back(self, instance=None):
        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.clear_custom_back_callback()
        if self.manager:
            from state.previous_screen import previous_screen_state
            target = previous_screen_state.pop_previous(self.name)
            if target == self.name or not self.manager.has_screen(target):
                target = "home"
            self.manager.current = target

    def on_leave(self):
        logger.info("Выход из админ панели")
        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.clear_custom_title_widget()