# screens/components/sidebar.py
"""
Выдвижная боковая панель (Navigation Drawer) в едином студийном стиле GuitarFans.
Стартует от самого верха экрана (поверх TopNav) и останавливается над BottomNav.
"""
from kivy.metrics import dp
from kivy.clock import Clock
from kivy.animation import Animation
from kivy.graphics import Color, Rectangle
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.widget import Widget
from kivy.properties import NumericProperty
from kivy.uix.scrollview import ScrollView
from kivy.core.window import Window

from kivymd.uix.boxlayout import MDBoxLayout

from config.logger_config import get_logger
from config.layout_config import layout_config
from config.system_bars import get_status_bar_height
from api.client import api
from state.previous_screen import previous_screen_state
from state.settings_state import settings_state
from sidebar_utils.sidebar_widget import (
    StudioSidebarFooter,
    StudioSidebarHeader,
    StudioSidebarItem,
    StudioSidebarPanel,
)

try:
    from version import __version__ as APP_VERSION
except ImportError:
    APP_VERSION = getattr(api.config, 'VERSION', '1.0.0')

logger = get_logger('Sidebar')


class SidebarOverlay(Widget):
    """Полупрозрачный оверлей, закрывающий панель по тапу вне её области."""

    def __init__(self, sidebar, **kwargs):
        super().__init__(**kwargs)
        self.sidebar = sidebar
        self.size_hint = (None, None)
        self.disabled = True

        with self.canvas.before:
            self.bg_color = Color(0, 0, 0, 0)
            self.bg_rect = Rectangle(pos=self.pos, size=self.size)

        self.bind(pos=self._update_rect, size=self._update_rect)

    def _update_rect(self, *args):
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size

    def show(self):
        self.disabled = False
        self.bg_color.rgba = (0, 0, 0, 0.45)

    def hide(self):
        self.disabled = True
        self.bg_color.rgba = (0, 0, 0, 0)

    def on_touch_down(self, touch):
        if self.disabled:
            return False
        if not self.collide_point(*touch.pos):
            return False
        if not self.sidebar.panel.collide_point(*touch.pos):
            self.sidebar.close()
            return True
        return False


