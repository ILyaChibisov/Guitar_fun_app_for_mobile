# screens/paywall_screen.py
"""
Экран оплаты подписки (Paywall) в студийном дизайне GuitarFans.
- 4 тарифа: 1 месяц (199 ₽), 3 месяца (−10%), 6 месяцев (−20%), 1 год (−30%).
- Поддержка тем: green, dark, light.
"""
import threading
from io import BytesIO

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.widget import Widget

from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDFlatButton, MDRaisedButton
from kivymd.uix.dialog import MDDialog
from kivymd.uix.label import MDLabel

from api.client import api
from config.layout_config import layout_config
from config.logger_config import screen_logger
from config.theme import theme
from paywall_utils.paywall_widget import StudioPlanCard, get_paywall_palette
from screens.base_screen import BaseScreen
from state.settings_state import settings_state
from utils.notifications import notify

logger = screen_logger("Paywall")

try:
    from data import load_asset_as_bytes
    HAS_ASSETS = True
except ImportError:
    HAS_ASSETS = False

    def load_asset_as_bytes(name):
        return None


# Линейка тарифов: база 199 ₽/мес, скидки 10%, 15%, 20%
DEFAULT_PLANS = [
    {
        "id": "plan_1m",
        "title": "1 месяц",
        "days": 30,
        "price_rub": 199,
        "old_price_rub": 199,
        "discount_percent": 0,
        "price_per_month": 199,
        "description": "199 ₽/мес • Базовый",
        "popular": False,
    },
    {
        "id": "plan_3m",
        "title": "3 месяца",
        "days": 90,
        "price_rub": 537,
        "old_price_rub": 597,
        "discount_percent": 10,
        "price_per_month": 179,
        "description": "179 ₽/мес • Выгода 60 ₽",
        "popular": False,
    },
    {
        "id": "plan_6m",
        "title": "6 месяцев",
        "days": 180,
        "price_rub": 1015,
        "old_price_rub": 1194,
        "discount_percent": 15,
        "price_per_month": 169,
        "description": "169 ₽/мес • Выгода 179 ₽",
        "popular": False,
    },
    {
        "id": "plan_12m",
        "title": "1 год",
        "days": 365,
        "price_rub": 1910,
        "old_price_rub": 2388,
        "discount_percent": 20,
        "price_per_month": 159,
        "description": "159 ₽/мес • Выгода 478 ₽",
        "popular": True,
    },
]


