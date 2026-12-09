# home_utils/logo_widget.py
import base64
import io

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.properties import ListProperty, NumericProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.widget import Widget

from data.home import logo_assets
from state.settings_state import settings_state as settings_manager


class StudioFuturisticLogo(ButtonBehavior, Widget):
    """3D футуристичный логотип GUITARFANS с яркой неоновой подсветкой и глянцевым бликом."""

    scan_progress = NumericProperty(-1.0)
    glow_pulse = NumericProperty(0.28)
    neon_color = ListProperty([0.22, 0.96, 0.52, 1.0])

    _textures_loaded = False
    _tex_green = None
    _tex_dark = None
    _tex_light = None
    _tex_glow = None
    _shine_textures = []

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (1, None)
        self.height = dp(76)
        self._periodic_event = None

        if not StudioFuturisticLogo._textures_loaded:
            def _load(b64_str):
                return CoreImage(io.BytesIO(base64.b64decode(b64_str)), ext="png").texture

            StudioFuturisticLogo._tex_green = _load(logo_assets.LOGO_GREEN_B64)
            StudioFuturisticLogo._tex_dark = _load(logo_assets.LOGO_DARK_B64)
            StudioFuturisticLogo._tex_light = _load(logo_assets.LOGO_LIGHT_B64)
            glow_b64 = getattr(logo_assets, "LOGO_GLOW_B64", None)
            if glow_b64:
                StudioFuturisticLogo._tex_glow = _load(glow_b64)
            frames_b64 = getattr(logo_assets, "SHINE_FRAMES_B64", [])
            StudioFuturisticLogo._shine_textures = [_load(b) for b in frames_b64]
            StudioFuturisticLogo._textures_loaded = True

        self.bind(
            pos=self._redraw,
            size=self._redraw,
            scan_progress=self._redraw,
            glow_pulse=self._redraw,
            neon_color=self._redraw,
        )
        self.update_theme_colors()

    @staticmethod
    def _get_theme_neon(theme_id):
        if theme_id == "light":
            return [0.06, 0.68, 0.34, 1.0]
        elif theme_id == "dark":
            return [1.0, 0.54, 0.04, 1.0]
        return [0.22, 0.96, 0.52, 1.0]

    def update_theme_colors(self):
        self.neon_color = self._get_theme_neon(settings_manager.theme)
        self._redraw()

    def start_periodic_animation(self):
        """Запускает периодический проход луча и яркую вспышку неоновой тени."""
        self.stop_periodic_animation()
        Clock.schedule_once(lambda dt: self.trigger_shine(), 0.45)
        self._periodic_event = Clock.schedule_interval(lambda dt: self.trigger_shine(), 3.6)

    def stop_periodic_animation(self):
        """Останавливает периодическую анимацию при уходе с экрана."""
        if self._periodic_event is not None:
            self._periodic_event.cancel()
            self._periodic_event = None
        Animation.cancel_all(self, "scan_progress")
        Animation.cancel_all(self, "glow_pulse")
        self.scan_progress = -1.0
        self.glow_pulse = 0.28

    def trigger_shine(self):
        """Запускает один цикл: яркий блик по буквам + разгорание неонового свечения за словами."""
        Animation.cancel_all(self, "scan_progress")
        Animation.cancel_all(self, "glow_pulse")

        self.scan_progress = 0.0
        scan_anim = Animation(scan_progress=1.0, duration=0.82, t="in_out_quad")
        scan_anim.bind(on_complete=lambda *a: setattr(self, "scan_progress", -1.0))
        scan_anim.start(self)

        pulse_anim = (
            Animation(glow_pulse=1.0, duration=0.40, t="out_quad")
            + Animation(glow_pulse=0.28, duration=0.85, t="in_out_sine")
        )
        pulse_anim.start(self)

    def on_press(self):
        self.trigger_shine()

    def _redraw(self, *args):
        self.canvas.clear()
        if self.width <= 105 or self.height <= 4:
            return

        theme_id = settings_manager.theme
        if theme_id == "light":
            logo_tex = self._tex_light
        elif theme_id == "dark":
            logo_tex = self._tex_dark
        else:
            logo_tex = self._tex_green

        src_w, src_h = logo_assets.LOGO_SIZE
        aspect = src_w / src_h

        draw_h = self.height * 0.94
        draw_w = draw_h * aspect
        if draw_w > self.width * 0.98:
            draw_w = self.width * 0.98
            draw_h = draw_w / aspect

        lx = round(self.center_x - draw_w * 0.5)
        ly = round(self.center_y - draw_h * 0.5)
        lw = round(draw_w)
        lh = round(draw_h)

        r, g, b, _ = self.neon_color
        gp = float(self.glow_pulse)
        sp_val = float(self.scan_progress)

        with self.canvas:
            # 1. Мягкое яркое неоновое свечение за буквами (чистая размытая текстура без краёв)
            if self._tex_glow is not None and gp > 0.01:
                Color(r, g, b, (0.55 if theme_id == "light" else 0.78) * gp)
                Rectangle(texture=self._tex_glow, pos=(lx, ly), size=(lw, lh))

            # 2. Сам 3D футуристичный логотип GUITARFANS
            if logo_tex is not None:
                Color(1, 1, 1, 1)
                Rectangle(texture=logo_tex, pos=(lx, ly), size=(lw, lh))

            # 3. Яркий глянцевый блик, пролетающий строго внутри контуров букв
            if 0.0 <= sp_val <= 1.0 and self._shine_textures:
                n_frames = len(self._shine_textures)
                frame_idx = min(n_frames - 1, max(0, int(sp_val * (n_frames - 1))))
                shine_tex = self._shine_textures[frame_idx]
                Color(1, 1, 1, 1.0)
                Rectangle(texture=shine_tex, pos=(lx, ly), size=(lw, lh))
