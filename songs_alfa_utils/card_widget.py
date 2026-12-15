# songs_alfa_utils/card_widget.py
import base64
import io

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, InstructionGroup, Line, PushMatrix, PopMatrix, Rectangle, Rotate, Scale
from kivy.metrics import dp, sp
from kivy.properties import ListProperty, NumericProperty, StringProperty
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.widget import Widget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel

from data.favorites import pagination_assets
from favorites_utils.pagination_widget import (
    StudioPaginationBar as SongsStudioPaginationBar,
    StudioFavoritesCounterBar as SongsStudioCounterBar,
)
from songs_alfa_utils.menu_widget import draw_songs_bay_rim, draw_songs_screws
from state.settings_state import settings_state as settings_manager

try:
    from data.songs_alfa import card_assets
except ImportError:
    from songs_alfa_utils.card_generator import save_songs_alfa_card_assets
    save_songs_alfa_card_assets()
    from data.songs_alfa import card_assets


class _MetallicSpriteIcon(Widget):
    """Базовый виджет металлизированной 4x SSAA иконки с подсветкой при нажатии."""

    glow_alpha = NumericProperty(0.0)
    icon_scale = NumericProperty(1.0)
    icon_angle = NumericProperty(0.0)
    accent_color = ListProperty([0.18, 0.88, 0.28, 1.0])

    _sprite_cache = {}

    def __init__(self, sprite_kind="vinyl", width_dp=36, scale_ratio=0.78, **kwargs):
        super().__init__(**kwargs)
        self.sprite_kind = sprite_kind
        self.scale_ratio = scale_ratio
        self.size_hint = (None, 1)
        self.width = dp(width_dp)

        if sprite_kind not in _MetallicSpriteIcon._sprite_cache:
            def _load(b64_str):
                return CoreImage(io.BytesIO(base64.b64decode(b64_str)), ext="png", mipmap=True).texture

            if sprite_kind == "vinyl":
                _MetallicSpriteIcon._sprite_cache["vinyl"] = (
                    _load(card_assets.VINYL_DARK_B64),
                    _load(card_assets.VINYL_LIGHT_B64),
                    _load(card_assets.VINYL_MASK_B64),
                )
            else:
                _MetallicSpriteIcon._sprite_cache["guitar"] = (
                    _load(card_assets.GUITAR_DARK_B64),
                    _load(card_assets.GUITAR_LIGHT_B64),
                    _load(card_assets.GUITAR_MASK_B64),
                )

        self.bind(
            pos=self._redraw,
            size=self._redraw,
            glow_alpha=self._redraw,
            icon_scale=self._redraw,
            icon_angle=self._redraw,
            accent_color=self._redraw,
        )

    def _redraw(self, *args):
        self.canvas.clear()
        if self.width <= 2 or self.height <= 2:
            return

        textures = _MetallicSpriteIcon._sprite_cache.get(self.sprite_kind)
        if not textures:
            return

        is_light = settings_manager.theme == "light"
        dark_tex, light_tex, mask_tex = textures
        metal_tex = light_tex if is_light else dark_tex

        icx, icy = self.center
        ico_s = round(min(self.width, self.height) * self.scale_ratio)
        r, g, b, _ = self.accent_color
        ga = float(self.glow_alpha)

        with self.canvas:
            PushMatrix()
            Rotate(angle=float(self.icon_angle), origin=(icx, icy))
            Scale(x=float(self.icon_scale), y=float(self.icon_scale), origin=(icx, icy))

            Color(0, 0, 0, 0.26 if is_light else 0.65)
            Rectangle(
                texture=mask_tex,
                pos=(round(icx - ico_s * 0.5), round(icy - ico_s * 0.5 - dp(1.2))),
                size=(ico_s, ico_s),
            )

            if ga > 0.01:
                halo_s = round(ico_s * 1.14)
                Color(r, g, b, 0.45 * ga)
                Rectangle(
                    texture=mask_tex,
                    pos=(round(icx - halo_s * 0.5), round(icy - halo_s * 0.5)),
                    size=(halo_s, halo_s),
                )

            Color(1, 1, 1, 1)
            Rectangle(
                texture=metal_tex,
                pos=(round(icx - ico_s * 0.5), round(icy - ico_s * 0.5)),
                size=(ico_s, ico_s),
            )

            if ga > 0.01:
                Color(r, g, b, 0.55 * ga)
                Rectangle(
                    texture=mask_tex,
                    pos=(round(icx - ico_s * 0.5), round(icy - ico_s * 0.5)),
                    size=(ico_s, ico_s),
                )

            PopMatrix()


