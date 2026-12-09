"""
Единый студийный спиннер загрузки в стиле GuitarFans:
- Компактная круговая шкала с металлической гитарой на 60 FPS (без пересборки canvas)
- Поддержка компактного и крупного размеров
- Подпись под активную тему (green / dark / light)
"""
from kivy.animation import Animation
from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.floatlayout import FloatLayout
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel

from splash_utils.loader_widget import StudioGearGuitarLoader
from state.settings_state import settings_state


def get_studio_spinner_palette(theme_id=None):
    """Возвращает цвета текста и полупрозрачного оверлея для текущей темы."""
    theme_id = theme_id or settings_state.theme
    if theme_id == "light":
        return {
            "text": [0.08, 0.42, 0.24, 0.95],
            "overlay": [1.0, 1.0, 1.0, 0.62],
        }
    elif theme_id == "dark":
        return {
            "text": [1.0, 0.72, 0.32, 0.95],
            "overlay": [0.0, 0.0, 0.0, 0.52],
        }
    return {
        "text": [0.78, 0.98, 0.86, 0.95],
        "overlay": [0.0, 0.0, 0.0, 0.42],
    }


class StudioGuitarSpinner(FloatLayout):
    """Фирменный спиннер с гитарой, бегущей круговой шкалой и подписью."""

    def __init__(self, text="Загрузка...", dial_size_dp=76, show_label=True, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (1, 1)
        self._base_text = text
        self._dial_size = dp(dial_size_dp)
        self._show_label = show_label
        self._is_loading = True

        pal = get_studio_spinner_palette()
        self._bg_color = pal["overlay"]

        box_h = self._dial_size + (dp(36) if show_label else 0)
        self.container = MDBoxLayout(
            orientation="vertical",
            size_hint=(None, None),
            size=(max(dp(200), self._dial_size + dp(32)), box_h),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
            spacing=dp(8),
        )

        dial_holder = AnchorLayout(
            anchor_x="center",
            anchor_y="center",
            size_hint=(1, None),
            height=self._dial_size,
        )
        self.gear_loader = StudioGearGuitarLoader()
        self.gear_loader.size = (self._dial_size, self._dial_size)
        dial_holder.add_widget(self.gear_loader)
        self.container.add_widget(dial_holder)

        self.label = MDLabel(
            text=text if show_label else "",
            halign="center",
            valign="middle",
            font_size=sp(14),
            bold=True,
            theme_text_color="Custom",
            text_color=pal["text"],
            size_hint=(1, None),
            height=dp(26) if show_label else 0,
            opacity=1.0 if show_label else 0.0,
        )
        self.container.add_widget(self.label)

        self.add_widget(self.container)
        self.bind(pos=self._sync_layout, size=self._sync_layout)
        Clock.schedule_once(self._rebuild_dial, 0)

    def _sync_layout(self, *args):
        self.container.center = self.center
        self.container.do_layout()

    def _rebuild_dial(self, *args):
        if hasattr(self.gear_loader, "_rebuild_geometry"):
            self.gear_loader._rebuild_geometry()

    def update_theme_colors(self):
        pal = get_studio_spinner_palette()
        self._bg_color = pal["overlay"]
        self.label.text_color = pal["text"]
        self.gear_loader.update_theme_colors()

    def start_animation(self):
        self._is_loading = True
        self.opacity = 1.0
        self.update_theme_colors()
        self.gear_loader.start_animation()

    def stop_animation(self):
        self._is_loading = False
        self.gear_loader.stop_animation()
        anim = Animation(opacity=0.0, duration=0.18, t="out_quad")
        anim.start(self)

    def set_text(self, text):
        self._base_text = text
        self.label.text = text

    def get_overlay_color(self):
        return self._bg_color
