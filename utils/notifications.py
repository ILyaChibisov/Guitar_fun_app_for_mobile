# utils/notifications.py
import logging
from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.window import Window

from notification_utils.notification_widget import StudioToastBanner

logger = logging.getLogger(__name__)


class NotificationManager:
    """Менеджер всплывающих уведомлений в студийном рэковом стиле."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._current_toast = None
        return cls._instance

    def show(self, message, led_color=(0.18, 0.92, 0.42, 1.0), duration=1.2):
        """Показывает всплывающую плашку поверх экрана."""
        Clock.schedule_once(lambda dt: self._render_toast(message, led_color, duration), 0)

    def _render_toast(self, message, led_color, duration):
        if self._current_toast and self._current_toast.parent:
            Window.remove_widget(self._current_toast)
            self._current_toast = None

        toast = StudioToastBanner(message=message, led_color=led_color)
        self._current_toast = toast
        Window.add_widget(toast)

        anim_in = Animation(opacity=1, duration=0.12, t="out_quad")
        anim_in.start(toast)

        Clock.schedule_once(lambda dt, t=toast: self._hide_toast(t), duration)

    def _hide_toast(self, toast):
        if not toast or not toast.parent:
            return
        anim_out = Animation(opacity=0, duration=0.15, t="in_quad")
        anim_out.bind(on_complete=lambda *_: self._remove_toast(toast))
        anim_out.start(toast)

    def _remove_toast(self, toast):
        if toast and toast.parent:
            Window.remove_widget(toast)
        if self._current_toast is toast:
            self._current_toast = None

    def success(self, message, duration=1.2):
        """Успешное уведомление (изумрудная рамка)."""
        self.show(message, led_color=(0.18, 0.95, 0.38, 1.0), duration=duration)

    def error(self, message, duration=1.6):
        """Уведомление об ошибке (красная рамка)."""
        self.show(message, led_color=(0.98, 0.26, 0.26, 1.0), duration=duration)

    def warning(self, message, duration=1.8):
        """Предупреждение (янтарная рамка)."""
        self.show(message, led_color=(1.0, 0.56, 0.08, 1.0), duration=duration)

    def info(self, message, duration=1.2):
        """Информационное уведомление (голубая рамка)."""
        self.show(message, led_color=(0.20, 0.72, 1.0, 1.0), duration=duration)


notify = NotificationManager()
