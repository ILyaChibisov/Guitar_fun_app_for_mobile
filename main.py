# main.py
import os
import sys
import warnings
import traceback
from io import BytesIO

from kivy.core.window import Window
from kivy.utils import platform
from kivy.metrics import dp
from kivy.animation import Animation
from kivy.uix.image import Image
from kivy.uix.behaviors import ButtonBehavior
from kivy.graphics import Color, Rectangle
from kivy.core.image import Image as CoreImage
from kivy.clock import Clock
from kivy.uix.floatlayout import FloatLayout
from kivy.core.text import LabelBase



# Путь к папке с проектом
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FONTS_DIR = os.path.join(BASE_DIR, 'fonts')

font_symbols_path = os.path.join(FONTS_DIR, 'NotoSansSymbols2-Regular.ttf')
font_emoji_path = os.path.join(FONTS_DIR, 'NotoColorEmoji-Regular.ttf')

# Регистрируем шрифты
try:
    if os.path.exists(font_symbols_path):
        LabelBase.register(
            name='NotoSansSymbols2',
            fn_regular=font_symbols_path
        )
    if os.path.exists(font_emoji_path):
        LabelBase.register(
            name='NotoColorEmoji',
            fn_regular=font_emoji_path
        )
except Exception as e:
    print(f"DEBUG: ❌ ОШИБКА при регистрации шрифтов: {e}")

from kivymd.font_definitions import theme_font_styles

# --- ПРИНУДИТЕЛЬНАЯ ПОДМЕНА ШРИФТА В KIVYMD 1.2.0 ---
try:
    for style_dict in theme_font_styles:
        if "font-name" in style_dict and style_dict["font-name"] == "Roboto":
            style_dict["font-name"] = "NotoSansSymbols2"
except Exception as e:
    print(f"DEBUG: ⚠️ Не удалось применить шрифт глобально: {e}")

import kivy
kivy.require('2.3.0')

# Настройка звука для всех платформ (включая Android)
os.environ['KIVY_AUDIO'] = 'sdl2'

from kivy.resources import resource_add_path
for _p in (BASE_DIR, FONTS_DIR, os.path.join(BASE_DIR, 'assets'), os.path.join(BASE_DIR, 'images')):
    if os.path.isdir(_p):
        resource_add_path(_p)
# ============ ФУНКЦИЯ ДЛЯ ПУТЕЙ К ЗВУКАМ (ANDROID/ПК) ============
def get_sound_path(filename):
    base_dir = os.path.dirname(os.path.abspath(__file__))

    if platform == 'android':
        possible_paths = [
            os.path.join(base_dir, 'sounds', filename),
            os.path.join(base_dir, 'assets', 'sounds', filename),
            os.path.join(base_dir, filename),
            os.path.join('/sdcard', 'sounds', filename),
        ]
        for path in possible_paths:
            if os.path.exists(path):
                return path
        return os.path.join(base_dir, filename)
    else:
        pc_path = os.path.join(base_dir, 'sounds', filename)
        if os.path.exists(pc_path):
            return pc_path
        return os.path.join(base_dir, filename)


# ============ ОБРАБОТКА НЕПЕРЕХВАЧЕННЫХ ОШИБОК ============
def handle_exception(exc_type, exc_value, exc_traceback):
    error_msg = ''.join(traceback.format_exception(exc_type, exc_value, exc_traceback))
    print("=" * 50)
    print("FATAL ERROR:")
    print(error_msg)
    print("=" * 50)

    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:
        pass

    try:
        from kivy.logger import Logger
        Logger.error(f"FATAL ERROR:\n{error_msg}")
    except Exception:
        pass

    if hasattr(sys, '__excepthook__'):
        sys.__excepthook__(exc_type, exc_value, exc_traceback)


sys.excepthook = handle_exception

# ============ ПРЕДУПРЕЖДЕНИЯ ============
warnings.filterwarnings("ignore", category=Warning)
try:
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
except ImportError:
    pass


# ============ НАСТРОЙКА ОКНА (БЕЗ ЧЁРНОГО ЭКРАНА) ============
def _get_early_clearcolor():
    try:
        import json
        cfg_path = os.path.join(BASE_DIR, 'cache', 'user_settings.json')
        if os.path.exists(cfg_path):
            with open(cfg_path, 'r', encoding='utf-8') as f:
                theme = json.load(f).get('theme', 'green')
            if theme == 'light':
                return (0.969, 0.976, 0.969, 1)
            if theme == 'dark':
                return (0.07, 0.07, 0.07, 1)
    except Exception:
        pass
    return (0.06, 0.22, 0.15, 1)


Window.clearcolor = _get_early_clearcolor()

if platform == 'android':
    Window.fullscreen = False
else:
    Window.borderless = False
    Window.size = (400, 750)
    Window.top = 50
    Window.left = 50

from config.logger_config import setup_logging, app_logger
setup_logging(level='debug')

