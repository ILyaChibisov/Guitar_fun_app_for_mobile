# favorites_utils/pagination_widget.py
import base64
import io

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Ellipse, InstructionGroup, Line, Rectangle
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, ListProperty, NumericProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.widget import Widget
from kivymd.uix.boxlayout import MDBoxLayout

from data.favorites import pagination_assets
from state.settings_state import settings_state as settings_manager


def _draw_pag_screws(canvas_group, x, y, w, h, theme_id="dark", inset_x_ratio=(20.0 / 640.0)):
    """Рисует 4 идеально круглых студийных винта по углам мини-консоли."""
    canvas_group.clear()
    if w <= dp(30) or h <= dp(16):
        return

    dx = w * inset_x_ratio
    dy = min(dp(8.5), h * 0.24)
    r = dp(2.7)
    is_light = (theme_id == "light")

    positions = [
        (x + dx, y + h - dy),
        (x + w - dx, y + h - dy),
        (x + dx, y + dy),
        (x + w - dx, y + dy),
    ]

    for sx, sy in positions:
        canvas_group.add(Color(0.45, 0.48, 0.50, 0.85) if is_light else Color(0.03, 0.04, 0.05, 0.96))
        canvas_group.add(Ellipse(pos=(sx - r - dp(0.55), sy - r - dp(0.55)), size=((r + dp(0.55)) * 2, (r + dp(0.55)) * 2)))

        canvas_group.add(Color(0.77, 0.80, 0.83, 1.0) if is_light else Color(0.36, 0.38, 0.41, 1.0))
        canvas_group.add(Ellipse(pos=(sx - r, sy - r), size=(r * 2, r * 2)))

        canvas_group.add(Color(0.96, 0.97, 0.98, 0.78) if is_light else Color(0.60, 0.63, 0.67, 0.55))
        canvas_group.add(Line(circle=(sx, sy, r), width=dp(0.4)))

        arm = r * 0.55
        canvas_group.add(Color(0.34, 0.36, 0.39, 0.90) if is_light else Color(0.08, 0.09, 0.11, 0.94))
        canvas_group.add(Line(points=[sx - arm, sy, sx + arm, sy], width=dp(0.55), cap="none"))
        canvas_group.add(Line(points=[sx, sy - arm, sx, sy + arm], width=dp(0.55), cap="none"))


def _draw_pag_bay_rim(canvas_group, rx, ry, rw, rh, theme_id="dark", radius_dp=7):
    """Рисует тонкую плавную векторную окантовку ниши пагинации (64 сегмента)."""
    canvas_group.clear()
    if rw <= dp(8) or rh <= dp(8):
        return

    if theme_id == "light":
        col = (0.08, 0.58, 0.30, 0.58)
        glow = (0.08, 0.58, 0.30, 0.10)
    elif theme_id == "dark":
        col = (1.0, 0.52, 0.05, 0.52)
        glow = (1.0, 0.52, 0.05, 0.10)
    else:
        col = (0.18, 0.92, 0.40, 0.55)
        glow = (0.18, 0.92, 0.40, 0.10)

    rr = dp(radius_dp)
    canvas_group.add(Color(*glow))
    canvas_group.add(Line(rounded_rectangle=(rx, ry, rw, rh, rr, 64), width=dp(1.4)))
    canvas_group.add(Color(*col))
    canvas_group.add(Line(rounded_rectangle=(rx, ry, rw, rh, rr, 64), width=dp(0.8)))


