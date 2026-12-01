# screens/splash_screen.py
"""
Минималистичный единый экран загрузки в стиле GuitarFans:
- Фон выбранной темы (green / dark / light)
- Статичный 3D-логотип GUITARFANS сверху
- Круговая шкала с бегущим импульсом вокруг металлической гитары по центру
- Статичная 3D-надпись ЗАГРУЗКА / LOADING и аккуратная версия снизу
"""
from io import BytesIO

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.widget import Widget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel

from config.app_config import config
from config.logger_config import get_logger
from home_utils.logo_widget import StudioFuturisticLogo
from splash_utils.loader_widget import StudioGearGuitarLoader, StudioLoadingBadge
from state.settings_state import settings_state

logger = get_logger('SplashScreen')

try:
    from data import load_asset_as_bytes
    HAS_ASSETS = True
except ImportError:
    HAS_ASSETS = False

    def load_asset_as_bytes(name):
        return None


class SplashScreen(FloatLayout):
    """Минималистичный единый экран загрузки с жёсткой вертикальной разметкой."""

    def __init__(self, on_complete=None, **kwargs):
        super().__init__(**kwargs)
        self.on_complete = on_complete
        self.size_hint = (1, 1)
        self._loading_complete = False
        self.bg_image = None
        self.bg_rect = None

        theme_id = settings_state.theme
        lang_code = settings_state.language
        is_light = theme_id == "light"
        r, g, b, _ = self._get_theme_accent(theme_id)

        # ============ ФОН ТЕКУЩЕЙ ТЕМЫ ============
        self._init_themed_background(theme_id)

        # ============ ВЕРТИКАЛЬНЫЙ КОНТЕЙНЕР (НЕ ЗАВИСИТ ОТ POS_HINT ПРИ СТАРТЕ) ============
        self.content = MDBoxLayout(
            orientation='vertical',
            size_hint=(1, 1),
            padding=[dp(20), dp(36), dp(20), dp(24)],
            spacing=dp(12),
        )

        # Верхний отступ перед логотипом
        self.content.add_widget(Widget(size_hint_y=0.22))

        # 1. 3D-ЛОГОТИП GUITARFANS СВЕРХУ (статичный)
        logo_box = AnchorLayout(anchor_x='center', anchor_y='center', size_hint=(1, None), height=dp(82))
        self.logo_widget = StudioFuturisticLogo()
        self.logo_widget.shine_pos = -1.0
        self.logo_widget.size_hint = (0.94, None)
        self.logo_widget.height = dp(82)
        logo_box.add_widget(self.logo_widget)
        self.content.add_widget(logo_box)

        # Отступ между логотипом и анимацией
        self.content.add_widget(Widget(size_hint_y=0.14))

        # 2. АНИМАЦИЯ: КРУГОВАЯ ШКАЛА С МЕТАЛЛИЧЕСКОЙ ГИТАРОЙ ПО ЦЕНТРУ
        loader_box = AnchorLayout(anchor_x='center', anchor_y='center', size_hint=(1, None), height=dp(148))
        self.gear_loader = StudioGearGuitarLoader()
        loader_box.add_widget(self.gear_loader)
        self.content.add_widget(loader_box)

        # Отступ между шкалой и 3D-надписью ЗАГРУЗКА / LOADING
        self.content.add_widget(Widget(size_hint_y=0.06))

        # 3. СТАТИЧНАЯ 3D-НАДПИСЬ ЗАГРУЗКА / LOADING ПОД ЯЗЫК И ТЕМУ
        badge_box = AnchorLayout(anchor_x='center', anchor_y='center', size_hint=(1, None), height=dp(38))
        self.loading_badge = StudioLoadingBadge()
        self.loading_badge.size_hint = (0.72, None)
        self.loading_badge.height = dp(38)
        badge_box.add_widget(self.loading_badge)
        self.content.add_widget(badge_box)

        # Нижняя распорка перед версией
        self.content.add_widget(Widget(size_hint_y=0.58))

        # 4. АККУРАТНАЯ НАДПИСЬ ВЕРСИИ ВНИЗУ
        ver_prefix = "Версия" if lang_code == "ru" else "Version"
        ver_color = (
            [0.08, 0.46, 0.24, 0.88]
            if is_light
            else [min(1.0, r + 0.30), min(1.0, g + 0.30), min(1.0, b + 0.30), 0.78]
        )

        self.version_label = MDLabel(
            text=f"{ver_prefix}  {config.VERSION}",
            font_size=sp(13),
            bold=True,
            halign="center",
            valign="middle",
            theme_text_color="Custom",
            text_color=ver_color,
            size_hint=(1, None),
            height=dp(26),
        )
        self.content.add_widget(self.version_label)

        self.add_widget(self.content)
        self.bind(pos=self._sync_content, size=self._sync_content)

        self.opacity = 1.0
        self.gear_loader.start_animation()
        Clock.schedule_once(self._force_redraw_all, 0)
        Clock.schedule_once(self._on_loading_complete, 1.9)

        logger.info(f"🚀 SplashScreen создан (theme={theme_id}, lang={lang_code})")

    def _sync_content(self, *args):
        self.content.pos = self.pos
        self.content.size = self.size
        self.content.do_layout()
        self._force_redraw_all()

    def _force_redraw_all(self, *args):
        if hasattr(self.logo_widget, '_redraw'):
            self.logo_widget._redraw()
        elif hasattr(self.logo_widget, 'update_canvas'):
            self.logo_widget.update_canvas()
        if hasattr(self.loading_badge, '_redraw'):
            self.loading_badge._redraw()
        if hasattr(self.gear_loader, '_redraw'):
            self.gear_loader._redraw()

    @staticmethod
    def _get_theme_accent(theme_id):
        if theme_id == "light":
            return [0.06, 0.62, 0.32, 1.0]
        elif theme_id == "dark":
            return [1.0, 0.54, 0.04, 1.0]
        return [0.22, 0.96, 0.52, 1.0]

    def _init_themed_background(self, theme_id):
        if theme_id == "dark":
            with self.canvas.before:
                Color(0.07, 0.07, 0.07, 1)
                self.bg_rect = Rectangle(pos=self.pos, size=self.size)
        elif theme_id == "light":
            with self.canvas.before:
                Color(0.969, 0.976, 0.969, 1)
                self.bg_rect = Rectangle(pos=self.pos, size=self.size)
        else:
            with self.canvas.before:
                Color(0.06, 0.22, 0.15, 1)
                self.bg_rect = Rectangle(pos=self.pos, size=self.size)
            if HAS_ASSETS:
                try:
                    for name in ("background_jpg", "background", "bg", "BACKGROUND_JPG"):
                        bg_data = load_asset_as_bytes(name)
                        if bg_data:
                            img = CoreImage(BytesIO(bg_data), ext="jpg")
                            with self.canvas.before:
                                Color(1, 1, 1, 1)
                                self.bg_image = Rectangle(texture=img.texture, pos=self.pos, size=self.size)
                            break
                except Exception as e:
                    logger.error(f"❌ Ошибка загрузки фона SplashScreen: {e}")

        self.bind(pos=self._update_bg, size=self._update_bg)

    def _update_bg(self, *args):
        if self.bg_rect:
            self.bg_rect.pos = self.pos
            self.bg_rect.size = self.size
        if self.bg_image:
            self.bg_image.pos = self.pos
            self.bg_image.size = self.size

    def _on_loading_complete(self, dt=0):
        self._loading_complete = True
        self.gear_loader.stop_animation()
        if self.on_complete:
            anim = Animation(opacity=0, duration=0.25, t='out_quad')
            anim.bind(on_complete=lambda *args: self.on_complete())
            anim.start(self)
