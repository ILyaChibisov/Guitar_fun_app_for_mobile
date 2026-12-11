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

logger = screen_logger('Promo')

try:
    from data import load_asset_as_bytes
    HAS_ASSETS = True
except ImportError:
    HAS_ASSETS = False

    def load_asset_as_bytes(name):
        return None


COLOR_SUCCESS = [0.22, 0.90, 0.45, 1.0]
COLOR_ERROR = [0.95, 0.36, 0.36, 1.0]


class PromoScreen(BaseScreen):
    """Экран активации промокода в студийном стиле с поддержкой тем и локализации."""

    PANEL_HEIGHT = dp(248)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = 'promo'
        self.bg_color_inst = None
        self.bg_rect = None
        self.bg_texture = None
        self._status_hide_event = None
        self._is_checking = False

        self.load_background()
        self.init_ui()

        settings_manager.add_theme_listener(self._on_theme_changed)
        settings_manager.add_language_listener(self._on_language_changed)
        logger.info('Экран промокода создан')

    # ============ ФОН И ТЕМЫ ============

    def load_background(self):
        with self.canvas.before:
            self.bg_color_inst = Color(0, 0, 0, 0)
            self.bg_rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_bg, size=self._update_bg)

        try:
            if HAS_ASSETS:
                for name in ("background_jpg", "background", "bg", "BACKGROUND_JPG"):
                    bg_data = load_asset_as_bytes(name)
                    if bg_data:
                        self.bg_texture = CoreImage(BytesIO(bg_data), ext="jpg").texture
                        break
        except Exception as e:
            logger.error(f'Ошибка загрузки фона PromoScreen: {e}')

        self.update_screen_background()

    def _update_bg(self, *args):
        if self.bg_rect:
            self.bg_rect.pos = self.pos
            self.bg_rect.size = self.size

    def update_screen_background(self):
        if not self.bg_color_inst or not self.bg_rect:
            return
        theme_id = settings_manager.theme
        if theme_id == 'green':
            if self.bg_texture:
                self.bg_rect.texture = self.bg_texture
                self.bg_color_inst.rgba = (1, 1, 1, 1)
            else:
                self.bg_rect.texture = None
                self.bg_color_inst.rgba = (0.10, 0.30, 0.20, 1)
        elif theme_id == 'dark':
            self.bg_rect.texture = None
            self.bg_color_inst.rgba = (0.07, 0.07, 0.07, 1)
        else:
            self.bg_rect.texture = None
            self.bg_color_inst.rgba = (0.969, 0.976, 0.969, 1)

    def _on_theme_changed(self, theme_id):
        self.update_theme_colors()

    def _on_language_changed(self, lang_code):
        self.update_language()

    # ============ UI ============

    def init_ui(self):
        top_offset = layout_config.get_top_padding()
        bottom_offset = layout_config.get_bottom_nav_total_height()
        pad_val = layout_config.get_content_padding()
        side_pad = pad_val[0] if isinstance(pad_val, (list, tuple)) else pad_val

        root_box = MDBoxLayout(
            orientation='vertical',
            size_hint=(1, 1),
            spacing=dp(10),
            padding=[side_pad, top_offset + dp(10), side_pad, bottom_offset + dp(10)],
        )

        self.info_card = StudioPromoPanel(height=self.PANEL_HEIGHT)
        self.info_card.padding = [dp(28), dp(22), dp(28), dp(22)]
        self.info_card.spacing = 0

        # Заголовок карточки
        self.info_card.add_widget(Widget(size_hint_y=None, height=dp(10)))

        self.title_label = MDLabel(
            text=get_text("promo_card_title", "Активация промокода"),
            font_size=sp(19),
            halign="center",
            valign="middle",
            max_lines=1,
            size_hint_y=None,
            height=dp(26),
            theme_text_color="Custom",
            bold=True,
        )
        self.info_card.add_widget(self.title_label)

        # Гибкий отступ, опускающий подпись прямо к рамке ввода кода
        self.info_card.add_widget(Widget(size_hint_y=1))

        self.subtitle_label = MDLabel(
            text=get_text("promo_subtitle", "Введите код продления доступа"),
            font_size=sp(13),
            halign="center",
            valign="middle",
            max_lines=1,
            shorten=True,
            shorten_from="right",
            size_hint_y=None,
            height=dp(20),
            theme_text_color="Custom",
        )
        self.info_card.add_widget(self.subtitle_label)

        self.info_card.add_widget(Widget(size_hint_y=None, height=dp(6)))

        # Поле ввода промокода
        self.promo_input = StudioPromoInput(
            hint_text=get_text("promo_hint", "Например: GUITAR20"),
            on_validate=self._activate_promo,
        )
        self.info_card.add_widget(self.promo_input)

        self.info_card.add_widget(Widget(size_hint_y=None, height=dp(8)))

        self.activate_btn = StudioPromoActionButton(
            text=get_text("promo_activate", "Активировать"),
            on_release=self._activate_promo,
        )
        self.info_card.add_widget(self.activate_btn)

        self.info_card.add_widget(Widget(size_hint_y=None, height=dp(4)))

        root_box.add_widget(self.info_card)

        # Подсказки / статус строго ПОД карточкой
        self.status_label = MDLabel(
            text="",
            font_size=sp(13),
            bold=True,
            halign="center",
            valign="middle",
            max_lines=2,
            size_hint_y=None,
            height=dp(24),
            theme_text_color="Custom",
            text_color=COLOR_SUCCESS,
            opacity=0,
        )
        root_box.add_widget(self.status_label)

        root_box.add_widget(Widget(size_hint_y=1))

        self.add_widget(root_box)
        self.update_theme_colors()

    def update_language(self):
        if hasattr(self, 'title_label'):
            self.title_label.text = get_text("promo_card_title", "Активация промокода")
        if hasattr(self, 'subtitle_label'):
            self.subtitle_label.text = get_text("promo_subtitle", "Введите код продления доступа")
        if hasattr(self, 'promo_input'):
            self.promo_input.hint_text = get_text("promo_hint", "Например: GUITAR20")
        if hasattr(self, 'activate_btn') and not self._is_checking:
            self.activate_btn.text = get_text("promo_activate", "Активировать")

    def update_theme_colors(self):
        self.update_screen_background()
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
            return get_text("promo_err_not_found", "Промокод не найден")
        if "expired" in low:
            return get_text("promo_err_expired", "Срок действия промокода истёк")
        if "already" in low or "used" in low or "activated" in low:
            return get_text("promo_err_used", "Промокод уже использован")
        if "limit" in low or "max" in low:
            return get_text("promo_err_limit", "Лимит активаций исчерпан")
        if "unauthorized" in low or "401" in low:
            return get_text("promo_err_auth", "Требуется авторизация")
        if "connection" in low or "timeout" in low or "network" in low:
            return get_text("promo_err_network", "Ошибка подключения к серверу")
        return raw

    # ============ СТАТУС ПОД КАРТОЧКОЙ ============

    def _show_status(self, text: str, color, auto_hide: float = 0.0):
        if self._status_hide_event:
            self._status_hide_event.cancel()
            self._status_hide_event = None

        self.status_label.text = text
        self.status_label.text_color = color
        Animation.cancel_all(self.status_label)
        Animation(opacity=1, duration=0.18, t="out_quad").start(self.status_label)

        if auto_hide > 0:
            self._status_hide_event = Clock.schedule_once(lambda dt: self._hide_status_animated(), auto_hide)

    def _hide_status_animated(self):
        Animation.cancel_all(self.status_label)
        anim_lbl = Animation(opacity=0, duration=0.22, t="out_quad")
        anim_lbl.bind(on_complete=lambda *a: setattr(self.status_label, "text", ""))
        anim_lbl.start(self.status_label)

    def _clear_status(self):
        if self._status_hide_event:
            self._status_hide_event.cancel()
            self._status_hide_event = None
        Animation.cancel_all(self.status_label)
        self.status_label.text = ""
        self.status_label.opacity = 0

    # ============ АКТИВАЦИЯ ============

    def _activate_promo(self, instance=None):
        code = self.promo_input.text.strip().upper()
        if not code:
            self._show_status(
                get_text("promo_err_empty", "Введите промокод"),
                COLOR_ERROR,
                auto_hide=2.5,
            )
            return

        self._clear_status()
        self._is_checking = True
        self.activate_btn.text = get_text("promo_checking", "Проверка...")
        self.activate_btn.disabled = True
        self.promo_input.disabled = True

        def on_success(res):
            self._is_checking = False
            self.activate_btn.text = get_text("promo_activate", "Активировать")
            self.activate_btn.disabled = False
            self.promo_input.disabled = False

            days = res.get("days_added") if isinstance(res, dict) else None
            msg = (res.get("message") if isinstance(res, dict) else None) or get_text(
                "promo_activated", "Промокод активирован"
            )
            days_suffix = get_text("promo_days_suffix", "дн.")
            status_msg = f"{msg} (+{days} {days_suffix})" if days else msg

            self._show_status(status_msg, COLOR_SUCCESS, auto_hide=4.0)
            self.promo_input.text = ""
            self._refresh_user_and_subscription()

        def on_failure(req, err):
            self._is_checking = False
            self.activate_btn.text = get_text("promo_activate", "Активировать")
            self.activate_btn.disabled = False
            self.promo_input.disabled = False

            err_text = self._format_promo_error(err)
            self._show_status(err_text, COLOR_ERROR, auto_hide=4.0)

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
        self.update_theme_colors()
        self.update_language()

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