from kivymd.app import MDApp
from kivymd.uix.floatlayout import MDFloatLayout
from kivymd.uix.button import MDIconButton

from config.app_config import config
from utils.notifications import notify
from state.settings_state import settings_state

MDIconButton.ripple_scale = 0
MDIconButton.ripple_alpha = 0

try:
    from data import load_asset_as_bytes
    HAS_ASSETS = True
except ImportError as e:
    HAS_ASSETS = False
    print(f"⚠️ Модуль ассетов не найден: {e}")

logger = app_logger()


def check_audio_support():
    try:
        from kivy.core.audio import SoundLoader
        logger.info("✅ SoundLoader доступен")
        return True
    except Exception as e:
        logger.warning(f"⚠️ Звук может не работать: {e}")
    return False


def _to_java_int(argb_hex):
    """Преобразует беззнаковый 0xAARRGGBB в знаковый 32-битный int для Java/pyjnius."""
    return argb_hex - 0x100000000 if argb_hex >= 0x80000000 else argb_hex


def update_android_system_bars(theme_id):
    """Окрашивает верхний статус-бар и нижнюю системную панель Android/Xiaomi под текущую тему."""
    if platform != 'android':
        return

    try:
        from android import mActivity
        from android.runnable import run_on_ui_thread
        from jnius import autoclass

        @run_on_ui_thread
        def _apply_bars():
            try:
                View = autoclass('android.view.View')
                WindowManager = autoclass('android.view.WindowManager$LayoutParams')
                Build = autoclass('android.os.Build')

                window = mActivity.getWindow()
                decorView = window.getDecorView()

                if Build.VERSION.SDK_INT >= 28:
                    try:
                        lp = window.getAttributes()
                        lp.layoutInDisplayCutoutMode = 1
                        window.setAttributes(lp)
                    except Exception:
                        pass

                window.clearFlags(WindowManager.FLAG_FULLSCREEN)
                window.clearFlags(WindowManager.FLAG_TRANSLUCENT_STATUS)
                window.clearFlags(WindowManager.FLAG_TRANSLUCENT_NAVIGATION)
                window.addFlags(WindowManager.FLAG_FORCE_NOT_FULLSCREEN)
                window.addFlags(WindowManager.FLAG_DRAWS_SYSTEM_BAR_BACKGROUNDS)

                if Build.VERSION.SDK_INT >= 29:
                    try:
                        window.setNavigationBarContrastEnforced(False)
                        window.setStatusBarContrastEnforced(False)
                    except Exception:
                        pass

                if theme_id == 'light':
                    status_color = _to_java_int(0xFFF2F7F4)
                    nav_color = _to_java_int(0xFFF2F7F4)
                    use_dark_icons = True
                elif theme_id == 'dark':
                    status_color = _to_java_int(0xFF141417)
                    nav_color = _to_java_int(0xFF141417)
                    use_dark_icons = False
                else:  # green
                    status_color = _to_java_int(0xFF0A2E20)
                    nav_color = _to_java_int(0xFF061E14)
                    use_dark_icons = False

                window.setStatusBarColor(status_color)
                window.setNavigationBarColor(nav_color)

                manufacturer = Build.MANUFACTURER.lower()
                if "xiaomi" in manufacturer:
                    try:
                        miui_flags = (0x10 | 0x40) if use_dark_icons else 0
                        window.setExtraFlags(miui_flags, 0x10 | 0x40)
                    except Exception:
                        pass

                flags = View.SYSTEM_UI_FLAG_VISIBLE
                if use_dark_icons:
                    if Build.VERSION.SDK_INT >= 23:
                        flags |= View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR
                    if Build.VERSION.SDK_INT >= 26:
                        flags |= View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR
                else:
                    if Build.VERSION.SDK_INT >= 23:
                        flags &= ~View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR
                    if Build.VERSION.SDK_INT >= 26:
                        flags &= ~View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR

                decorView.setSystemUiVisibility(flags)

                if Build.VERSION.SDK_INT >= 30:
                    try:
                        insets_controller = window.getInsetsController()
                        if insets_controller is not None:
                            mask = 8 | 16
                            appearance = mask if use_dark_icons else 0
                            insets_controller.setSystemBarsAppearance(appearance, mask)
                    except Exception:
                        pass

            except Exception as inner_e:
                logger.error(f"❌ Ошибка применения цветов системных панелей: {inner_e}", exc_info=True)

        _apply_bars()
    except Exception as e:
        logger.error(f"❌ Ошибка доступа к Android Window: {e}")