class Sidebar(FloatLayout):
    """Выдвижная боковая панель в студийном рэковом дизайне."""

    panel_x = NumericProperty(0)

    def __init__(self, screen_manager, **kwargs):
        super().__init__(**kwargs)
        self.sm = screen_manager
        self.is_open = False
        self.anim_duration = 0.24
        self.panel_width = dp(292)

        self._touch_start_x = 0
        self._touch_start_y = 0
        self._touch_start_panel_x = 0
        self._is_dragging = False
        self._swipe_moved = False
        self._swipe_threshold = dp(28)

        self.size_hint = (1, 1)
        self.pos = (0, 0)
        self.disabled = True

        self.overlay = SidebarOverlay(self)
        self.add_widget(self.overlay)

        self.panel = StudioSidebarPanel(
            size_hint=(None, None),
            width=self.panel_width,
            padding=[0, 0, 0, 0],
        )

        top_sys = get_status_bar_height()
        self.main_container = MDBoxLayout(
            orientation='vertical',
            size_hint=(1, 1),
            spacing=0,
            padding=[dp(8), top_sys + dp(10), dp(8), dp(10)],
        )

        # 1. Чистая шапка профиля (медальон аватара и имя пользователя)
        self.header = StudioSidebarHeader(
            on_profile_click=self._on_profile_click
        )
        self.main_container.add_widget(self.header)

        # 2. Прокручиваемый список кнопок разделов
        self.scroll = ScrollView(
            size_hint=(1, 1),
            do_scroll_x=False,
            bar_width=0,
            scroll_type=['content'],
            effect_cls='ScrollEffect',
        )

        self.menu_container = MDBoxLayout(
            orientation='vertical',
            size_hint_y=None,
            adaptive_height=True,
            spacing=dp(6),
            padding=[dp(10), dp(4), dp(10), dp(6)],
        )
        self.menu_container.bind(minimum_height=self.menu_container.setter('height'))

        self.menu_item_refs = {}

        for icon_key, title, screen_name in (
                ('profile', 'Профиль', 'profile'),
                ('settings', 'Настройки', 'settings'),
                ('paywall', 'Подписка', 'paywall'),
                ('promo', 'Промокод', 'promo'),
                ('help', 'Справка', 'help'),
                ('feedback', 'Обратная связь', 'feedback'),
        ):
            item = self.add_menu_item(icon_key, title, screen_name)
            self.menu_item_refs[screen_name] = item

        # Пункт Админка (одна иконка щита без стрелочки)
        self.admin_item = self.add_menu_item('admin', 'Админка', 'admin')
        self.admin_item.opacity = 1 if api.is_admin() else 0
        self.admin_item.disabled = not api.is_admin()
        self.menu_item_refs['admin'] = self.admin_item

        self.scroll.add_widget(self.menu_container)
        self.main_container.add_widget(self.scroll)

        # 3. Нижний блок без рамок: 3D-логотип GUITARFANS и версия под текущий язык
        self.footer = StudioSidebarFooter(APP_VERSION)
        self.main_container.add_widget(self.footer)

        self.panel.add_widget(self.main_container)
        self.add_widget(self.panel)

        self._sync_bounds()
        self.is_open = False
        self.panel.x = -self.panel_width
        self.panel_x = -self.panel_width
        self.overlay.hide()
        self.disabled = True

        Window.bind(on_resize=self._on_window_resize)
        self.bind(panel_x=self._on_panel_x_changed)

        self.update_theme_colors()
        Clock.schedule_once(self._update_menu_state, 0.3)

        settings_state.add_avatar_listener(self._on_avatar_changed)
        settings_state.add_theme_listener(self._on_theme_changed)
        settings_state.add_language_listener(self._on_language_changed)

    def _sync_bounds(self):
        """Размещает сайдбар от самого верха экрана (поверх TopNav) до верха BottomNav."""
        win_w, win_h = Window.size
        bot_h = layout_config.get_bottom_nav_total_height()
        avail_h = max(dp(240), win_h - bot_h)

        self.overlay.pos = (0, bot_h)
        self.overlay.size = (win_w, avail_h)

        self.panel.y = bot_h
        self.panel.size = (self.panel_width, avail_h)

    def update_theme_colors(self):
        if hasattr(self, 'panel'):
            self.panel.update_theme_colors()
        if hasattr(self, 'header'):
            self.header.update_theme_colors()
        if hasattr(self, 'footer'):
            self.footer.update_theme_colors()
        for item in self.menu_item_refs.values():
            if hasattr(item, 'update_theme_colors'):
                item.update_theme_colors()

    def _on_theme_changed(self, theme_id):
        self.update_theme_colors()

    def _on_language_changed(self, lang_code):
        if hasattr(self, 'footer'):
            self.footer.update_language()

    def _update_menu_state(self, dt=None):
        if not self.sm:
            return
        current_screen = self.sm.current
        for screen_name, item in self.menu_item_refs.items():
            if hasattr(item, 'set_active'):
                item.set_active(screen_name == current_screen)

    def _on_panel_x_changed(self, instance, value):
        self.panel.x = value
        if self.is_open:
            progress = max(0.0, min(1.0, (value + self.panel_width) / self.panel_width))
            self.overlay.bg_color.rgba = (0, 0, 0, 0.45 * progress)

    def _on_window_resize(self, window, width, height):
        self.size = (width, height)
        top_sys = get_status_bar_height()
        self.main_container.padding = [dp(8), top_sys + dp(10), dp(8), dp(10)]
        self._sync_bounds()
        if not self.is_open:
            self.panel.x = -self.panel_width
            self.panel_x = -self.panel_width

    def _on_avatar_changed(self, avatar_name):
        if hasattr(self, 'header') and self.header:
            self.header.update_user_info()

    def add_menu_item(self, icon_key, title, screen_name):
        item = StudioSidebarItem(
            icon_key=icon_key,
            title=title,
            screen_name=screen_name,
            on_click=self._on_item_click,
        )
        self.menu_container.add_widget(item)
        return item

    def _on_item_click(self, screen_name):
        if self._swipe_moved:
            return
        self.close()
        if not self.sm or not self.sm.has_screen(screen_name):
            return
        if screen_name in ('settings', 'paywall'):
            target_screen = self.sm.get_screen(screen_name)
            target_screen._return_screen = self.sm.current
        if self.sm.current == screen_name:
            return

        SIDEBAR_SUBSCREENS = {'profile', 'paywall', 'settings', 'promo', 'help', 'feedback', 'admin'}
        if self.sm.current not in SIDEBAR_SUBSCREENS:
            previous_screen_state.set_previous(self.sm.current)

        def do_navigation(dt):
            try:
                self.sm.current = screen_name
                self._update_menu_state()
            except Exception as e:
                logger.error(f"❌ Ошибка перехода: {e}")

        Clock.schedule_once(do_navigation, 0.15)

    def _on_profile_click(self):
        if self._swipe_moved:
            return
        self.close()
        if self.sm and self.sm.has_screen('profile'):
            if self.sm.current == 'profile':
                return

            SIDEBAR_SUBSCREENS = {'profile', 'paywall', 'settings', 'help', 'promo', 'feedback', 'admin'}
            if self.sm.current not in SIDEBAR_SUBSCREENS:
                previous_screen_state.set_previous(self.sm.current)

            def do_navigation(dt):
                try:
                    self.sm.current = 'profile'
                    self._update_menu_state()
                except Exception as e:
                    logger.error(f"❌ Ошибка перехода в профиль: {e}")

            Clock.schedule_once(do_navigation, 0.15)

    def open(self):
        if self.is_open:
            return
        self._sync_bounds()
        self._update_menu_state()
        self.is_open = True
        self.disabled = False
        self.overlay.show()
        Animation(panel_x=0, duration=self.anim_duration, t='out_quad').start(self)

    def close(self):
        if not self.is_open:
            return
        self.is_open = False
        self.disabled = True
        self.overlay.hide()
        Animation(panel_x=-self.panel_width, duration=self.anim_duration, t='in_quad').start(self)

    def toggle(self):
        if self.is_open:
            self.close()
        else:
            self.open()

    def update_user_info(self):
        if hasattr(self, 'header') and self.header:
            self.header.update_user_info()
        if hasattr(self, 'admin_item'):
            is_admin = api.is_admin()
            self.admin_item.opacity = 1 if is_admin else 0
            self.admin_item.disabled = not is_admin
        self._update_menu_state()

    def on_touch_down(self, touch):
        if not self.is_open:
            return False

        if self.panel.collide_point(*touch.pos):
            self._touch_start_x = touch.x
            self._touch_start_y = touch.y
            self._touch_start_panel_x = self.panel_x
            self._is_dragging = True
            self._swipe_moved = False
            touch.grab(self)
            super().on_touch_down(touch)
            return True

        if self.overlay and not self.overlay.disabled:
            return self.overlay.on_touch_down(touch)
        return False

    def on_touch_move(self, touch):
        if not self._is_dragging or touch.grab_current is not self:
            return False
        delta_x = touch.x - self._touch_start_x
        if abs(delta_x) > dp(8):
            self._swipe_moved = True
        new_x = max(-self.panel_width, min(0, self._touch_start_panel_x + delta_x))
        self.panel_x = new_x
        return True

    def on_touch_up(self, touch):
        if not self._is_dragging or touch.grab_current is not self:
            return False
        touch.ungrab(self)
        self._is_dragging = False

        delta_x = touch.x - self._touch_start_x
        if self._swipe_moved:
            for item in self.menu_item_refs.values():
                item.is_pressed = False
            if delta_x < -self._swipe_threshold or self.panel_x < -self.panel_width * 0.45:
                self.close()
            else:
                Animation(panel_x=0, duration=0.16, t='out_quad').start(self)
            return True

        return super().on_touch_up(touch)