class SongsCountLedBox(FloatLayout):
    """LED-индикатор количества песен исполнителя или подборов."""

    text = StringProperty("")
    led_color = ListProperty([0.18, 0.95, 0.38, 1.0])

    _disp_dark = None
    _disp_light = None

    def __init__(self, base_height_dp=26, **kwargs):
        super().__init__(**kwargs)
        self._base_h = dp(base_height_dp)
        self.size_hint = (None, None)
        self.size = (0, self._base_h)
        self.pos_hint = {"center_y": 0.5}
        self.opacity = 0.0

        if SongsCountLedBox._disp_dark is None:
            SongsCountLedBox._disp_dark = CoreImage(
                io.BytesIO(base64.b64decode(pagination_assets.DISP_DARK_B64)), ext="png", mipmap=True
            ).texture
            SongsCountLedBox._disp_light = CoreImage(
                io.BytesIO(base64.b64decode(pagination_assets.DISP_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        self.glow_label = Label(
            text="",
            font_size=sp(13),
            bold=True,
            halign="center",
            valign="middle",
            size_hint=(1, 1),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
        )
        self.main_label = Label(
            text="",
            font_size=sp(12),
            bold=True,
            halign="center",
            valign="middle",
            size_hint=(1, 1),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
        )

        self.add_widget(self.glow_label)
        self.add_widget(self.main_label)

        self.bind(
            pos=self._redraw,
            size=self._redraw,
            text=self._on_text_changed,
            opacity=self._redraw,
            led_color=self._apply_led_colors,
        )
        self._apply_led_colors()

    def _on_text_changed(self, inst, val):
        val_str = str(val) if val else ""
        self.glow_label.text = val_str
        self.main_label.text = val_str
        has_val = bool(val_str)
        self.opacity = 1.0 if has_val else 0.0
        if not has_val:
            self.width = 0
        else:
            digits = len(val_str)
            self.width = max(self._base_h, dp(10 + digits * 8))

    def _apply_led_colors(self, *args):
        r, g, b, _ = self.led_color
        self.glow_label.color = [r, g, b, 0.42]
        self.main_label.color = [
            min(1.0, r + 0.28),
            min(1.0, g + 0.28),
            min(1.0, b + 0.28),
            1.0,
        ]
        self._redraw()

    def _redraw(self, *args):
        self.canvas.before.clear()
        if self.width <= 4 or self.height <= 4 or self.opacity < 0.05:
            return

        is_light = settings_manager.theme == "light"
        disp_tex = self._disp_light if is_light else self._disp_dark
        r, g, b, _ = self.led_color

        with self.canvas.before:
            Color(1, 1, 1, 1)
            Rectangle(texture=disp_tex, pos=self.pos, size=self.size)

            gx_n, gy_n, gw_n, gh_n = pagination_assets.DISP_META["glass_box_norm"]
            gx = self.x + gx_n * self.width
            gy = self.y + gy_n * self.height
            gw = gw_n * self.width
            gh = gh_n * self.height
            gr = pagination_assets.DISP_META["glass_radius_norm"] * self.height

            Color(r, g, b, 0.12)
            Rectangle(pos=(gx, gy), size=(gw, gh))

            Color(r, g, b, 0.55)
            Line(rounded_rectangle=(gx, gy, gw, gh, gr, 48), width=dp(1.0))


class _BaseStudioRackCard(FloatLayout):
    """Общая логика металлической рэковой карточки с векторными винтами, плавными рамками и long-press."""

    TAP_THRESHOLD = dp(15)
    LONG_PRESS_TIME = 0.5
    LONG_PRESS_MOVE_TOLERANCE = dp(10)

    press_glow = NumericProperty(0.0)
    card_scale = NumericProperty(1.0)
    accent_color = ListProperty([0.18, 0.88, 0.28, 1.0])

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._touch_down_pos = None
        self._long_press_event = None
        self._long_press_triggered = False

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)

        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

    @staticmethod
    def _get_theme_palette(theme_id):
        if theme_id == "light":
            return {
                "accent": [0.06, 0.56, 0.28, 1.0],
                "led": [0.12, 0.85, 0.45, 1.0],
                "primary": [0.06, 0.54, 0.28, 1.0],
                "secondary": [0.22, 0.28, 0.25, 1.0],
            }
        elif theme_id == "dark":
            return {
                "accent": [1.0, 0.52, 0.04, 1.0],
                "led": [1.0, 0.52, 0.04, 1.0],
                "primary": [1.0, 0.62, 0.14, 1.0],
                "secondary": [0.80, 0.83, 0.86, 0.88],
            }
        return {
            "accent": [0.18, 0.95, 0.38, 1.0],
            "led": [0.18, 0.95, 0.38, 1.0],
            "primary": [1.0, 1.0, 1.0, 1.0],
            "secondary": [0.84, 0.92, 0.88, 0.88],
        }

    def _draw_rack_textures(self, panel_tex, meta):
        if hasattr(self, "content"):
            self.content.pos = self.pos
            self.content.size = self.size
            self.content.do_layout()

        self.canvas.before.clear()
        self._rim_group.clear()
        self._screws_group.clear()

        if self.width <= 4 or self.height <= 4 or self.opacity < 0.05:
            return

        theme_id = settings_manager.theme
        cx, cy = self.center
        sc = float(self.card_scale)
        w = self.width * sc
        h = self.height * sc
        x = cx - w * 0.5
        y = cy - h * 0.5

        r, g, b, _ = self.accent_color
        pg = float(self.press_glow)

        rx_n, ry_n, rw_n, rh_n = meta["rim_box_norm"]
        rim_x = x + rx_n * w
        rim_y = y + ry_n * h
        rim_w = rw_n * w
        rim_h = rh_n * h
        rim_r = dp(8)

        with self.canvas.before:
            Color(1, 1, 1, 1)
            Rectangle(texture=panel_tex, pos=(x, y), size=(w, h))
            if pg > 0.01:
                Color(r, g, b, 0.14 * pg)
                Rectangle(pos=(rim_x, rim_y), size=(rim_w, rim_h))

        if pg > 0.01:
            self._rim_group.add(Color(r, g, b, 0.35 * pg))
            self._rim_group.add(Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 64), width=dp(2.2)))
            self._rim_group.add(Color(min(1.0, r + 0.18), min(1.0, g + 0.18), min(1.0, b + 0.18), 0.95 * pg))
            self._rim_group.add(Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 64), width=dp(1.1)))
        else:
            draw_songs_bay_rim(self._rim_group, [(rim_x, rim_y, rim_w, rim_h, rim_r)], theme_id)

        draw_songs_screws(self._screws_group, x, y, w, h, theme_id)

    def _animate_press_down(self):
        Animation.cancel_all(self, "press_glow", "card_scale")
        Animation.cancel_all(self.icon, "glow_alpha", "icon_scale", "icon_angle")
        Animation(press_glow=1.0, card_scale=0.975, duration=0.08, t="out_quad").start(self)
        Animation(glow_alpha=1.0, icon_scale=0.90, icon_angle=-6.0, duration=0.08, t="out_quad").start(
            self.icon
        )

    def _animate_press_release(self, trigger_callback=False):
        Animation.cancel_all(self, "press_glow", "card_scale")
        Animation.cancel_all(self.icon, "glow_alpha", "icon_scale", "icon_angle")
        card_anim = Animation(press_glow=1.0, card_scale=1.01, duration=0.08, t="out_quad") + Animation(
            press_glow=0.0, card_scale=1.0, duration=0.22, t="out_cubic"
        )
        icon_anim = Animation(
            glow_alpha=1.0, icon_scale=1.16, icon_angle=7.0, duration=0.09, t="out_quad"
        ) + Animation(glow_alpha=0.0, icon_scale=1.0, icon_angle=0.0, duration=0.24, t="out_back")
        card_anim.start(self)
        icon_anim.start(self.icon)
        if trigger_callback:
            Clock.schedule_once(lambda dt: self._fire_click(), 0.11)

    def _fire_click(self):
        pass

    def on_touch_down(self, touch):
        if getattr(self, "disabled", False) or self.opacity < 0.1:
            return False
        if not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)

        self._touch_down_pos = touch.pos
        self._long_press_triggered = False
        self._long_press_event = Clock.schedule_once(
            self._trigger_long_press, self.LONG_PRESS_TIME
        )
        self._animate_press_down()
        touch.grab(self)
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self:
            return False
        if getattr(self, "disabled", False) or self.opacity < 0.1:
            return False
        if self._touch_down_pos is None:
            return False

        dx = touch.x - self._touch_down_pos[0]
        dy = touch.y - self._touch_down_pos[1]
        if (
            abs(dx) > self.LONG_PRESS_MOVE_TOLERANCE
            or abs(dy) > self.LONG_PRESS_MOVE_TOLERANCE
        ):
            self._cancel_long_press()
            self._animate_press_release(trigger_callback=False)
            touch.ungrab(self)
            return False
        return False

    def on_touch_up(self, touch):
        if touch.grab_current is not self:
            return False
        touch.ungrab(self)
        if getattr(self, "disabled", False) or self.opacity < 0.1:
            return False
        if self._touch_down_pos is None:
            return False

        self._cancel_long_press()
        dx = touch.x - self._touch_down_pos[0]
        dy = touch.y - self._touch_down_pos[1]
        was_long = self._long_press_triggered
        self._touch_down_pos = None
        self._long_press_triggered = False

        if was_long:
            self._animate_press_release(trigger_callback=False)
            return True

        is_tap = abs(dx) < self.TAP_THRESHOLD and abs(dy) < self.TAP_THRESHOLD
        self._animate_press_release(trigger_callback=is_tap)
        return True

    def _trigger_long_press(self, dt):
        self._long_press_event = None
        if self._touch_down_pos is None:
            return
        self._long_press_triggered = True
        self._animate_press_release(trigger_callback=True)

    def _cancel_long_press(self):
        if self._long_press_event:
            self._long_press_event.cancel()
            self._long_press_event = None