class RootWidget(MDFloatLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bg_image = None
        self.bg_rect = None
        self.size_hint = (1, 1)
        self.padding = [0, 0, 0, 0]

        self._init_canvas()
        self.load_background()
        self.apply_theme(settings_state.theme)
        logger.info("RootWidget создан")

    def _init_canvas(self):
        with self.canvas.before:
            self.bg_color = Color(0.05, 0.05, 0.05, 1)
            self.bg_rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_rect, size=self._update_rect)

    def _update_rect(self, *args):
        if self.bg_rect:
            self.bg_rect.pos = self.pos
            self.bg_rect.size = self.size
        if self.bg_image:
            self.bg_image.pos = self.pos
            self.bg_image.size = self.size

    def load_background(self):
        if not HAS_ASSETS:
            return
        if getattr(self, 'bg_image', None) is not None:
            return
        try:
            asset_names = ["background_jpg", "background", "bg", "BACKGROUND_JPG"]
            bg_data = None
            for name in asset_names:
                bg_data = load_asset_as_bytes(name)
                if bg_data:
                    logger.info(f"Фон загружен из ассета: {name}")
                    break
            if bg_data:
                img = CoreImage(BytesIO(bg_data), ext="jpg")
                with self.canvas.before:
                    self.img_color = Color(1, 1, 1, 1)
                    self.bg_image = Rectangle(texture=img.texture, pos=self.pos, size=self.size)
                self._update_rect()
        except Exception as e:
            logger.error(f'Ошибка загрузки фона: {e}')

    def apply_theme(self, theme_id):
        logger.info(f"🖼️ Применение фона для темы: {theme_id}")
        self.canvas.before.clear()
        self.bg_image = None
        self.img_color = None

        if theme_id == "dark":
            with self.canvas.before:
                self.bg_color = Color(0.07, 0.07, 0.07, 1)
                self.bg_rect = Rectangle(pos=self.pos, size=self.size)
            self._update_rect()
        elif theme_id == "light":
            with self.canvas.before:
                self.bg_color = Color(0.969, 0.976, 0.969, 1)
                self.bg_rect = Rectangle(pos=self.pos, size=self.size)
            self._update_rect()
        else:  # green
            with self.canvas.before:
                self.bg_color = Color(0, 0, 0, 0)
                self.bg_rect = Rectangle(pos=self.pos, size=self.size)
            self._update_rect()
            self.load_background()