class StudioPaginationPad(ButtonBehavior, Widget):
    """Металлический мини-пэд пагинации в едином стиле с метрономом, тюнером и аккордами."""

    arrow_type = StringProperty("next")
    enabled_state = BooleanProperty(True)
    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.88, 0.28, 1.0])

    _textures_loaded = False
    _up_dark = None
    _down_dark = None
    _up_light = None
    _down_light = None
    _arrow_textures = {}

    def __init__(self, arrow_type="next", on_press=None, width=dp(44), **kwargs):
        super().__init__(**kwargs)
        self.arrow_type = arrow_type
        self._callback = on_press
        self.size_hint = (None, 1)
        self.width = width

        if not StudioPaginationPad._textures_loaded:
            def _load(b64_str):
                return CoreImage(io.BytesIO(base64.b64decode(b64_str)), ext="png", mipmap=True).texture

            StudioPaginationPad._up_dark = _load(pagination_assets.KEY_UP_DARK_B64)
            StudioPaginationPad._down_dark = _load(pagination_assets.KEY_DOWN_DARK_B64)
            StudioPaginationPad._up_light = _load(pagination_assets.KEY_UP_LIGHT_B64)
            StudioPaginationPad._down_light = _load(pagination_assets.KEY_DOWN_LIGHT_B64)

            for name, b64_str in pagination_assets.ARROWS_PNG_BASE64.items():
                StudioPaginationPad._arrow_textures[name] = _load(b64_str)

            StudioPaginationPad._textures_loaded = True

        self.bind(
            pos=self._redraw,
            size=self._redraw,
            enabled_state=self._redraw,
            is_pressed=self._redraw,
            accent_color=self._redraw,
        )

    def set_enabled(self, enabled):
        self.enabled_state = bool(enabled)

    def on_press(self):
        if not self.enabled_state:
            return
        Clock.unschedule(self._reset_press)
        self.is_pressed = True

    def on_release(self):
        if not self.enabled_state:
            self.is_pressed = False
            return
        Clock.schedule_once(self._reset_press, 0.14)
        if self._callback:
            self._callback()

    def _reset_press(self, dt):
        self.is_pressed = False

    def _redraw(self, *args):
        self.canvas.clear()
        if self.width <= 4 or self.height <= 4:
            return

        is_light = settings_manager.theme == "light"
        pressed = self.is_pressed and self.enabled_state
        meta = pagination_assets.DOWN_META if pressed else pagination_assets.UP_META

        if is_light:
            key_tex = self._down_light if pressed else self._up_light
        else:
            key_tex = self._down_dark if pressed else self._up_dark

        kx = round(self.x)
        ky = round(self.y)
        kw = round(self.width)
        kh = round(self.height)

        r, g, b, _ = self.accent_color
        key_alpha = 1.0 if self.enabled_state else 0.58

        with self.canvas:
            Color(1, 1, 1, key_alpha)
            Rectangle(texture=key_tex, pos=(kx, ky), size=(kw, kh))

            rx_n, ry_n, rw_n, rh_n = meta["rim_box_norm"]
            rim_x = kx + rx_n * kw
            rim_y = ky + ry_n * kh
            rim_w = rw_n * kw
            rim_h = rh_n * kh
            rim_r = meta["rim_radius_norm"] * kh

            if pressed:
                Color(r, g, b, 0.30)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 48), width=dp(2.4))
                Color(min(1.0, r + 0.18), min(1.0, g + 0.18), min(1.0, b + 0.18), 0.96)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 48), width=dp(1.2))
            elif self.enabled_state:
                Color(r, g, b, 0.22 if is_light else 0.18)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 48), width=dp(0.95))
            else:
                Color(0.5, 0.5, 0.5, 0.12)
                Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 48), width=dp(0.85))

            ico_tex = self._arrow_textures.get(self.arrow_type)
            if ico_tex is not None:
                icx = kx + kw * 0.5
                icy = ky + meta["center_y_norm"] * kh
                ico_s = round(min(kw, kh) * 0.54)

                Color(1, 1, 1, 0.65) if is_light else Color(0, 0, 0, 0.55)
                Rectangle(
                    texture=ico_tex,
                    pos=(round(icx - ico_s * 0.5), round(icy - ico_s * 0.5 - dp(0.9))),
                    size=(ico_s, ico_s),
                )

                if pressed:
                    Color(r, g, b, 0.28)
                    gs = round(ico_s * 1.14)
                    Rectangle(
                        texture=ico_tex,
                        pos=(round(icx - gs * 0.5), round(icy - gs * 0.5)),
                        size=(gs, gs),
                    )
                    Color(min(1.0, r + 0.22), min(1.0, g + 0.22), min(1.0, b + 0.22), 0.98)
                else:
                    if not self.enabled_state:
                        Color(0.45, 0.48, 0.50, 0.34)
                    elif is_light:
                        Color(0.20, 0.24, 0.22, 0.88)
                    else:
                        Color(0.84, 0.87, 0.90, 0.84)

                Rectangle(
                    texture=ico_tex,
                    pos=(round(icx - ico_s * 0.5), round(icy - ico_s * 0.5)),
                    size=(ico_s, ico_s),
                )


