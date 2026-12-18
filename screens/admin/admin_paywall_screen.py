# screens/admin/admin_paywall_screen.py
"""
Экран настройки тарифов подписки (только админ) в едином студийном стиле GuitarFans.
Возврат стрелкой «Назад» в админку работает аналогично AdminPromoScreen и AdminFeedbackScreen.
"""
import threading
from io import BytesIO

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.widget import Widget
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout

from admin_paywall_utils.admin_paywall_widget import StudioAdminPaywallConsole
from api.client import api
from config.layout_config import layout_config
from config.logger_config import screen_logger
from screens.base_screen import BaseScreen
from screens.paywall_screen import DEFAULT_PLANS
from state.settings_state import settings_state
from utils.notifications import notify

logger = screen_logger("AdminPaywall")

try:
    from data import load_asset_as_bytes
    HAS_ASSETS = True
except ImportError:
    HAS_ASSETS = False

    def load_asset_as_bytes(name):
        return None


class AdminPaywallScreen(BaseScreen):
    """Экран редактирования базового тарифа и скидок с живым перерасчётом."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = "admin_paywall"
        self.bg_color_inst = None
        self.bg_rect = None
        self.bg_texture = None
        self._loading = False

        self.load_background()
        self.init_ui()
        settings_state.add_theme_listener(self._on_theme_changed)

        logger.info("AdminPaywallScreen создан")

    def load_background(self):
        with self.canvas.before:
            self.bg_color_inst = Color(0, 0, 0, 0)
            self.bg_rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_bg, size=self._update_bg)

        try:
            if HAS_ASSETS:
                for name in ("background_jpg", "background", "bg", "BACKGROUND_JPG"):
                    data = load_asset_as_bytes(name)
                    if data:
                        self.bg_texture = CoreImage(BytesIO(data), ext="jpg").texture
                        break
        except Exception as e:
            logger.error(f"Ошибка загрузки фона AdminPaywallScreen: {e}")

        self.update_screen_background()

    def _update_bg(self, *args):
        if self.bg_rect:
            self.bg_rect.pos = self.pos
            self.bg_rect.size = self.size

    def update_screen_background(self):
        if not self.bg_color_inst or not self.bg_rect:
            return
        theme_id = settings_state.theme
        if theme_id == "green":
            if self.bg_texture:
                self.bg_rect.texture = self.bg_texture
                self.bg_color_inst.rgba = (1, 1, 1, 1)
            else:
                self.bg_rect.texture = None
                self.bg_color_inst.rgba = (0.10, 0.30, 0.20, 1)
        elif theme_id == "dark":
            self.bg_rect.texture = None
            self.bg_color_inst.rgba = (0.07, 0.07, 0.07, 1)
        else:
            self.bg_rect.texture = None
            self.bg_color_inst.rgba = (0.969, 0.976, 0.969, 1)

    def _on_theme_changed(self, theme_id):
        self.update_screen_background()
        if hasattr(self, "console"):
            self.console.update_theme_colors()

    def init_ui(self):
        top_offset = layout_config.get_top_padding()
        bot_offset = layout_config.get_bottom_nav_total_height()
        raw_pad = layout_config.get_content_padding()
        side_pad = raw_pad[0] if isinstance(raw_pad, (list, tuple)) else raw_pad

        root_box = MDBoxLayout(
            orientation="vertical",
            size_hint=(1, 1),
            spacing=0,
            padding=[side_pad, top_offset + dp(8), side_pad, bot_offset + dp(10)],
        )

        self.console = StudioAdminPaywallConsole(on_apply=self._on_apply_tariffs)
        root_box.add_widget(self.console)
        root_box.add_widget(Widget(size_hint_y=1))

        self.add_widget(root_box)

    def load_current_tariffs(self):
        if self._loading:
            return
        self._loading = True

        def worker():
            try:
                res = api.get_subscription_plans_sync()
            except Exception as e:
                logger.warning(f"Не удалось загрузить текущие тарифы: {e}")
                res = None
            Clock.schedule_once(lambda dt: self._on_tariffs_loaded(res), 0)

        threading.Thread(target=worker, daemon=True).start()

    def _on_tariffs_loaded(self, res):
        self._loading = False
        if isinstance(res, dict) and res.get("plans"):
            self.console.set_initial_plans(res["plans"])
        else:
            self.console.set_initial_plans(DEFAULT_PLANS)

    def _on_apply_tariffs(self, payload: dict):
        """Отправляет новые тарифы на сервер (только админ) и обновляет PaywallScreen."""
        if self._loading:
            return
        self._loading = True

        def on_success(res):
            self._loading = False
            msg = res.get("message", "Новые тарифы сохранены")
            notify.success(msg)
            logger.info(f"✅ Тарифы обновлены на сервере: {msg}")

            plans = res.get("plans") or payload.get("plans")
            if plans:
                self.console.set_initial_plans(plans)
                if self.manager and self.manager.has_screen("paywall"):
                    pw = self.manager.get_screen("paywall")
                    if hasattr(pw, "apply_server_plans"):
                        pw.apply_server_plans(plans)

        def on_failure(req, err):
            self._loading = False
            notify.error(str(err))

        api.update_subscription_plans(
            payload=payload,
            on_success=on_success,
            on_failure=on_failure,
        )

    def on_enter(self):
        super().on_enter()
        self.update_screen_background()
        if not api.is_admin():
            notify.error("Доступ только для администратора")
            if self.manager and self.manager.has_screen("home"):
                self.manager.current = "home"
            return

        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.set_custom_title("Тарифы")
            app.top_nav.set_custom_back_callback(self.go_back)

        self.load_current_tariffs()

    def go_back(self, instance=None):
        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.clear_custom_back_callback()
        if self.manager and self.manager.has_screen("admin"):
            self.manager.current = "admin"