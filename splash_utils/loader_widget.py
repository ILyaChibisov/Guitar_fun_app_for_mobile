# splash_utils/loader_widget.py
import base64
import io
import math

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Ellipse, PopMatrix, PushMatrix, Rectangle, Rotate, Scale
from kivy.metrics import dp
from kivy.properties import ListProperty, NumericProperty
from kivy.uix.widget import Widget
from kivy.graphics import StencilPop, StencilPush, StencilUnUse, StencilUse
from state.settings_state import settings_state as settings_manager

try:
    from data.splash import splash_assets
except ImportError:
    from splash_utils.splash_generator import save_splash_assets
    save_splash_assets()
    from data.splash import splash_assets


class StudioGearGuitarLoader(Widget):
    """Круговая шкала из 16 радиальных сегментов с бегущим неоновым импульсом вокруг металлической гитары."""

    phase = NumericProperty(0.0)
    guitar_pulse = NumericProperty(0.0)
    accent_color = ListProperty([0.22, 0.96, 0.52, 1.0])

    NUM_SEGMENTS = 16

    _textures_loaded = False
    _guitar_dark = None
    _guitar_light = None

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (None, None)
        self.size = (dp(148), dp(148))
        self._spin_event = None
        self._pulse_anim = None

        if not StudioGearGuitarLoader._textures_loaded:
            def _load(b64_str):
                return CoreImage(io.BytesIO(base64.b64decode(b64_str)), ext="png").texture

            StudioGearGuitarLoader._guitar_dark = _load(splash_assets.GUITAR_DARK_B64)
            StudioGearGuitarLoader._guitar_light = _load(splash_assets.GUITAR_LIGHT_B64)
            StudioGearGuitarLoader._textures_loaded = True

        self.bind(
            pos=self._redraw,
            size=self._redraw,
            phase=self._redraw,
            guitar_pulse=self._redraw,
            accent_color=self._redraw,
        )
        self.update_theme_colors()

    @staticmethod
    def _get_theme_accent(theme_id):
        if theme_id == "light":
            return [0.06, 0.62, 0.32, 1.0]
        elif theme_id == "dark":
            return [1.0, 0.54, 0.04, 1.0]
        return [0.22, 0.96, 0.52, 1.0]

    def update_theme_colors(self):
        self.accent_color = self._get_theme_accent(settings_manager.theme)
        self._redraw()

    def start_animation(self):
        self.stop_animation()
        self._spin_event = Clock.schedule_interval(self._step_spin, 1.0 / 60.0)
        self._pulse_anim = (
            Animation(guitar_pulse=1.0, duration=0.9, t="in_out_sine")
            + Animation(guitar_pulse=0.0, duration=0.9, t="in_out_sine")
        )
        self._pulse_anim.repeat = True
        self._pulse_anim.start(self)

    def stop_animation(self):
        if self._spin_event is not None:
            self._spin_event.cancel()
            self._spin_event = None
        if self._pulse_anim is not None:
            self._pulse_anim.cancel(self)
            self._pulse_anim = None

    def _step_spin(self, dt):
        # Бегущая волна по 16 сегментам по часовой стрелке (~1.3 оборота в секунду)
        self.phase = (self.phase + dt * 21.0) % self.NUM_SEGMENTS

    def _redraw(self, *args):
        self.canvas.clear()
        if self.width <= 10 or self.height <= 10:
            return

        is_light = settings_manager.theme == "light"
        guitar_tex = self._guitar_light if is_light else self._guitar_dark

        cx, cy = self.center
        box_s = min(self.width, self.height)
        guitar_s = round(box_s * 0.48)

        r, g, b, _ = self.accent_color
        gp = float(self.guitar_pulse)
        n = self.NUM_SEGMENTS
        head = float(self.phase)

        r_mid = box_s * 0.385
        seg_len = box_s * 0.145
        seg_w = max(dp(3.4), box_s * 0.028)

        with self.canvas:
            # 1. Радиальные сегменты шкалы по кругу
            for i in range(n):
                dist = (head - i) % n
                if dist > n - 2.2:
                    intensity = 0.06
                else:
                    intensity = max(0.08, (1.0 - dist / (n - 2.2)) ** 1.65)

                angle_deg = 90.0 - i * (360.0 / n)
                angle_rad = math.radians(angle_deg)
                sx = cx + r_mid * math.cos(angle_rad)
                sy = cy + r_mid * math.sin(angle_rad)

                PushMatrix()
                Rotate(angle=angle_deg, origin=(sx, sy))

                if is_light:
                    Color(
                        r * intensity + 0.55 * (1.0 - intensity),
                        g * intensity + 0.60 * (1.0 - intensity),
                        b * intensity + 0.58 * (1.0 - intensity),
                        0.28 + 0.72 * intensity,
                    )
                else:
                    Color(
                        r * intensity + 0.28 * (1.0 - intensity),
                        g * intensity + 0.32 * (1.0 - intensity),
                        b * intensity + 0.34 * (1.0 - intensity),
                        0.18 + 0.82 * intensity,
                    )

                Rectangle(
                    pos=(sx - seg_len * 0.5, sy - seg_w * 0.5),
                    size=(seg_len, seg_w),
                )
                PopMatrix()

            # 2. Чистая металлическая гитара в центре с лёгкой пульсацией (без кружка-подложки)
            if guitar_tex is not None:
                g_scale = 1.0 + 0.045 * gp
                PushMatrix()
                Scale(x=g_scale, y=g_scale, origin=(cx, cy))
                Color(1, 1, 1, 1)
                Rectangle(
                    texture=guitar_tex,
                    pos=(round(cx - guitar_s * 0.5), round(cy - guitar_s * 0.5)),
                    size=(guitar_s, guitar_s),
                )
                PopMatrix()
