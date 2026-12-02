# screens/settings_screen.py
import base64
from io import BytesIO

from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.widget import Widget
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.screen import MDScreen

from config.layout_config import layout_config
from config.logger_config import screen_logger
from settings_utils.settings_widget import (
    StudioAvatarSection,
    StudioLanguageSection,
    StudioSectionDivider,
    StudioSettingsConsole,
    StudioThemeSection,
)
from state.settings_state import settings_state

try:
    from data import load_asset_as_bytes
    HAS_ASSETS = True
except ImportError:
    HAS_ASSETS = False

try:
    from data.settings import settings_assets
except ImportError:
    from settings_utils.settings_generator import save_settings_assets
    save_settings_assets()
    from data.settings import settings_assets

logger = screen_logger('Settings')


# ============ ДИНАМИЧЕСКАЯ ЗАГРУЗКА АВАТАРОВ (12 СТУДИЙНЫХ + ASSETS) ============
_avatar_textures_cache = {}


def get_available_avatars():
    """Возвращает 12 студийных гитарных аватаров + аватары из data.Assets (если есть)."""
    studio_list = list(settings_assets.AVATARS_B64.keys())
    extra_avatars = []

    if HAS_ASSETS:
        try:
            from data import Assets
            all_assets = Assets.list_assets()
            matched = []
            for name in all_assets:
                low = name.lower()
                if low.startswith("avatar_") and low.endswith("_png"):
                    num_part = low[len("avatar_"):-len("_png")]
                    if num_part.isdigit():
                        matched.append((int(num_part), low))
            matched.sort(key=lambda x: x[0])
            extra_avatars = [item[1] for item in matched]
        except Exception:
            pass

    return studio_list + extra_avatars


def load_avatar_texture(asset_name):
    """Загружает и кэширует текстуру аватара (студийного или из Assets)."""
    if not asset_name:
        return None
    if asset_name in _avatar_textures_cache:
        return _avatar_textures_cache[asset_name]

    if asset_name in settings_assets.AVATARS_B64:
        try:
            raw = base64.b64decode(settings_assets.AVATARS_B64[asset_name])
            tex = CoreImage(BytesIO(raw), ext="png").texture
            _avatar_textures_cache[asset_name] = tex
            return tex
        except Exception as e:
            logger.error(f"Ошибка загрузки студийного аватара {asset_name}: {e}")

    if HAS_ASSETS:
        try:
            data = load_asset_as_bytes(asset_name)
            if data:
                tex = CoreImage(BytesIO(data), ext="png").texture
                _avatar_textures_cache[asset_name] = tex
                return tex
        except Exception as e:
            logger.error(f"Ошибка загрузки аватара {asset_name}: {e}")
    return None


