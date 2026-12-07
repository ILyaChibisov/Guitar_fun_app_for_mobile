# utils/notifications.py
import logging
from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.label import Label

logger = logging.getLogger(__name__)


class ToastBanner(Label):
    """Всплывающая плашка уведомления поверх текущего окна."""

    def __init__(self, message, bg_color=(0.18, 0.18, 0.22, 0.95), **kwargs):
        super().__init__(**kwargs)
        self.text = message
        self.color = (1, 1, 1, 1)
        self.font_size = dp(14)
        self.bold = True
        self.halign = "center"
        self.valign = "middle"
        self.padding = (dp(16), dp(10))
        self.size_hint = (None, None)
        self.opacity = 0

        max_width = max(dp(220), Window.width - dp(40))
        self.text_size = (max_width - dp(32), None)
        self.texture_update()

        width = min(max_width, self.texture_size[0] + dp(32))
        height = max(dp(42), self.texture_size[1] + dp(20))
        self.size = (width, height)
        self.text_size = (width - dp(32), None)
        self.pos = ((Window.width - width) / 2, Window.height - height - dp(48))

        with self.canvas.before:
            Color(*bg_color)
            self._bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(12)])

        self.bind(pos=self._update_bg, size=self._update_bg)

    def _update_bg(self, *_):
        self._bg.pos = self.pos
        self._bg.size = self.size


class NotificationManager:
    """Менеджер всплывающих уведомлений."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._current_toast = None
        return cls._instance

    def show(self, message, bg_color=(0.18, 0.18, 0.22, 0.95), duration=2.5):
        """Показывает всплывающую плашку поверх экрана."""
        Clock.schedule_once(lambda dt: self._render_toast(message, bg_color, duration), 0)

    def _render_toast(self, message, bg_color, duration):
        if self._current_toast and self._current_toast.parent:
            Window.remove_widget(self._current_toast)
            self._current_toast = None

        toast = ToastBanner(message=message, bg_color=bg_color)
        self._current_toast = toast
        Window.add_widget(toast)

        anim_in = Animation(opacity=1, duration=0.2)
        anim_in.start(toast)

        Clock.schedule_once(lambda dt, t=toast: self._hide_toast(t), duration)

    def _hide_toast(self, toast):
        if not toast or not toast.parent:
            return
        anim_out = Animation(opacity=0, duration=0.25)
        anim_out.bind(on_complete=lambda *_: self._remove_toast(toast))
        anim_out.start(toast)

    def _remove_toast(self, toast):
        if toast and toast.parent:
            Window.remove_widget(toast)
        if self._current_toast is toast:
            self._current_toast = None

    def success(self, message, duration=2.5):
        """Успешное уведомление."""
        self.show(message, bg_color=(0.13, 0.55, 0.30, 0.95), duration=duration)

    def error(self, message, duration=3.0):
        """Уведомление об ошибке."""
        self.show(message, bg_color=(0.75, 0.18, 0.18, 0.95), duration=duration)

    def warning(self, message, duration=3.5):
        """Предупреждение."""
        self.show(message, bg_color=(0.82, 0.48, 0.10, 0.95), duration=duration)

    def info(self, message, duration=2.5):
        """Информационное уведомление."""
        self.show(message, bg_color=(0.16, 0.42, 0.72, 0.95), duration=duration)


notify = NotificationManager()
