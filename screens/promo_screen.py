# screens/promo_screen.py
from io import BytesIO

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.widget import Widget

from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel

from api.client import api
from config.layout_config import layout_config
from config.logger_config import screen_logger
from localization import get_text
from promo_utils import (
    StudioPromoActionButton,
    StudioPromoInput,
    StudioPromoPanel,
    get_promo_theme_palette,
)
from screens.base_screen import BaseScreen
from state.settings_state import settings_state as settings_manager
from utils.notifications import notify

logger = screen_logger('Promo')

try:
    from data import load_asset_as_bytes
    HAS_ASSETS = True
except ImportError:
    HAS_ASSETS = False

    def load_asset_as_bytes(name):
        return None


COLOR_SUCCESS = [0.20, 0.85, 0.42, 1.0]
COLOR_ERROR = [0.95, 0.30, 0.30, 1.0]


class PromoScreen(BaseScreen):
    """Экран активации промокода в студийном стиле."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = 'promo'
        self.bg_image = None
        self._status_hide_event = None

        self.init_ui()
        self.load_background()
        logger.info('Экран промокода создан')

    # ============ ФОН ============

    def load_background(self):
        try:
            if HAS_ASSETS:
                for name in ("background_jpg", "background", "bg", "BACKGROUND_JPG"):
                    bg_data = load_asset_as_bytes(name)
                    if bg_data:
                        img = CoreImage(BytesIO(bg_data), ext="jpg")
                        with self.canvas.before:
                            Color(1, 1, 1, 1)
                            self.bg_image = Rectangle(texture=img.texture, pos=self.pos, size=self.size)
                        self.bind(pos=self._update_bg, size=self._update_bg)
                        return
        except Exception as e:
            logger.error(f'Ошибка загрузки фона: {e}')

    def _update_bg(self, *args):
        if self.bg_image:
            self.bg_image.pos = self.pos
            self.bg_image.size = self.size

    # ============ UI ============

    def init_ui(self):
        content = MDBoxLayout(
            orientation='vertical',
            spacing=dp(14),
            size_hint_y=None,
            adaptive_height=True,
            padding=[dp(4), dp(8), dp(4), dp(8)],
        )

        self.info_card = StudioPromoPanel(height=dp(268))

        self.title_label = MDLabel(
            text="Активация промокода",
            font_size=sp(20),
            halign="center",
            valign="middle",
            size_hint_y=None,
            height=dp(30),
            theme_text_color="Custom",
            bold=True,
        )
        self.info_card.add_widget(self.title_label)

        self.subtitle_label = MDLabel(
            text="Введите код для продления доступа",
            font_size=sp(13),
            halign="center",
            valign="middle",
            size_hint_y=None,
            height=dp(24),
            theme_text_color="Custom",
        )
        self.info_card.add_widget(self.subtitle_label)

        self.promo_input = StudioPromoInput(
            hint_text="Например: GUITAR20",
            on_validate=self._activate_promo,
        )
        self.info_card.add_widget(self.promo_input)

        self.status_label = MDLabel(
            text="",
            font_size=sp(12.5),
            halign="center",
            valign="middle",
            size_hint_y=None,
            height=dp(22),
            theme_text_color="Custom",
            text_color=COLOR_SUCCESS,
            opacity=0,
        )
        self.info_card.add_widget(self.status_label)

        self.activate_btn = StudioPromoActionButton(
            text="Активировать",
            on_release=self._activate_promo,
        )
        self.info_card.add_widget(self.activate_btn)

        content.add_widget(self.info_card)
        content.add_widget(Widget(size_hint_y=1))

        self.build_ui(content_widget=content, use_scroll=True)
        self.update_theme_colors()

    def update_theme_colors(self):
        pal = get_promo_theme_palette(settings_manager.theme)
        self.title_label.text_color = pal["text_primary"]
        self.subtitle_label.text_color = pal["text_secondary"]
        if hasattr(self, 'info_card'):
            self.info_card.update_theme_colors()
        if hasattr(self, 'promo_input'):
            self.promo_input.update_theme_colors()
        if hasattr(self, 'activate_btn'):
            self.activate_btn.update_theme_colors()

    def _format_promo_error(self, err) -> str:
        raw = str(err).strip() if err else ""
        low = raw.lower()
        if not raw or "not found" in low or "404" in low or "invalid" in low:
            return "Промокод не найден"
        if "expired" in low:
            return "Срок действия промокода истёк"
        if "already" in low or "used" in low or "activated" in low:
            return "Промокод уже использован"
        if "limit" in low or "max" in low:
            return "Лимит активаций исчерпан"
        if "unauthorized" in low or "401" in low:
            return "Требуется авторизация"
        if "connection" in low or "timeout" in low or "network" in low:
            return "Ошибка подключения к серверу"
        return raw

    # ============ INLINE-СТАТУС ============

    def _show_status(self, text: str, color, auto_hide: float = 0.0):
        if self._status_hide_event:
            self._status_hide_event.cancel()
            self._status_hide_event = None

        self.status_label.text = text
        self.status_label.text_color = color
        Animation(opacity=1, duration=0.15).start(self.status_label)

        if auto_hide > 0:
            self._status_hide_event = Clock.schedule_once(
                lambda dt: Animation(opacity=0, duration=0.25).start(self.status_label),
                auto_hide,
            )

    def _clear_status(self):
        if self._status_hide_event:
            self._status_hide_event.cancel()
            self._status_hide_event = None
        self.status_label.text = ""
        self.status_label.opacity = 0

    # ============ АКТИВАЦИЯ ============

    def _activate_promo(self, instance=None):
        code = self.promo_input.text.strip().upper()
        if not code:
            self._show_status("Введите промокод", COLOR_ERROR, auto_hide=2.5)
            return

        self._clear_status()
        self.activate_btn.text = "Проверка..."
        self.activate_btn.disabled = True
        self.promo_input.disabled = True

        def on_success(res):
            self.activate_btn.text = "Активировать"
            self.activate_btn.disabled = False
            self.promo_input.disabled = False

            days = res.get("days_added") if isinstance(res, dict) else None
            msg = (res.get("message") if isinstance(res, dict) else None) or "Промокод активирован"

            status_msg = f"{msg} (+{days} дн.)" if days else msg
            self._show_status(status_msg, COLOR_SUCCESS, auto_hide=4.0)

            notify.success(status_msg)
            self.promo_input.text = ""
            self._refresh_user_and_subscription()

        def on_failure(req, err):
            self.activate_btn.text = "Активировать"
            self.activate_btn.disabled = False
            self.promo_input.disabled = False

            err_text = self._format_promo_error(err)
            self._show_status(err_text, COLOR_ERROR, auto_hide=4.0)
            notify.error(err_text)

        api.activate_promo(code, on_success=on_success, on_failure=on_failure)

    # ============ ОБНОВЛЕНИЕ ПОДПИСКИ ============

    def _refresh_user_and_subscription(self):
        def _on_user(user):
            api.user_data = user
            self._check_and_show_subscription()

        api.get_current_user(on_success=_on_user)

    def _check_and_show_subscription(self):
        def _on_status(status_data):
            try:
                app = MDApp.get_running_app()
                if app and app.screen_manager and app.screen_manager.has_screen('home'):
                    home = app.screen_manager.get_screen('home')
                    if hasattr(home, 'show_subscription_status'):
                        home.show_subscription_status(status_data)
            except Exception as e:
                logger.debug(f"Не удалось обновить плашку подписки: {e}")

            try:
                app = MDApp.get_running_app()
                if app and app.screen_manager and app.screen_manager.has_screen('profile'):
                    profile = app.screen_manager.get_screen('profile')
                    if hasattr(profile, 'update_ui') and getattr(profile, 'user', None):
                        profile.update_ui()
            except Exception as e:
                logger.debug(f"Не удалось обновить профиль: {e}")

        api.check_subscription(
            on_success=_on_status,
            on_failure=lambda req, err: logger.warning(f"check_subscription: {err}"),
        )

    # ============ ЖИЗНЕННЫЙ ЦИКЛ ============

    def on_leave(self):
        self._clear_status()
        app = MDApp.get_running_app()
        if app and hasattr(app, 'top_nav'):
            try:
                app.top_nav.reset_to_default()
            except Exception:
                pass
        super().on_leave()

    def on_enter(self):
        super().on_enter()
        app = MDApp.get_running_app()
        if app and hasattr(app, 'top_nav') and app.top_nav:
            app.top_nav.set_custom_title(get_text('promo', 'Промокод'))
            app.top_nav.set_custom_back_callback(self.go_back)

    def go_back(self, instance=None):
        app = MDApp.get_running_app()
        if app and hasattr(app, 'top_nav') and app.top_nav:
            app.top_nav.clear_custom_back_callback()
        if hasattr(self, 'manager') and self.manager:
            from state.previous_screen import previous_screen_state
            target = previous_screen_state.get_previous() or 'home'
            if target == self.name or not self.manager.has_screen(target):
                target = 'home'
            self.manager.current = target