# ============ ГЛАВНЫЙ ЭКРАН НАСТРОЕК ============
class SettingsScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.current_theme = settings_state.theme
        self.bg_color_inst = None
        self.bg_rect = None
        self.texture = None

        self.console = None
        self.theme_section = None
        self.avatar_section = None
        self.lang_section = None
        self._dividers = []

        self.load_background()
        self.init_ui()
        logger.info("SettingsScreen создан в единой студийной консоли")

    def load_background(self):
        with self.canvas.before:
            self.bg_color_inst = Color(0, 0, 0, 0)
            self.bg_rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_rect, size=self._update_rect)
        try:
            if HAS_ASSETS:
                bg_data = load_asset_as_bytes("background_jpg")
                if bg_data:
                    img = CoreImage(BytesIO(bg_data), ext="jpg")
                    self.texture = img.texture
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
        if theme_id == 'green':
            if self.texture:
                self.bg_rect.texture = self.texture
                self.bg_color_inst.rgba = (1, 1, 1, 1)
            else:
                self.bg_rect.texture = None
                self.bg_color_inst.rgba = (0.1, 0.3, 0.2, 1)
        elif theme_id == 'dark':
            self.bg_rect.texture = None
            self.bg_color_inst.rgba = (0.07, 0.07, 0.07, 1)
        elif theme_id == 'light':
            self.bg_rect.texture = None
            self.bg_color_inst.rgba = (0.969, 0.976, 0.969, 1)

    def init_ui(self):
        top_offset = layout_config.get_top_padding()
        bottom_offset = layout_config.get_bottom_nav_total_height()
        pad_val = layout_config.get_content_padding()
        side_pad = pad_val[0] if isinstance(pad_val, (list, tuple)) else pad_val

        root_box = MDBoxLayout(
            orientation='vertical',
            size_hint=(1, 1),
            spacing=0,
            padding=[side_pad, top_offset + dp(8), side_pad, bottom_offset + dp(10)],
        )

        # Единая студийная консоль для всех настроек
        self.console = StudioSettingsConsole()
        self.console.height = dp(364)

        # 1. Секция выбора темы (3 аппаратных пэда с 4x SSAA иконками)
        self.theme_section = StudioThemeSection(
            current_theme=self.current_theme,
            on_theme_selected=self._on_theme_selected,
        )
        self.console.add_widget(self.theme_section)

        div1 = StudioSectionDivider()
        self._dividers.append(div1)
        self.console.add_widget(div1)

        # 2. Секция выбора гитарного аватара (12 медальонов + Assets)
        self.avatar_section = StudioAvatarSection(
            avatars=get_available_avatars(),
            load_tex_fn=load_avatar_texture,
            current_avatar=settings_state.avatar,
            current_theme=self.current_theme,
            on_avatar_selected=self._on_avatar_selected,
        )
        self.console.add_widget(self.avatar_section)

        div2 = StudioSectionDivider()
        self._dividers.append(div2)
        self.console.add_widget(div2)

        # 3. Секция выбора языка (3D-флаги)
        self.lang_section = StudioLanguageSection(
            current_lang=settings_state.language,
            current_theme=self.current_theme,
            on_lang_selected=self._on_language_selected,
        )
        self.console.add_widget(self.lang_section)

        root_box.add_widget(self.console)
        root_box.add_widget(Widget(size_hint_y=1))
        self.add_widget(root_box)

    def _on_theme_selected(self, theme_id):
        if theme_id == self.current_theme:
            return
        logger.info(f"🎨 Выбрана тема: {theme_id}")
        self.current_theme = theme_id
        settings_state.set_theme(theme_id)
        self.refresh_theme_colors()

        app = MDApp.get_running_app()
        if app and hasattr(app, 'apply_theme'):
            app.apply_theme(theme_id)

    def _on_avatar_selected(self, avatar_name):
        logger.info(f"🖼️ Выбран аватар: {avatar_name}")
        settings_state.set_avatar(avatar_name)
        app = MDApp.get_running_app()
        if app and hasattr(app, 'sidebar') and hasattr(app.sidebar, 'update_user_info'):
            app.sidebar.update_user_info()

    def _on_language_selected(self, lang_code):
        if lang_code == settings_state.language:
            return
        logger.info(f"🌐 Выбран язык: {lang_code}")
        settings_state.set_language(lang_code)
        self.update_language()

        app = MDApp.get_running_app()
        if app and hasattr(app, 'apply_language'):
            app.apply_language(lang_code)

    def update_language(self):
        if self.theme_section:
            self.theme_section.update_language()
        if self.avatar_section:
            self.avatar_section.update_language()
        if self.lang_section:
            self.lang_section.update_language()

    def on_enter(self):
        super().on_enter()
        self.current_theme = settings_state.theme

        if self.avatar_section:
            self.avatar_section.set_current(settings_state.avatar, animate=False)
        if self.lang_section:
            self.lang_section.set_current(settings_state.language, animate=False)

        self.update_language()
        self.refresh_theme_colors()

        app = MDApp.get_running_app()
        if app and hasattr(app, 'top_nav') and app.top_nav:
            app.top_nav.set_custom_back_callback(self.go_back)

    def refresh_theme_colors(self):
        self.update_screen_background()
        if self.console:
            self.console.update_theme_colors()
        if self.theme_section:
            self.theme_section.update_visuals(self.current_theme)
        if self.avatar_section:
            self.avatar_section.update_visuals(self.current_theme)
        if self.lang_section:
            self.lang_section.update_visuals(self.current_theme)
        for div in self._dividers:
            div._redraw()

    def go_back(self):
        if self.manager:
            self.manager.current = 'home'