class StudioLoadingBadge(Widget):
    """3D-гранёная надпись ЗАГРУЗКА / LOADING в стиле StudioFuturisticLogo с неоном и бликом."""

    shine_pos = NumericProperty(-0.3)
    glow_pulse = NumericProperty(0.65)
    accent_color = ListProperty([0.22, 0.96, 0.52, 1.0])

    _loaded = False
    _textures = {}

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (0.64, None)
        self.height = dp(38)
        self._pulse_anim = None

        if not StudioLoadingBadge._loaded:
            def _load(b64_str):
                return CoreImage(io.BytesIO(base64.b64decode(b64_str)), ext="png").texture

            StudioLoadingBadge._textures = {
                "ru_dark": _load(splash_assets.LOADING_RU_DARK_B64),
                "ru_light": _load(splash_assets.LOADING_RU_LIGHT_B64),
                "ru_mask": _load(splash_assets.LOADING_RU_MASK_B64),
                "en_dark": _load(splash_assets.LOADING_EN_DARK_B64),
                "en_light": _load(splash_assets.LOADING_EN_LIGHT_B64),
                "en_mask": _load(splash_assets.LOADING_EN_MASK_B64),
            }
            StudioLoadingBadge._loaded = True

        self.bind(
            pos=self._redraw,
            size=self._redraw,
            shine_pos=self._redraw,
            glow_pulse=self._redraw,
            accent_color=self._redraw,
        )
        self.update_theme_colors()

    def update_theme_colors(self):
        self.accent_color = StudioGearGuitarLoader._get_theme_accent(settings_manager.theme)
        self._redraw()

    def start_animation(self):
        self.stop_animation()
        self._pulse_anim = (
            Animation(glow_pulse=1.0, duration=1.1, t="in_out_sine")
            + Animation(glow_pulse=0.45, duration=1.1, t="in_out_sine")
        )
        self._pulse_anim.repeat = True
        self._pulse_anim.start(self)
        self.trigger_shine()

    def stop_animation(self):
        if self._pulse_anim is not None:
            self._pulse_anim.cancel(self)
            self._pulse_anim = None
        Animation.cancel_all(self, "shine_pos")

    def trigger_shine(self):
        Animation.cancel_all(self, "shine_pos")
        self.shine_pos = -0.25
        Animation(shine_pos=1.25, duration=0.85, t="in_out_cubic").start(self)

    def _redraw(self, *args):
        self.canvas.clear()
        if self.width <= 10 or self.height <= 10:
            return

        lang_key = "ru" if settings_manager.language == "ru" else "en"
        is_light = settings_manager.theme == "light"
        face_tex = self._textures.get(f"{lang_key}_{'light' if is_light else 'dark'}")
        mask_tex = self._textures.get(f"{lang_key}_mask")
        if face_tex is None or mask_tex is None:
            return

        aspect = 720.0 / 128.0
        draw_h = self.height
        draw_w = draw_h * aspect
        if draw_w > self.width:
            draw_w = self.width
            draw_h = draw_w / aspect

        x = self.center_x - draw_w * 0.5
        y = self.center_y - draw_h * 0.5

        r, g, b, _ = self.accent_color
        gp = float(self.glow_pulse)

        with self.canvas:
            # 1. Неоновый ореол вокруг букв в цвет темы
            Color(r, g, b, (0.28 if is_light else 0.42) * gp)
            for dx, dy in ((-dp(1.5), 0), (dp(1.5), 0), (0, -dp(1.5)), (0, dp(1.5))):
                Rectangle(texture=mask_tex, pos=(x + dx, y + dy), size=(draw_w, draw_h))

            # 2. 3D-гранёный металлический текст
            Color(1, 1, 1, 1)
            Rectangle(texture=face_tex, pos=(x, y), size=(draw_w, draw_h))

            # 3. Световой блик, бегущий по буквам через трафарет маски
            sp_val = float(self.shine_pos)
            if -0.2 <= sp_val <= 1.2:
                StencilPush()
                Color(1, 1, 1, 1)
                Rectangle(texture=mask_tex, pos=(x, y), size=(draw_w, draw_h))
                StencilUse()

                beam_w = draw_w * 0.16
                beam_x = x + sp_val * draw_w - beam_w * 0.5
                Color(1, 1, 1, 0.48)
                Rectangle(pos=(beam_x, y), size=(beam_w, draw_h))

                StencilUnUse()
                Color(1, 1, 1, 0)
                Rectangle(texture=mask_tex, pos=(x, y), size=(draw_w, draw_h))
                StencilPop()
