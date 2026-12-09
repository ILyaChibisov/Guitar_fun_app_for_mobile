# splash_utils/loader_widget.py
# В начале файла splash_utils/loader_widget.py:
import base64
import io
import math
import time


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
    """Круговая шкала из 16 радиальных сегментов с бегущим неоновым импульсом (без пересборки canvas)."""

    phase = NumericProperty(0.0)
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
        self._pulse_time = 0.0
        self._seg_colors = []
        self._guitar_scale = None
        self._guitar_color = None
        self._guitar_rect = None

        if not StudioGearGuitarLoader._textures_loaded:
            def _load(b64_str):
                return CoreImage(io.BytesIO(base64.b64decode(b64_str)), ext="png").texture

            g_dark = getattr(splash_assets, "GUITAR_3D_DARK_B64", None) or getattr(splash_assets, "GUITAR_DARK_B64")
            g_light = getattr(splash_assets, "GUITAR_3D_LIGHT_B64", None) or getattr(splash_assets, "GUITAR_LIGHT_B64")
            StudioGearGuitarLoader._guitar_dark = _load(g_dark)
            StudioGearGuitarLoader._guitar_light = _load(g_light)
            StudioGearGuitarLoader._textures_loaded = True

        self.bind(
            pos=self._rebuild_geometry,
            size=self._rebuild_geometry,
            accent_color=self._update_frame,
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
        self._rebuild_geometry()

    def start_animation(self):
        self.stop_animation()
        self._anim_start_time = time.perf_counter()
        self._pulse_time = 0.0
        self._spin_event = Clock.schedule_interval(self._step_spin, 1.0 / 60.0)

    def stop_animation(self):
        if self._spin_event is not None:
            self._spin_event.cancel()
            self._spin_event = None

    def _step_spin(self, dt):
        # Жесткая привязка к реальным часам: скорость вращения 100% постоянна при любой нагрузке
        elapsed = time.perf_counter() - getattr(self, "_anim_start_time", time.perf_counter())
        self.phase = (elapsed * 18.0) % self.NUM_SEGMENTS
        self._pulse_time = elapsed
        self._update_frame()

    def _rebuild_geometry(self, *args):
        """Строит инструкции canvas один раз при изменении размера/позиции."""
        self.canvas.clear()
        self._seg_colors = []
        self._guitar_scale = None
        self._guitar_color = None
        self._guitar_rect = None

        if self.width <= 10 or self.height <= 10:
            return

        is_light = settings_manager.theme == "light"
        guitar_tex = self._guitar_light if is_light else self._guitar_dark

        cx, cy = self.center
        box_s = min(self.width, self.height)
        guitar_s = round(box_s * 0.48)

        n = self.NUM_SEGMENTS
        r_mid = box_s * 0.385
        seg_len = box_s * 0.145
        seg_w = max(dp(3.4), box_s * 0.028)

        with self.canvas:
            for i in range(n):
                angle_deg = 90.0 - i * (360.0 / n)
                angle_rad = math.radians(angle_deg)
                sx = cx + r_mid * math.cos(angle_rad)
                sy = cy + r_mid * math.sin(angle_rad)

                PushMatrix()
                Rotate(angle=angle_deg, origin=(sx, sy))
                col_instr = Color(1, 1, 1, 0.2)
                self._seg_colors.append(col_instr)
                Rectangle(
                    pos=(sx - seg_len * 0.5, sy - seg_w * 0.5),
                    size=(seg_len, seg_w),
                )
                PopMatrix()

            if guitar_tex is not None:
                PushMatrix()
                self._guitar_scale = Scale(x=1.0, y=1.0, origin=(cx, cy))
                self._guitar_color = Color(1, 1, 1, 1)
                self._guitar_rect = Rectangle(
                    texture=guitar_tex,
                    pos=(round(cx - guitar_s * 0.5), round(cy - guitar_s * 0.5)),
                    size=(guitar_s, guitar_s),
                )
                PopMatrix()

        self._update_frame()

    def _update_frame(self, *args):
        """Мгновенное обновление только цветов сегментов и масштаба гитары без пересборки canvas."""
        if not self._seg_colors:
            return

        is_light = settings_manager.theme == "light"
        r, g, b, _ = self.accent_color
        n = self.NUM_SEGMENTS
        head = float(self.phase)

        for i, col_instr in enumerate(self._seg_colors):
            dist = (head - i) % n
            if dist > n - 2.2:
                intensity = 0.06
            else:
                intensity = max(0.08, (1.0 - dist / (n - 2.2)) ** 1.65)

            if is_light:
                col_instr.rgba = (
                    r * intensity + 0.55 * (1.0 - intensity),
                    g * intensity + 0.60 * (1.0 - intensity),
                    b * intensity + 0.58 * (1.0 - intensity),
                    0.28 + 0.72 * intensity,
                )
            else:
                col_instr.rgba = (
                    r * intensity + 0.28 * (1.0 - intensity),
                    g * intensity + 0.32 * (1.0 - intensity),
                    b * intensity + 0.34 * (1.0 - intensity),
                    0.18 + 0.82 * intensity,
                )

        if self._guitar_scale is not None:
            gp = 0.5 - 0.5 * math.cos(self._pulse_time * (math.pi / 0.9))
            g_scale = 1.0 + 0.045 * gp
            self._guitar_scale.x = g_scale
            self._guitar_scale.y = g_scale


class StudioLoadingBadge(Widget):
    """Статичная 3D-гранёная надпись ЗАГРУЗКА / LOADING без бликов и чёрных рамок."""

    accent_color = ListProperty([0.22, 0.96, 0.52, 1.0])

    _loaded = False
    _textures = {}

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (0.64, None)
        self.height = dp(38)

        # В StudioLoadingBadge.__init__ (строки 157-169 в splash_utils/loader_widget.py):
        if not StudioLoadingBadge._loaded:
            def _load(b64_str):
                return CoreImage(io.BytesIO(base64.b64decode(b64_str)), ext="png").texture

            def _get_b64(new_name, old_name):
                return getattr(splash_assets, new_name, None) or getattr(splash_assets, old_name)

            StudioLoadingBadge._textures = {
                "ru_dark": _load(_get_b64("STATUS_RU_DARK_B64", "LOADING_RU_DARK_B64")),
                "ru_light": _load(_get_b64("STATUS_RU_LIGHT_B64", "LOADING_RU_LIGHT_B64")),
                "ru_mask": _load(_get_b64("STATUS_RU_MASK_B64", "LOADING_RU_MASK_B64")),
                "en_dark": _load(_get_b64("STATUS_EN_DARK_B64", "LOADING_EN_DARK_B64")),
                "en_light": _load(_get_b64("STATUS_EN_LIGHT_B64", "LOADING_EN_LIGHT_B64")),
                "en_mask": _load(_get_b64("STATUS_EN_MASK_B64", "LOADING_EN_MASK_B64")),
            }
            StudioLoadingBadge._loaded = True

        self.bind(pos=self._redraw, size=self._redraw, accent_color=self._redraw)
        self.update_theme_colors()

    def update_theme_colors(self):
        self.accent_color = StudioGearGuitarLoader._get_theme_accent(settings_manager.theme)
        self._redraw()

    def _redraw(self, *args):
        self.canvas.clear()
        if self.width <= 10 or self.height <= 10:
            return

        lang_key = "ru" if settings_manager.language == "ru" else "en"
        is_light = settings_manager.theme == "light"
        face_tex = self._textures.get(f"{lang_key}_{'light' if is_light else 'dark'}")
        if face_tex is None:
            return

        aspect = 760.0 / 112.0
        draw_h = self.height
        draw_w = draw_h * aspect
        if draw_w > self.width:
            draw_w = self.width
            draw_h = draw_w / aspect

        x = self.center_x - draw_w * 0.5
        y = self.center_y - draw_h * 0.5

        with self.canvas:
            Color(1, 1, 1, 1)
            Rectangle(texture=face_tex, pos=(x, y), size=(draw_w, draw_h))