class GuitarFansApp(MDApp):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.title = "GuitarFans"
        self.screen_manager = None
        self.bottom_nav = None
        self.top_nav = None
        self.sidebar = None
        self.blocking_layer = None
        self.current_auth_modal = None
        self.is_auth_blocking = False
        self._bottom_nav_visible = False
        self._favorites_preloaded = False
        self.splash_screen = None
        self._components_created = False
        self._subscription_listener = None
        self._paywall_modal = None
        self._paywall_modal_shown_for_exhausted = False
        self._subscription_poll_event = None
        self._offline_notified = False

        settings_file = os.path.join(config.CACHE_DIR, 'user_settings.json')
        settings_state.load(settings_file)

        logger.info('🎸 ' + '=' * 50)
        logger.info(f'🎸 ЗАПУСК GuitarFans v{config.VERSION}')
        logger.info(f'🎸 Платформа: {platform}')
        logger.info(f'🎸 Тема: {settings_state.theme}')
        logger.info(f'🎸 Язык: {settings_state.language}')
        logger.info('🎸 ' + '=' * 50)

    # ============ ПРИМЕНЕНИЕ ГЛОБАЛЬНЫХ НАСТРОЕК ============
    def apply_theme(self, theme_id):
        logger.info(f"🎨 apply_theme({theme_id})")
        update_android_system_bars(theme_id)

        if self.root:
            try:
                self.root.apply_theme(theme_id)
            except Exception as e:
                logger.error(f"root.apply_theme: {e}")

        if self.top_nav:
            try:
                self.top_nav.update_theme_colors()
            except Exception as e:
                logger.debug(f"top_nav theme: {e}")

        if self.bottom_nav:
            try:
                self.bottom_nav.update_theme_colors()
            except Exception as e:
                logger.debug(f"bottom_nav theme: {e}")

        if self.screen_manager:
            current = self.screen_manager.current_screen
            if current and hasattr(current, 'update_theme_colors'):
                try:
                    current.update_theme_colors()
                    if hasattr(current, '_applied_theme_version'):
                        current._applied_theme_version = settings_state.theme_version
                except Exception as e:
                    logger.debug(
                        f"current.update_theme_colors ({getattr(current, 'name', '?')}): {e}"
                    )

    def apply_language(self, lang_code):
        logger.info(f"🌐 apply_language({lang_code})")

        if self.top_nav and self.screen_manager:
            try:
                self.top_nav.update_title(self.screen_manager.current)
            except Exception as e:
                logger.debug(f"top_nav title: {e}")

        if self.bottom_nav:
            try:
                self.bottom_nav.update_language()
            except Exception as e:
                logger.debug(f"bottom_nav lang: {e}")

        if self.screen_manager:
            current = self.screen_manager.current_screen
            if current and hasattr(current, 'update_language'):
                try:
                    current.update_language()
                    if hasattr(current, '_applied_language_version'):
                        current._applied_language_version = settings_state.language_version
                except Exception as e:
                    logger.debug(
                        f"current.update_language ({getattr(current, 'name', '?')}): {e}"
                    )

    # ============ АВТОРИЗАЦИЯ ============
    def set_blocking(self, blocked):
        logger.info(f"set_blocking вызван: blocked={blocked}")
        self.is_auth_blocking = blocked
        if self.blocking_layer:
            self.blocking_layer.set_active(blocked)

    def open_profile(self, instance=None):
        from api.client import api

        if self.screen_manager:
            current_screen = self.screen_manager.current_screen

            if api.is_authenticated():
                if 'profile' in self.screen_manager.screen_names:
                    self.screen_manager.current = 'profile'
            else:
                self._show_auth_modal_on_screen(current_screen)

    def _show_auth_modal_on_screen(self, screen):
        # Не открываем окно авторизации, пока идёт загрузка SplashScreen
        if self.splash_screen is not None:
            Clock.schedule_once(lambda dt: self._show_auth_modal_on_screen(screen), 0.5)
            return

        from screens.components.auth_modal import AuthModal

        if self.current_auth_modal:
            return

        self.current_auth_modal = AuthModal(
            parent_screen=screen,
            on_close=self._on_auth_modal_close,
            on_login_success=self._on_auth_success
        )
        self.current_auth_modal.open()

    def _on_auth_modal_close(self):
        logger.info("Модальное окно закрыто")
        if self.blocking_layer:
            self.blocking_layer.clear_modal_widget()
        self.current_auth_modal = None
        self.set_blocking(False)

    def _on_auth_success(self, provider=None):
        from api.client import api

        logger.info(f"Авторизация успешна: {provider}")
        settings_state.set_authenticated(True)

        if self.blocking_layer:
            self.blocking_layer.clear_modal_widget()

        self.current_auth_modal = None
        self.set_blocking(False)

        if api.access_token:
            api.get_current_user(
                on_success=self._on_user_data_loaded,
                on_failure=lambda req, err: None
            )

        Clock.schedule_once(lambda dt: self._poll_subscription(0), 0.5)
        Clock.schedule_once(self._refresh_current_screen, 0.3)
        Clock.schedule_once(lambda dt: self._update_sidebar(), 0.5)

    def _on_user_data_loaded(self, user):
        from api.client import api

        api.user_data = user
        username = user.get('username', 'Гость')
        logger.info(f"Данные пользователя загружены: {username}")

        Clock.schedule_once(lambda dt: self._preload_favorites(), 0.5)
        Clock.schedule_once(lambda dt: self._update_sidebar(), 0.3)

    def _update_sidebar(self):
        if self.sidebar:
            self.sidebar.update_user_info()

    def _refresh_current_screen(self, dt):
        if self.screen_manager:
            current_screen = self.screen_manager.current_screen
            if current_screen:
                screen_name = current_screen.name
                logger.info(f"Обновление экрана после авторизации: {screen_name}")

                if hasattr(current_screen, 'on_login_success'):
                    current_screen.on_login_success()
                elif screen_name == 'favorites' and hasattr(current_screen, 'refresh_favorites'):
                    current_screen.refresh_favorites()

            if self.screen_manager.has_screen('home'):
                home_screen = self.screen_manager.get_screen('home')
                if hasattr(home_screen, 'on_login_success'):
                    home_screen.on_login_success()

    def _preload_favorites(self):
        from api.client import api

        if self._favorites_preloaded:
            return
        if not api.is_authenticated():
            logger.info("ℹ️ Пользователь не авторизован, предзагрузка избранного пропущена")
            return

        logger.info("🔄 Фоновая предзагрузка избранного...")
        api.get_favorites(
            on_success=self._on_favorites_preloaded,
            on_failure=lambda req, err: logger.warning(f"⚠️ Предзагрузка избранного не удалась: {err}"),
            force_refresh=False
        )

    def _on_favorites_preloaded(self, favorites):
        self._favorites_preloaded = True
        logger.info(f"✅ Избранное предзагружено: {len(favorites)} песен")

    # ============ УПРАВЛЕНИЕ ИЗБРАННЫМ ИЗ TOPNAV ============
    def toggle_favorite_from_top_nav(self):
        if not self.screen_manager:
            return
        current_screen = self.screen_manager.current_screen

        if hasattr(current_screen, 'toggle_favorite') and callable(current_screen.toggle_favorite):
            current_screen.toggle_favorite()

    def _on_favorite_toggled(self, screen, new_state):
        screen.is_favorite = new_state

        if new_state:
            notify.success("Добавлено в избранное")
        else:
            notify.info("Удалено из избранного")

        if self.top_nav:
            self.top_nav._update_favorite_icon()

    # ============ ПОДПИСКА ============
    def _poll_subscription(self, dt):
        from api.client import api
        from state.subscription_state import subscription_state

        if not api.access_token or subscription_state.is_admin:
            return

        def _on_status(status_data):
            self._offline_notified = False
            logger.info(f"📊 poll: получен статус {status_data}")
            subscription_state.update_from_response(status_data, api.user_data)

        def _on_fail(req, err):
            logger.warning(f"📊 poll: ошибка {err}")
            err_str = str(err).lower()
            is_network_err = any(
                k in err_str for k in (
                    "connection", "timeout", "nameresolution",
                    "failed to establish", "network", "unreachable", "unknown"
                )
            )
            if is_network_err and not self._offline_notified:
                self._offline_notified = True
                notify.warning("Отсутствует интернет-соединение")

        api.check_subscription(on_success=_on_status, on_failure=_on_fail)

    def _start_subscription_poller(self):
        if self._subscription_poll_event:
            return
        self._subscription_poll_event = Clock.schedule_interval(self._poll_subscription, 30)
        logger.info("🔄 Запущен периодический опрос подписки (30 сек)")

    def _on_subscription_snapshot(self, snapshot: dict):
        status = snapshot.get("status")
        days_left = snapshot.get("days_left", 0)
        is_admin = snapshot.get("is_admin", False)

        from utils.subscription_warnings import subscription_warnings

        if is_admin or status == "unlimited":
            self._close_paywall_modal()
            return

        try:
            if self.screen_manager and self.screen_manager.has_screen('home'):
                home = self.screen_manager.get_screen('home')
                if hasattr(home, 'show_subscription_status'):
                    Clock.schedule_once(
                        lambda dt, s=snapshot: home.show_subscription_status(s), 0
                    )
        except Exception as e:
            logger.debug(f"home.show_subscription_status: {e}")

        if status == "exhausted":
            self._show_paywall_modal(can_dismiss=False)
            return

        if status == "active":
            self._close_paywall_modal()
            if 0 < days_left <= 3:
                subscription_warnings.maybe_show_days_warning(days_left)

    def _show_paywall_modal(self, can_dismiss=False):
        if self._paywall_modal:
            return

        if not self.screen_manager:
            Clock.schedule_once(lambda dt: self._show_paywall_modal(can_dismiss), 0.5)
            return

        try:
            from screens.components.subscription_paywall_modal import SubscriptionPaywallModal
        except Exception as e:
            logger.error(f"🚧 Ошибка импорта SubscriptionPaywallModal: {e}", exc_info=True)
            return

        def _go_paywall():
            self._close_paywall_modal()
            if self.screen_manager and self.screen_manager.has_screen('paywall'):
                self.screen_manager.current = 'paywall'

        def _go_promo():
            self._close_paywall_modal()
            if self.screen_manager and self.screen_manager.has_screen('promo'):
                self.screen_manager.current = 'promo'

        def _go_logout():
            self._close_paywall_modal()
            self._logout_and_open_auth()

        try:
            self._paywall_modal = SubscriptionPaywallModal(
                can_dismiss=can_dismiss,
                on_paywall=_go_paywall,
                on_promo=_go_promo,
                on_logout=_go_logout,
                on_dismiss=lambda: setattr(self, '_paywall_modal', None),
            )
            self._paywall_modal.open()
        except Exception as e:
            logger.error(f"🚧 Ошибка при показе модалки: {e}", exc_info=True)
            self._paywall_modal = None

    def _close_paywall_modal(self):
        if self._paywall_modal:
            try:
                self._paywall_modal.dismiss()
            except Exception:
                pass
            self._paywall_modal = None

    def _show_paywall(self):
        if self.screen_manager and self.screen_manager.has_screen('paywall'):
            self.screen_manager.current = 'paywall'
        else:
            notify.warning("Экран оплаты временно недоступен")

    def _on_logout_done(self):
        from state.subscription_state import subscription_state

        try:
            subscription_state.reset()
        except Exception as e:
            logger.error(f"subscription_state.reset: {e}")

        self._close_paywall_modal()

    def _logout_and_open_auth(self):
        from api.client import api

        try:
            api._clear_tokens()
        except Exception as e:
            logger.error(f"_clear_tokens: {e}")

        api.user_data = None
        settings_state.set_authenticated(False)
        self._on_logout_done()

        if self.screen_manager and self.screen_manager.has_screen('home'):
            self.screen_manager.current = 'home'

        Clock.schedule_once(lambda dt: self._update_sidebar(), 0.2)
        Clock.schedule_once(lambda dt: self.open_profile(), 0.4)

    # ============ BUILD ============
    def build(self):
        logger.debug('Создание интерфейса...')

        if platform == 'android':
            try:
                from android import mActivity
                window = mActivity.getWindow()
                window.setSoftInputMode(0x00000020)
                logger.info("⌨️ Android: клавиатура настроена в режиме PAN")
            except Exception as e:
                logger.error(f"Ошибка настройки клавиатуры: {e}")

        self.theme_cls.primary_palette = "Teal"
        self.theme_cls.primary_hue = "300"
        self.theme_cls.material_style = "M3"

        saved_theme = settings_state.theme
        saved_language = settings_state.language

        if saved_theme == "dark":
            self.theme_cls.theme_style = "Dark"
        else:
            self.theme_cls.theme_style = "Light"

        if saved_theme == "green":
            self.theme_cls.primary_palette = "Teal"
        elif saved_theme == "light":
            self.theme_cls.primary_palette = "Gray"

        logger.info(f"⚙️ Загружены настройки: тема={saved_theme}, язык={saved_language}")

        self.root = RootWidget()


        def _mount_splash(dt):
            try:
                from screens.splash_screen import SplashScreen
                self.splash_screen = SplashScreen(
                    on_complete=self._on_splash_complete,
                    size_hint=(1, 1),
                    pos_hint={'x': 0, 'y': 0},
                )
                self.root.add_widget(self.splash_screen)
                logger.info("✅ SplashScreen создан и добавлен")
            except Exception as e:
                logger.error(f"❌ Ошибка создания SplashScreen: {e}", exc_info=True)
                self._components_created = True
                self._create_app_components()
                self._show_app_components()

            Clock.schedule_once(self._preload_app, 0.1)

        Clock.schedule_once(_mount_splash, 0.05)

        try:
            from utils.icon_cache import preload_icons
            preload_icons()
            logger.info("🚀 Запущена предзагрузка иконок")
        except ImportError:
            logger.warning("⚠️ Модуль icon_cache не найден")

        return self.root



    def _preload_app(self, dt):
        logger.info("🔄 Запуск фонового импорта модулей без блокировки анимации...")
        from screens.manager import background_import_modules, iter_setup_screen_manager

        def _on_modules_imported():
            logger.info("📦 Модули импортированы в фоне, создаём виджеты экранов по кадрам...")
            loader_gen = iter_setup_screen_manager()

            def _next_screen_step(dt_step):
                try:
                    sm, step_name = next(loader_gen)
                    if step_name.startswith('import:'):
                        sm, step_name = next(loader_gen)
                    if self.screen_manager is None:
                        self.screen_manager = sm
                        self.screen_manager.md_bg_color = [0, 0, 0, 0]
                    if step_name == 'home':
                        self.screen_manager.current = 'home'
                    Clock.schedule_once(_next_screen_step, 0.10)
                except StopIteration:
                    Clock.schedule_once(_build_nav_step, 0.08)

            def _build_nav_step(dt_nav):
                from screens.components.bottom_nav import BottomNav
                from screens.components.top_nav import TopNav

                self.top_nav = TopNav(self.screen_manager)
                self.top_nav.set_app(self)
                self.top_nav.size_hint = (1, None)
                self.top_nav.pos_hint = {'top': 1}
                self.top_nav.update_title('home')
                self.top_nav._update_left_button('home')
                self.top_nav._update_right_buttons('home')

                self.bottom_nav = BottomNav(self.screen_manager)
                self.bottom_nav.pos_hint = {'y': 0}

                Clock.schedule_once(_build_sidebar_step, 0.06)

            def _build_sidebar_step(dt_sb):
                from screens.components.sidebar import Sidebar
                from screens.components.blocking_layer import BlockingLayer

                self.sidebar = Sidebar(self.screen_manager)
                self.sidebar.close()

                self.blocking_layer = BlockingLayer()
                self.blocking_layer.opacity = 0
                self.blocking_layer.disabled = True

                Clock.schedule_once(_preload_panel_step, 0.06)

            def _preload_panel_step(dt_p):
                try:
                    from screens.songs.base_song_detail_screen import preload_panel_textures
                    preload_panel_textures()
                except Exception as e:
                    logger.warning(f"⚠️ Ошибка предзагрузки панелей: {e}")
                Clock.schedule_once(_preload_chords_step, 0.06)

            def _preload_chords_step(dt_c):
                try:
                    from screens.chords.base_chords_screen import preload_chords_textures
                    preload_chords_textures()
                    if self.screen_manager and self.screen_manager.has_screen('chords'):
                        chords_scr = self.screen_manager.get_screen('chords')
                        if not chords_scr._data_loaded:
                            chords_scr.scan_chords()
                except Exception as e:
                    logger.warning(f"⚠️ Ошибка предзагрузки аккордов: {e}")

                self._components_created = True
                Clock.schedule_once(lambda _dt: self._preload_favorites(), 0.1)
                logger.info("✅ Все экраны, текстуры и стартовый аккорд прогружены")

                if self.splash_screen:
                    self.splash_screen.start_countdown(0.6)

            Clock.schedule_once(_next_screen_step, 0.05)

        background_import_modules(on_done=_on_modules_imported)

    def _create_app_components(self):
        logger.info("📦 Создание компонентов приложения...")
        from screens.manager import setup_screen_manager
        from screens.components.bottom_nav import BottomNav
        from screens.components.top_nav import TopNav
        from screens.components.sidebar import Sidebar
        from screens.components.blocking_layer import BlockingLayer

        self.screen_manager = setup_screen_manager()
        self.screen_manager.current = 'home'
        self.screen_manager.md_bg_color = [0, 0, 0, 0]

        self.top_nav = TopNav(self.screen_manager)
        self.top_nav.set_app(self)
        self.top_nav.size_hint = (1, None)
        self.top_nav.pos_hint = {'top': 1}
        self.top_nav.update_title('home')
        self.top_nav._update_left_button('home')
        self.top_nav._update_right_buttons('home')

        self.bottom_nav = BottomNav(self.screen_manager)
        self.bottom_nav.pos_hint = {'y': 0}

        self.sidebar = Sidebar(self.screen_manager)
        self.sidebar.close()

        self.blocking_layer = BlockingLayer()
        self.blocking_layer.opacity = 0
        self.blocking_layer.disabled = True

        logger.info("✅ Все компоненты созданы")

    def _show_app_components(self):
        from api.network_handler import network_manager

        logger.info("🎬 Показываем компоненты приложения")
        self.root.add_widget(self.screen_manager)
        self.root.add_widget(self.bottom_nav)
        self.root.add_widget(self.top_nav)
        self.root.add_widget(self.sidebar)
        self.root.add_widget(self.blocking_layer)

        settings_state.add_theme_listener(self._on_theme_changed_hot)
        settings_state.add_language_listener(self._on_language_changed_hot)

        from state.subscription_state import subscription_state
        self._subscription_listener = self._on_subscription_snapshot
        subscription_state.add_listener(self._subscription_listener)

        if subscription_state.status:
            snapshot = {
                "status": subscription_state.status,
                "days_left": subscription_state.days_left,
                "seconds_left": subscription_state.seconds_left,
                "is_admin": subscription_state.is_admin,
                "subscription_end_date": subscription_state.subscription_end_date,
            }
            Clock.schedule_once(
                lambda dt, s=snapshot: self._on_subscription_snapshot(s), 0.3
            )

        Clock.schedule_once(lambda dt: self._poll_subscription(0), 0.5)
        network_manager.start_monitoring()

        Window.bind(on_resize=self.on_window_resize)
        Window.bind(on_keyboard=self._on_keyboard)
        Window.bind(on_focus=self._on_window_focus)

        Clock.schedule_once(lambda dt: self._update_sidebar(), 0.3)

        if self.screen_manager and self.screen_manager.has_screen('home'):
            home_screen = self.screen_manager.get_screen('home')
            if hasattr(home_screen, '_check_auth'):
                Clock.schedule_once(lambda dt: home_screen._check_auth(0), 0.2)

        logger.info("✅ Компоненты приложения показаны")

    def _on_theme_changed_hot(self, theme_id):
        update_android_system_bars(theme_id)

        if self.root:
            try:
                self.root.apply_theme(theme_id)
            except Exception as e:
                logger.debug(f"root theme: {e}")

        if self.top_nav:
            try:
                self.top_nav.update_theme_colors()
            except Exception as e:
                logger.debug(f"top_nav theme: {e}")

        if self.bottom_nav:
            try:
                self.bottom_nav.update_theme_colors()
            except Exception as e:
                logger.debug(f"bottom_nav theme: {e}")

    def _on_language_changed_hot(self, lang_code):
        if self.top_nav and self.screen_manager:
            try:
                self.top_nav.update_title(self.screen_manager.current)
            except Exception as e:
                logger.debug(f"top_nav title: {e}")

        if self.bottom_nav:
            try:
                self.bottom_nav.update_language()
            except Exception as e:
                logger.debug(f"bottom_nav lang: {e}")

    def _on_splash_complete(self):
        logger.info("🎬 Сплеш-скрин завершён, показываем приложение")

        if not self._components_created:
            self._create_app_components()
            self._components_created = True

        self._show_app_components()

        update_android_system_bars(settings_state.theme)
        Clock.schedule_once(lambda dt: update_android_system_bars(settings_state.theme), 0.3)

        if self.splash_screen and self.splash_screen.parent:
            self.root.remove_widget(self.splash_screen)
            self.splash_screen = None
            self.root.opacity = 1

        if platform == 'android':
            def _req_perms(dt):
                try:
                    from android.permissions import request_permissions, Permission
                    request_permissions([
                        Permission.INTERNET,
                        Permission.ACCESS_NETWORK_STATE,
                        Permission.ACCESS_WIFI_STATE,
                        Permission.MODIFY_AUDIO_SETTINGS,
                        Permission.READ_EXTERNAL_STORAGE,
                        Permission.WRITE_EXTERNAL_STORAGE,
                    ])
                    logger.info("✅ Разрешения Android запрошены после сплеша")
                except Exception as e:
                    logger.error(f"❌ Ошибка запроса разрешений: {e}")

            Clock.schedule_once(_req_perms, 0.4)

        logger.info("✅ Приложение полностью загружено")

    # ============ ОБРАБОТЧИКИ ============
    def _on_settings_press(self, *args):
        logger.info("⚙️ Нажата иконка настроек → открываем Sidebar")

    def _on_window_focus(self, window, focus):
        if focus and platform == 'android':
            update_android_system_bars(settings_state.theme)
            Clock.schedule_once(lambda dt: update_android_system_bars(settings_state.theme), 0.15)

    def on_window_resize(self, window, width, height):
        from config.layout_config import layout_config

        logger.info(f"🔄 Поворот экрана: {width}x{height}")

        if platform == 'android':
            update_android_system_bars(settings_state.theme)

        layout_config.force_update()

        Clock.schedule_once(lambda dt: self._reload_nav_bars(), 0.1)
        Clock.schedule_once(lambda dt: self._reload_content_screens(), 0.2)

    def _reload_nav_bars(self):
        if hasattr(self, 'bottom_nav') and self.bottom_nav:
            self.bottom_nav.reload_config()

        if hasattr(self, 'top_nav') and self.top_nav:
            if hasattr(self.top_nav, 'reload_config'):
                self.top_nav.reload_config()

    def _reload_content_screens(self):
        if hasattr(self, 'screen_manager') and self.screen_manager:
            current_screen = self.screen_manager.current_screen
            if hasattr(current_screen, 'on_orientation_changed'):
                current_screen.on_orientation_changed()

    def open_support(self, instance=None):
        notify.info("Поддержка будет доступна в следующей версии")

    def change_language(self, lang_code):
        logger.info(f"Смена языка на: {lang_code}")

    # ============ ЖИЗНЕННЫЙ ЦИКЛ ============
    def on_start(self):
        from api.client import api
        logger.info('Приложение GuitarFans запущено')
        update_android_system_bars(settings_state.theme)
        check_audio_support()

        if api.access_token:
            logger.info("📊 on_start: форсированная проверка подписки")
            self._poll_subscription(0)
        self._start_subscription_poller()

        Clock.schedule_once(lambda dt: self._preload_favorites(), 1.0)
        Clock.schedule_once(lambda dt: self._update_sidebar(), 0.5)

        if HAS_ASSETS:
            try:
                from data import Assets
                assets_list = Assets.list_assets()
                logger.info(f'📦 Загружено ассетов: {len(assets_list)}')
            except Exception as e:
                logger.error(f'Ошибка получения списка ассетов: {e}')

    def on_pause(self):
        logger.debug('Приложение свернуто')
        try:
            settings_state.flush()
        except Exception as e:
            logger.error(f"flush on_pause: {e}")
        return True

    def on_resume(self):
        from api.client import api

        logger.debug('Приложение восстановлено')
        update_android_system_bars(settings_state.theme)

        try:
            api.reset_session()
            logger.info("🔌 Пул соединений API сброшен после resume")
        except Exception as e:
            logger.error(f"reset_session on_resume: {e}")

        Clock.schedule_once(self._delayed_session_reset, 1.0)

        if api.access_token:
            Clock.schedule_once(lambda dt: self._poll_subscription(0), 0.5)
            Clock.schedule_once(lambda dt: self._update_sidebar(), 0.3)

    def _delayed_session_reset(self, dt):
        from api.client import api

        try:
            api.reset_session()
            logger.info("🔌 Повторный сброс пула соединений API завершён")
        except Exception as e:
            logger.error(f"reset_session delayed: {e}")

    def on_stop(self):
        from api.network_handler import network_manager

        logger.info('Приложение закрыто')
        network_manager.stop_monitoring()

        try:
            settings_state.flush()
        except Exception as e:
            logger.error(f"flush on_stop: {e}")

    def hide_bottom_nav(self):
        if hasattr(self, 'bottom_nav') and self.bottom_nav and self.bottom_nav.parent:
            self._bottom_nav_visible = True
            self.bottom_nav.parent.remove_widget(self.bottom_nav)

    def show_bottom_nav(self):
        if hasattr(self, 'bottom_nav') and self.bottom_nav:
            if hasattr(self, '_bottom_nav_visible') and self._bottom_nav_visible:
                root = self.root
                if root and self.bottom_nav.parent is None:
                    root.add_widget(self.bottom_nav)

            if hasattr(self, 'top_nav') and self.top_nav and self.top_nav.parent:
                self.top_nav.parent.remove_widget(self.top_nav)
                root.add_widget(self.top_nav)

            self._bottom_nav_visible = False

    def _on_keyboard(self, window, key, scancode, codepoint, modifier):
        if key == 27:
            if self.sidebar and getattr(self.sidebar, 'is_open', False):
                self.sidebar.close()
                return True
            if self.top_nav:
                self.top_nav._on_back_click()
                return True
        return False


if __name__ == '__main__':
    GuitarFansApp().run()