class StudioMixerPageDisplay(FloatLayout):
    """LED-дисплей микшера со светящимся номером страницы."""

    text = StringProperty("1")
    flash_alpha = NumericProperty(0.0)
    led_color = ListProperty([0.18, 0.95, 0.38, 1.0])

    _disp_dark = None
    _disp_light = None

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (None, 1)
        self.width = dp(58)

        if StudioMixerPageDisplay._disp_dark is None:
            StudioMixerPageDisplay._disp_dark = CoreImage(
                io.BytesIO(base64.b64decode(pagination_assets.DISP_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioMixerPageDisplay._disp_light = CoreImage(
                io.BytesIO(base64.b64decode(pagination_assets.DISP_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        self.glow_label = Label(
            text=self.text,
            font_size=sp(17),
            bold=True,
            halign="center",
            valign="middle",
            size_hint=(1, 1),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
        )
        self.main_label = Label(
            text=self.text,
            font_size=sp(16),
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
            flash_alpha=self._redraw,
            led_color=self._apply_led_colors,
        )
        self._apply_led_colors()

    def _on_text_changed(self, inst, val):
        self.glow_label.text = str(val)
        self.main_label.text = str(val)

    def pulse(self):
        Animation.cancel_all(self, "flash_alpha")
        self.flash_alpha = 1.0
        Animation(flash_alpha=0.0, duration=0.26, t="out_cubic").start(self)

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
        if self.width <= 4 or self.height <= 4:
            return

        is_light = settings_manager.theme == "light"
        disp_tex = self._disp_light if is_light else self._disp_dark
        r, g, b, _ = self.led_color
        fa = float(self.flash_alpha)

        with self.canvas.before:
            Color(1, 1, 1, 1)
            Rectangle(texture=disp_tex, pos=self.pos, size=self.size)

            gx_n, gy_n, gw_n, gh_n = pagination_assets.DISP_META["glass_box_norm"]
            gx = self.x + gx_n * self.width
            gy = self.y + gy_n * self.height
            gw = gw_n * self.width
            gh = gh_n * self.height
            gr = pagination_assets.DISP_META["glass_radius_norm"] * self.height

            Color(r, g, b, 0.10 + 0.18 * fa)
            Rectangle(pos=(gx, gy), size=(gw, gh))

            Color(r, g, b, 0.45 + 0.50 * fa)
            Line(rounded_rectangle=(gx, gy, gw, gh, gr, 48), width=dp(1.0))


class StudioPaginationBar(MDBoxLayout):
    """Студийная мини-консоль пагинации с векторными винтами, рамкой ниши и клавишами в стиле метронома."""

    _panel_dark = None
    _panel_green = None
    _panel_light = None

    def __init__(self, on_page_select=None, **kwargs):
        super().__init__(**kwargs)
        self.on_page_select = on_page_select
        self.current_page_index = 0
        self.total_pages = 1
        self._last_total = None
        self._last_per_page = None

        self.orientation = "horizontal"
        self.size_hint = (None, None)
        self.height = dp(40)
        self.padding = [dp(16), dp(4), dp(16), dp(4)]
        self.spacing = dp(3)
        self.md_bg_color = [0, 0, 0, 0]

        if StudioPaginationBar._panel_dark is None:
            StudioPaginationBar._panel_dark = CoreImage(
                io.BytesIO(base64.b64decode(pagination_assets.PANEL_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioPaginationBar._panel_green = CoreImage(
                io.BytesIO(base64.b64decode(getattr(pagination_assets, "PANEL_GREEN_B64", pagination_assets.PANEL_DARK_B64))),
                ext="png",
                mipmap=True,
            ).texture
            StudioPaginationBar._panel_light = CoreImage(
                io.BytesIO(base64.b64decode(pagination_assets.PANEL_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        with self.canvas.before:
            Color(1, 1, 1, 1)
            self._bg_rect = Rectangle(
                texture=self._panel_dark,
                pos=self.pos,
                size=self.size,
            )

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)

        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

        self.bind(pos=self._update_bg, size=self._update_bg)

        self.jump_back_arrow = StudioPaginationPad(
            arrow_type="first", on_press=self._go_back_10, width=dp(36)
        )
        self.prev_arrow = StudioPaginationPad(
            arrow_type="prev", on_press=self._go_prev_page, width=dp(36)
        )
        self.page_display = StudioMixerPageDisplay()
        self.next_arrow = StudioPaginationPad(
            arrow_type="next", on_press=self._go_next_page, width=dp(36)
        )
        self.jump_forward_arrow = StudioPaginationPad(
            arrow_type="last", on_press=self._go_forward_10, width=dp(36)
        )

        self.add_widget(self.jump_back_arrow)
        self.add_widget(self.prev_arrow)
        self.add_widget(self.page_display)
        self.add_widget(self.next_arrow)
        self.add_widget(self.jump_forward_arrow)

        self._update_width()
        self.update_theme_colors()

    def _update_bg(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size

        if self.width > dp(40):
            side_pad = max(dp(14), self.width * (38.0 / 640.0))
            pad_v = self.height * (13.0 / 116.0)
            inner_pad_v = pad_v + dp(1.5)
            self.padding = [side_pad + dp(2), inner_pad_v, side_pad + dp(2), inner_pad_v]
            _draw_pag_bay_rim(
                self._rim_group,
                self.x + side_pad,
                self.y + pad_v,
                self.width - side_pad * 2,
                self.height - pad_v * 2,
                settings_manager.theme,
                radius_dp=7,
            )

        _draw_pag_screws(
            self._screws_group,
            self.x,
            self.y,
            self.width,
            self.height,
            settings_manager.theme,
            inset_x_ratio=(20.0 / 640.0),
        )

    def on_touch_down(self, touch):
        if self.parent is not None and self.parent.height < dp(10):
            return False
        return super().on_touch_down(touch)

    def _update_width(self):
        self.width = (
            self.padding[0]
            + self.padding[2]
            + self.jump_back_arrow.width
            + self.prev_arrow.width
            + self.page_display.width
            + self.next_arrow.width
            + self.jump_forward_arrow.width
            + self.spacing * 4
        )

    def set_total(self, total_items, per_page, current_page=0, on_click=None):
        if on_click:
            self.on_page_select = on_click
        new_total_pages = max(1, (total_items + per_page - 1) // per_page)
        if (
            self._last_total == total_items
            and self._last_per_page == per_page
            and self.total_pages == new_total_pages
        ):
            self.set_current_page(current_page)
            return
        self._last_total = total_items
        self._last_per_page = per_page
        self.total_pages = new_total_pages
        self.current_page_index = max(0, min(current_page, self.total_pages - 1))
        self._apply_page(animate=False)
        self.update_theme_colors()

    def set_current_page(self, page):
        new_page = max(0, min(page, self.total_pages - 1))
        changed = new_page != self.current_page_index
        self.current_page_index = new_page
        self._apply_page(animate=changed)

    def _apply_page(self, animate=False):
        self.page_display.text = str(self.current_page_index + 1)
        digits = len(str(self.total_pages))
        self.page_display.width = dp(54) if digits <= 2 else dp(66)
        if animate:
            self.page_display.pulse()

        at_first = self.current_page_index == 0
        at_last = self.current_page_index >= self.total_pages - 1
        self.jump_back_arrow.set_enabled(not at_first)
        self.prev_arrow.set_enabled(not at_first)
        self.next_arrow.set_enabled(not at_last)
        self.jump_forward_arrow.set_enabled(not at_last)
        self._update_width()

    def _go_back_10(self):
        if self.current_page_index <= 0:
            return
        new_index = max(0, self.current_page_index - 10)
        self.current_page_index = new_index
        self._apply_page(animate=True)
        if self.on_page_select:
            self.on_page_select(new_index)

    def _go_prev_page(self):
        if self.current_page_index <= 0:
            return
        new_index = self.current_page_index - 1
        self.current_page_index = new_index
        self._apply_page(animate=True)
        if self.on_page_select:
            self.on_page_select(new_index)

    def _go_next_page(self):
        if self.current_page_index >= self.total_pages - 1:
            return
        new_index = self.current_page_index + 1
        self.current_page_index = new_index
        self._apply_page(animate=True)
        if self.on_page_select:
            self.on_page_select(new_index)

    def _go_forward_10(self):
        if self.current_page_index >= self.total_pages - 1:
            return
        new_index = min(self.total_pages - 1, self.current_page_index + 10)
        self.current_page_index = new_index
        self._apply_page(animate=True)
        if self.on_page_select:
            self.on_page_select(new_index)

    @staticmethod
    def _get_theme_glow(theme_id):
        if theme_id == "light":
            return [0.08, 0.58, 0.30, 1.0]
        elif theme_id == "dark":
            return [1.0, 0.50, 0.0, 1.0]
        return [0.18, 0.88, 0.28, 1.0]

    def update_theme_colors(self):
        theme_id = settings_manager.theme
        glow = self._get_theme_glow(theme_id)
        if theme_id == "light":
            self._bg_rect.texture = self._panel_light
        elif theme_id == "green":
            self._bg_rect.texture = self._panel_green
        else:
            self._bg_rect.texture = self._panel_dark
        self.page_display.led_color = glow
        for pad in (
            self.jump_back_arrow,
            self.prev_arrow,
            self.next_arrow,
            self.jump_forward_arrow,
        ):
            pad.accent_color = glow
        self._update_bg()


class StudioFavoritesCounterBar(FloatLayout):
    """Студийный LED-индикатор счётчика '7 | 28' с векторными винтами и рамкой ниши."""

    current_val = StringProperty("0")
    total_val = StringProperty("0")
    status_text = StringProperty("")
    is_error = BooleanProperty(False)
    led_color = ListProperty([0.18, 0.95, 0.38, 1.0])

    _panel_dark = None
    _panel_green = None
    _panel_light = None

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (None, None)
        self.height = dp(32)
        self.width = dp(126)

        if StudioFavoritesCounterBar._panel_dark is None:
            StudioFavoritesCounterBar._panel_dark = CoreImage(
                io.BytesIO(base64.b64decode(pagination_assets.COUNTER_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioFavoritesCounterBar._panel_green = CoreImage(
                io.BytesIO(base64.b64decode(getattr(pagination_assets, "COUNTER_GREEN_B64", pagination_assets.COUNTER_DARK_B64))),
                ext="png",
                mipmap=True,
            ).texture
            StudioFavoritesCounterBar._panel_light = CoreImage(
                io.BytesIO(base64.b64decode(pagination_assets.COUNTER_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        self.left_label = Label(
            text="0",
            font_size=sp(14),
            bold=True,
            halign="right",
            valign="middle",
            size_hint=(0.43, 1),
            pos_hint={"x": 0.04, "center_y": 0.5},
        )
        self.sep_label = Label(
            text="|",
            font_size=sp(14),
            bold=True,
            halign="center",
            valign="middle",
            size_hint=(0.10, 1),
            pos_hint={"center_x": 0.5, "center_y": 0.52},
        )
        self.right_label = Label(
            text="0",
            font_size=sp(14),
            bold=True,
            halign="left",
            valign="middle",
            size_hint=(0.43, 1),
            pos_hint={"right": 0.96, "center_y": 0.5},
        )
        self.status_label = Label(
            text="",
            font_size=sp(12),
            bold=True,
            halign="center",
            valign="middle",
            size_hint=(0.90, 1),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
            opacity=0,
        )

        self.left_label.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        self.right_label.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        self.status_label.bind(size=lambda inst, val: setattr(inst, "text_size", val))

        self.add_widget(self.left_label)
        self.add_widget(self.sep_label)
        self.add_widget(self.right_label)
        self.add_widget(self.status_label)

        self.bind(
            pos=self._redraw,
            size=self._redraw,
            led_color=self._apply_colors,
            is_error=self._apply_colors,
        )
        self.update_theme_colors()

    def set_counts(self, current_count, total_count):
        self.status_text = ""
        self.is_error = False
        self.current_val = str(current_count)
        self.total_val = str(total_count)
        self.left_label.text = self.current_val
        self.right_label.text = self.total_val
        self.left_label.opacity = 1
        self.sep_label.opacity = 1
        self.right_label.opacity = 1
        self.status_label.opacity = 0
        digits = len(self.current_val) + len(self.total_val)
        self.width = dp(126) if digits <= 4 else dp(148)
        self._apply_colors()

    def set_status(self, text, is_error=False):
        self.status_text = text
        self.is_error = bool(is_error)
        self.left_label.opacity = 0
        self.sep_label.opacity = 0
        self.right_label.opacity = 0
        self.status_label.text = text
        self.status_label.opacity = 1
        self.width = min(dp(310), max(dp(190), dp(len(text) * 7.2 + 44)))
        self._apply_colors()

    def update_theme_colors(self):
        theme_id = settings_manager.theme
        if theme_id == "light":
            self.led_color = [0.12, 0.85, 0.45, 1.0]
        elif theme_id == "dark":
            self.led_color = [1.0, 0.52, 0.04, 1.0]
        else:
            self.led_color = [0.18, 0.95, 0.38, 1.0]

    def _apply_colors(self, *args):
        if self.is_error:
            r, g, b = 1.0, 0.28, 0.28
        else:
            r, g, b, _ = self.led_color
        bright = [min(1.0, r + 0.28), min(1.0, g + 0.28), min(1.0, b + 0.28), 1.0]
        self.left_label.color = bright
        self.right_label.color = bright
        self.sep_label.color = [r, g, b, 0.65]
        self.status_label.color = bright
        self._redraw()

    def _redraw(self, *args):
        self.canvas.before.clear()
        self.canvas.after.clear()
        if self.width <= 4 or self.height <= 4 or self.opacity < 0.05:
            return

        theme_id = settings_manager.theme
        if theme_id == "light":
            panel_tex = self._panel_light
        elif theme_id == "green":
            panel_tex = self._panel_green
        else:
            panel_tex = self._panel_dark

        if self.is_error:
            r, g, b = 1.0, 0.28, 0.28
        else:
            r, g, b, _ = self.led_color

        gx_n, gy_n, gw_n, gh_n = pagination_assets.COUNTER_META["glass_box_norm"]
        gx = self.x + gx_n * self.width
        gy = self.y + gy_n * self.height
        gw = gw_n * self.width
        gh = gh_n * self.height
        gr = pagination_assets.COUNTER_META["glass_radius_norm"] * self.height

        with self.canvas.before:
            Color(1, 1, 1, 1)
            Rectangle(texture=panel_tex, pos=self.pos, size=self.size)
            Color(r, g, b, 0.12)
            Rectangle(pos=(gx, gy), size=(gw, gh))

        with self.canvas.after:
            Color(r, g, b, 0.55)
            Line(rounded_rectangle=(gx, gy, gw, gh, gr, 48), width=dp(1.0))

        if self.status_label.opacity < 0.5:
            cx = gx + gw * 0.5
            with self.canvas.after:
                Color(r, g, b, 0.32)
                Line(points=[cx, gy + dp(4), cx, gy + gh - dp(4)], width=dp(1.0))

        # 4 круглых винта по углам счётчика
        dx = self.width * (19.0 / 360.0)
        dy = min(dp(6.5), self.height * 0.24)
        r_sc = dp(2.3)
        is_light = (theme_id == "light")

        positions = [
            (self.x + dx, self.y + self.height - dy),
            (self.x + self.width - dx, self.y + self.height - dy),
            (self.x + dx, self.y + dy),
            (self.x + self.width - dx, self.y + dy),
        ]

        with self.canvas.after:
            for sx, sy in positions:
                Color(0.45, 0.48, 0.50, 0.85) if is_light else Color(0.03, 0.04, 0.05, 0.96)
                Ellipse(pos=(sx - r_sc - dp(0.5), sy - r_sc - dp(0.5)), size=((r_sc + dp(0.5)) * 2, (r_sc + dp(0.5)) * 2))
                Color(0.77, 0.80, 0.83, 1.0) if is_light else Color(0.36, 0.38, 0.41, 1.0)
                Ellipse(pos=(sx - r_sc, sy - r_sc), size=(r_sc * 2, r_sc * 2))
                Color(0.96, 0.97, 0.98, 0.78) if is_light else Color(0.60, 0.63, 0.67, 0.55)
                Line(circle=(sx, sy, r_sc), width=dp(0.35))
                arm = r_sc * 0.55
                Color(0.34, 0.36, 0.39, 0.90) if is_light else Color(0.08, 0.09, 0.11, 0.94)
                Line(points=[sx - arm, sy, sx + arm, sy], width=dp(0.5), cap="none")
                Line(points=[sx, sy - arm, sx, sy + arm], width=dp(0.5), cap="none")