class PaywallScreen(BaseScreen):
    """Экран оплаты подписки в едином стиле тем GuitarFans."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = "paywall"
        self.bg_color_inst = None
        self.bg_rect = None
        self.bg_texture = None
        self._plans = list(DEFAULT_PLANS)
        self._plan_cards = []
        self._loading = False

        self.load_background()
        self.init_ui()

        settings_state.add_theme_listener(self._on_theme_changed)
        logger.info("PaywallScreen создан")

    # ============ ФОН И ТЕМЫ ============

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
            logger.error(f"Ошибка загрузки фона Paywall: {e}")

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
        self.update_theme_colors()

    def update_theme_colors(self):
        self.update_screen_background()
        pal = get_paywall_palette(settings_state.theme)

        if hasattr(self, "header_label"):
            self.header_label.text_color = pal["text_primary"]

        for card in self._plan_cards:
            card.update_theme_colors()

    # ============ UI ============

    def init_ui(self):
        raw_pad = layout_config.get_content_padding()
        pad_x = raw_pad[0] if isinstance(raw_pad, (list, tuple)) else raw_pad
        top_pad = layout_config.get_top_padding() + dp(14)
        bot_pad = layout_config.get_bottom_nav_total_height() + dp(12)

        root = MDBoxLayout(
            orientation="vertical",
            padding=[pad_x, top_pad, pad_x, bot_pad],
            spacing=dp(14),
        )

        self.header_label = MDLabel(
            text="Выбор тарифного плана",
            font_size=sp(17),
            bold=True,
            max_lines=1,
            halign="center",
            valign="middle",
            size_hint=(1, None),
            height=dp(28),
            theme_text_color="Custom",
        )
        root.add_widget(self.header_label)

        self.plans_box = MDBoxLayout(
            orientation="vertical",
            spacing=dp(12),
            size_hint=(1, None),
            adaptive_height=True,
        )
        root.add_widget(self.plans_box)

        root.add_widget(Widget(size_hint_y=1))

        self.add_widget(root)
        self._render_plans(self._plans)
        self.update_theme_colors()

    # ============ ТАРИФЫ И ЗАГРУЗКА ============

    def _render_plans(self, plans: list):
        self.plans_box.clear_widgets()
        self._plan_cards = []
        for plan in plans:
            card = StudioPlanCard(plan=plan, on_click=self._on_plan_selected)
            self.plans_box.add_widget(card)
            self._plan_cards.append(card)

        def _sync_cards_layout(dt):
            self.plans_box.do_layout()
            for c in self._plan_cards:
                c.do_layout()
                c._redraw_frame()

        Clock.schedule_once(_sync_cards_layout, 0)

    def load_plans(self):
        if self._loading:
            return
        self._loading = True

        def worker():
            try:
                result = api.get_subscription_plans_sync()
            except Exception as e:
                logger.warning(f"Не удалось получить тарифы с сервера: {e}")
                result = None
            Clock.schedule_once(lambda dt: self._on_plans_loaded(result), 0)

        threading.Thread(target=worker, daemon=True).start()

    def _on_plans_loaded(self, result):
        self._loading = False
        if not isinstance(result, dict):
            return
        plans = result.get("plans") or []
        if len(plans) >= 4:
            self._plans = plans
            self._render_plans(self._plans)

    # ============ ПОКУПКА ============

    def _on_plan_selected(self, plan: dict):
        plan_id = plan.get("id")
        title = plan.get("title", "тариф")
        price = plan.get("price_rub", 0)
        days = plan.get("days", 0)

        def confirm(btn):
            dlg.dismiss()
            self._do_purchase(plan_id)

        dlg = MDDialog(
            title=f"Оформить «{title}»?",
            text=(
                f"Сумма к оплате: {price} ₽\n"
                f"Срок действия подписки: {days} дней."
            ),
            buttons=[
                MDFlatButton(text="Отмена", on_release=lambda x: dlg.dismiss()),
                MDRaisedButton(
                    text=f"Оплатить {price} ₽",
                    md_bg_color=theme.PRIMARY,
                    on_release=confirm,
                ),
            ],
        )
        dlg.open()

    def _do_purchase(self, plan_id: str):
        def on_success(res):
            msg = res.get("message", "Подписка активирована")
            notify.success(msg)
            logger.info(f"Покупка подписки: {msg}")
            self._refresh_after_purchase()

        def on_failure(req, err):
            notify.error(str(err))

        api.purchase_subscription(
            plan_id=plan_id,
            on_success=on_success,
            on_failure=on_failure,
        )

    def _refresh_after_purchase(self):
        def _on_user(user):
            if user:
                api.user_data = user

        def _on_status(status_data):
            try:
                app = MDApp.get_running_app()
                if app and app.screen_manager:
                    if app.screen_manager.has_screen("home"):
                        home = app.screen_manager.get_screen("home")
                        if hasattr(home, "show_subscription_status"):
                            home.show_subscription_status(status_data)
                    if app.screen_manager.has_screen("profile"):
                        profile = app.screen_manager.get_screen("profile")
                        if hasattr(profile, "refresh_subscription"):
                            profile.refresh_subscription()
            except Exception as e:
                logger.debug(f"Ошибка обновления UI после покупки: {e}")

            Clock.schedule_once(self._go_home, 0.5)

        api.check_subscription(
            on_success=_on_status,
            on_failure=lambda req, err: Clock.schedule_once(self._go_home, 0.3),
        )

        api.get_current_user(
            on_success=_on_user,
            on_failure=lambda req, err: Clock.schedule_once(self._go_home, 0.3),
        )



    # ============ НАВИГАЦИЯ И ЖИЗНЕННЫЙ ЦИКЛ ============


    def _go_home(self, dt=None):
        if self.manager and self.manager.has_screen("home"):
            self.manager.current = "home"

    def apply_server_plans(self, plans: list):
        """Мгновенно обновляет карточки тарифов из переданного списка."""
        if isinstance(plans, list) and len(plans) >= 4:
            self._plans = list(plans)
            self._render_plans(self._plans)

    def on_pre_enter(self):
        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.set_custom_title("Подписка")

    def on_enter(self):
        super().on_enter()
        self.update_theme_colors()
        self.load_plans()

        app = MDApp.get_running_app()
        if app and hasattr(app, 'top_nav') and app.top_nav:
            app.top_nav.set_custom_title("Подписка")
            app.top_nav.set_custom_back_callback(self.go_back)

    def go_back(self, instance=None):
        app = MDApp.get_running_app()
        if app and hasattr(app, 'top_nav') and app.top_nav:
            app.top_nav.clear_custom_back_callback()
        if self.manager:
            from state.previous_screen import previous_screen_state
            target = getattr(self, '_return_screen', None) or previous_screen_state.get_previous() or 'home'
            self._return_screen = None
            if target == self.name or not self.manager.has_screen(target):
                target = 'home'
            self.manager.current = target