class StudioSongsArtistCard(_BaseStudioRackCard):
    """Компактная студийная карточка исполнителя с металлической пластинкой и LED-дисплеем числа песен."""

    CARD_HEIGHT = dp(48)
    _panel_dark_tex = None
    _panel_green_tex = None
    _panel_light_tex = None

    def __init__(self, artist_name="", songs_count=0, on_click=None, **kwargs):
        super().__init__(**kwargs)
        self.artist_name = artist_name
        self.songs_count = songs_count
        self.on_click_callback = on_click
        self.size_hint = (1, None)
        self.height = self.CARD_HEIGHT

        if StudioSongsArtistCard._panel_dark_tex is None:
            StudioSongsArtistCard._panel_dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(card_assets.ARTIST_CARD_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioSongsArtistCard._panel_green_tex = CoreImage(
                io.BytesIO(base64.b64decode(card_assets.ARTIST_CARD_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioSongsArtistCard._panel_light_tex = CoreImage(
                io.BytesIO(base64.b64decode(card_assets.ARTIST_CARD_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        self.content = MDBoxLayout(
            orientation="horizontal",
            size_hint=(None, None),
            pos=self.pos,
            size=self.size,
            padding=[dp(24), dp(4), dp(24), dp(4)],
            spacing=dp(8),
            md_bg_color=[0, 0, 0, 0],
        )

        self.icon = _MetallicSpriteIcon(sprite_kind="vinyl", width_dp=32, scale_ratio=0.82)
        self.artist_label = MDLabel(
            font_size=sp(15),
            theme_text_color="Custom",
            bold=True,
            shorten=True,
            shorten_from="right",
            valign="middle",
            size_hint_x=1,
        )
        self.artist_label.bind(width=lambda inst, val: setattr(inst, "text_size", (val, inst.height)))
        self.count_box = SongsCountLedBox(base_height_dp=25)
        self.arrow = MDLabel(
            text="›",
            font_size=sp(21),
            size_hint_x=None,
            width=dp(18),
            halign="center",
            valign="middle",
            theme_text_color="Custom",
        )

        self.content.add_widget(self.icon)
        self.content.add_widget(self.artist_label)
        self.content.add_widget(self.count_box)
        self.content.add_widget(self.arrow)
        self.add_widget(self.content)

        self.artist_label.text = artist_name
        self.count_box.text = str(songs_count) if songs_count > 0 else ""

        self.bind(
            pos=self._redraw_frame,
            size=self._redraw_frame,
            opacity=self._redraw_frame,
            press_glow=self._redraw_frame,
            card_scale=self._redraw_frame,
            accent_color=self._redraw_frame,
        )
        self.update_theme_colors()

    def _fire_click(self):
        if self.on_click_callback:
            self.on_click_callback(self.artist_name, self.songs_count)

    def update_data(self, artist_name, songs_count, on_click):
        self.artist_name = artist_name
        self.songs_count = songs_count
        self.on_click_callback = on_click
        self.artist_label.text = artist_name
        self.count_box.text = str(songs_count) if songs_count > 0 else ""

    def update_theme_colors(self):
        pal = self._get_theme_palette(settings_manager.theme)
        self.accent_color = pal["accent"]
        self.icon.accent_color = pal["accent"]
        self.count_box.led_color = pal["led"]
        self.artist_label.text_color = pal["primary"]
        self.arrow.text_color = pal["accent"]
        self._redraw_frame()

    def _redraw_frame(self, *args):
        theme_id = settings_manager.theme
        if theme_id == "light":
            tex = self._panel_light_tex
        elif theme_id == "green":
            tex = self._panel_green_tex
        else:
            tex = self._panel_dark_tex
        self._draw_rack_textures(tex, card_assets.ARTIST_CARD_META)


class StudioSongsSearchCard(_BaseStudioRackCard):
    """Студийная карточка песни в результатах поиска (dp(58), гитара, Артист/Песня)."""

    CARD_HEIGHT = dp(58)
    _panel_dark_tex = None
    _panel_green_tex = None
    _panel_light_tex = None

    def __init__(self, artist="", title="", song_id=0, tabs_count=1, on_click=None, **kwargs):
        super().__init__(**kwargs)
        self.artist = artist
        self.title = title
        self.song_id = song_id
        self.tabs_count = tabs_count
        self.on_click_callback = on_click
        self.size_hint = (1, None)
        self.height = self.CARD_HEIGHT

        if StudioSongsSearchCard._panel_dark_tex is None:
            StudioSongsSearchCard._panel_dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(card_assets.SONG_CARD_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioSongsSearchCard._panel_green_tex = CoreImage(
                io.BytesIO(base64.b64decode(card_assets.SONG_CARD_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioSongsSearchCard._panel_light_tex = CoreImage(
                io.BytesIO(base64.b64decode(card_assets.SONG_CARD_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        self.content = MDBoxLayout(
            orientation="horizontal",
            size_hint=(None, None),
            pos=self.pos,
            size=self.size,
            padding=[dp(24), dp(4), dp(24), dp(4)],
            spacing=dp(6),
            md_bg_color=[0, 0, 0, 0],
        )

        self.icon = _MetallicSpriteIcon(sprite_kind="guitar", width_dp=40, scale_ratio=0.78)

        text_layout = MDBoxLayout(
            orientation="vertical",
            size_hint_x=1,
            size_hint_y=None,
            height=dp(42),
            spacing=dp(2),
            pos_hint={"center_y": 0.5},
            padding=[0, 0, 0, 0],
        )
        self.artist_label = MDLabel(
            font_size=sp(15),
            size_hint_y=None,
            height=dp(22),
            theme_text_color="Custom",
            bold=True,
            valign="middle",
            halign="center",
            shorten=True,
            shorten_from="right",
        )
        self.title_label = MDLabel(
            font_size=sp(12),
            size_hint_y=None,
            height=dp(18),
            theme_text_color="Custom",
            valign="middle",
            halign="center",
            shorten=True,
            shorten_from="right",
        )
        self.artist_label.bind(width=lambda inst, val: setattr(inst, "text_size", (val, inst.height)))
        self.title_label.bind(width=lambda inst, val: setattr(inst, "text_size", (val, inst.height)))
        text_layout.add_widget(self.artist_label)
        text_layout.add_widget(self.title_label)

        self.count_box = SongsCountLedBox(base_height_dp=30)
        self.arrow = MDLabel(
            text="›",
            font_size=sp(22),
            size_hint_x=None,
            width=dp(18),
            halign="center",
            valign="middle",
            theme_text_color="Custom",
        )

        self.content.add_widget(self.icon)
        self.content.add_widget(text_layout)
        self.content.add_widget(self.count_box)
        self.content.add_widget(self.arrow)
        self.add_widget(self.content)

        self.artist_label.text = artist
        self.title_label.text = title
        self.count_box.text = str(tabs_count) if tabs_count and tabs_count > 1 else ""

        self.bind(
            pos=self._redraw_frame,
            size=self._redraw_frame,
            opacity=self._redraw_frame,
            press_glow=self._redraw_frame,
            card_scale=self._redraw_frame,
            accent_color=self._redraw_frame,
        )
        self.update_theme_colors()

    def _fire_click(self):
        if self.on_click_callback:
            self.on_click_callback(self.song_id, self.title)

    def update_data(self, artist, title, song_id, on_click, tabs_count=1):
        self.artist = artist
        self.title = title
        self.song_id = song_id
        self.tabs_count = tabs_count
        self.on_click_callback = on_click
        self.artist_label.text = artist
        self.title_label.text = title
        self.count_box.text = str(tabs_count) if tabs_count and tabs_count > 1 else ""

    def update_theme_colors(self):
        pal = self._get_theme_palette(settings_manager.theme)
        self.accent_color = pal["accent"]
        self.icon.accent_color = pal["accent"]
        self.count_box.led_color = pal["led"]
        self.artist_label.text_color = pal["primary"]
        self.title_label.text_color = pal["secondary"]
        self.arrow.text_color = pal["accent"]
        self._redraw_frame()

    def _redraw_frame(self, *args):
        theme_id = settings_manager.theme
        if theme_id == "light":
            tex = self._panel_light_tex
        elif theme_id == "green":
            tex = self._panel_green_tex
        else:
            tex = self._panel_dark_tex
        self._draw_rack_textures(tex, card_assets.SONG_CARD_META)