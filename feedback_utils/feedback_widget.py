# feedback_utils/feedback_widget.py
import base64
import io
from datetime import datetime

from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, InstructionGroup, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, ListProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDIcon, MDLabel

from chord_utils.menu_widget import draw_chords_bay_rim, draw_chords_screws
from songs_alfa_utils.menu_widget import _draw_crisp_hardware_key
from state.settings_state import settings_state as settings_manager
from utils.notifications import notify

try:
    from data.feedback import feedback_assets
    if getattr(feedback_assets, "ASSETS_VERSION", "") != "v3_rack":
        raise ImportError("Outdated feedback_assets")
except ImportError:
    from feedback_utils.feedback_generator import save_feedback_assets
    save_feedback_assets()
    from data.feedback import feedback_assets


SUPPORT_EMAIL = "support@guitarfans.ru"


def get_feedback_palette(theme_id):
    if theme_id == "light":
        return {
            "accent": [0.08, 0.58, 0.30, 1.0],
            "text_primary": [0.10, 0.16, 0.13, 1.0],
            "text_secondary": [0.34, 0.42, 0.38, 0.92],
            "hint": [0.42, 0.48, 0.45, 0.90],
            "well_outer": [0.72, 0.76, 0.78, 1.0],
            "well_bg": [0.87, 0.90, 0.91, 1.0],
            "well_shadow": [0.0, 0.0, 0.0, 0.12],
            "admin_bubble_bg": [0.94, 0.96, 0.95, 1.0],
            "admin_bubble_line": [0.34, 0.44, 0.40, 0.42],
            "user_bubble_bg": [0.08, 0.58, 0.30, 0.15],
            "user_bubble_line": [0.08, 0.58, 0.30, 0.62],
        }
    elif theme_id == "dark":
        return {
            "accent": [1.0, 0.52, 0.04, 1.0],
            "text_primary": [0.96, 0.97, 0.98, 1.0],
            "text_secondary": [0.70, 0.74, 0.78, 0.88],
            "hint": [0.54, 0.58, 0.63, 0.85],
            "well_outer": [0.18, 0.20, 0.23, 1.0],
            "well_bg": [0.045, 0.055, 0.07, 1.0],
            "well_shadow": [0.0, 0.0, 0.0, 0.55],
            "admin_bubble_bg": [0.10, 0.11, 0.14, 0.98],
            "admin_bubble_line": [0.45, 0.49, 0.55, 0.45],
            "user_bubble_bg": [1.0, 0.52, 0.04, 0.15],
            "user_bubble_line": [1.0, 0.52, 0.04, 0.60],
        }
    return {
        "accent": [0.18, 0.95, 0.38, 1.0],
        "text_primary": [0.94, 0.99, 0.96, 1.0],
        "text_secondary": [0.68, 0.82, 0.74, 0.88],
        "hint": [0.50, 0.66, 0.58, 0.85],
        "well_outer": [0.16, 0.21, 0.19, 1.0],
        "well_bg": [0.045, 0.070, 0.060, 1.0],
        "well_shadow": [0.0, 0.0, 0.0, 0.55],
        "admin_bubble_bg": [0.08, 0.12, 0.10, 0.98],
        "admin_bubble_line": [0.30, 0.52, 0.40, 0.45],
        "user_bubble_bg": [0.18, 0.95, 0.38, 0.14],
        "user_bubble_line": [0.18, 0.95, 0.38, 0.58],
    }


class _CopyEmailKey(ButtonBehavior, Widget):
    """Компактная аппаратная кнопка копирования почты."""

    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.95, 0.38, 1.0])

    def __init__(self, on_release=None, **kwargs):
        super().__init__(**kwargs)
        self._on_release_cb = on_release
        self.size_hint = (None, None)
        self.size = (dp(34), dp(34))
        self.pos_hint = {"center_y": 0.5}

        self._icon = MDIcon(
            icon="content-copy",
            font_size=sp(17),
            halign="center",
            valign="middle",
            size=(dp(20), dp(20)),
            theme_text_color="Custom",
        )
        self.add_widget(self._icon)

        self.bind(
            pos=self._redraw,
            size=self._redraw,
            is_pressed=self._redraw,
            accent_color=self._redraw,
        )
        self.update_theme_colors()

    def on_press(self):
        Clock.unschedule(self._reset)
        self.is_pressed = True

    def on_release(self):
        Clock.schedule_once(self._reset, 0.14)
        if self._on_release_cb:
            self._on_release_cb()

    def _reset(self, dt):
        self.is_pressed = False

    def update_theme_colors(self):
        pal = get_feedback_palette(settings_manager.theme)
        self.accent_color = pal["accent"]
        self._redraw()

    def _redraw(self, *args):
        self.canvas.before.clear()
        if self.width <= 4 or self.height <= 4:
            return
        is_light = settings_manager.theme == "light"
        r, g, b, _ = self.accent_color
        kx, ky, kw, kh = _draw_crisp_hardware_key(
            self.canvas.before,
            self.x,
            self.y,
            self.width,
            self.height,
            radius=dp(8),
            is_light=is_light,
            pressed=self.is_pressed,
            r=r,
            g=g,
            b=b,
            lit_rim=True,
        )
        col = (
            (0.06, 0.48, 0.24, 1.0)
            if is_light
            else (min(1.0, r + 0.25), min(1.0, g + 0.25), min(1.0, b + 0.25), 1.0)
        )
        self._icon.text_color = col
        self._icon.icon_color = col
        self._icon.pos = (round(kx + (kw - self._icon.width) * 0.5), round(ky + (kh - self._icon.height) * 0.5))


class StudioFeedbackEmailRack(FloatLayout):
    """Отдельная верхняя рэковая панель с почтой для связи (4 винта + тонкая рамка ниши)."""

    _dark_tex = None
    _green_tex = None
    _light_tex = None

    def __init__(self, email=SUPPORT_EMAIL, **kwargs):
        super().__init__(**kwargs)
        self.email = email
        self.size_hint = (1, None)
        self.height = dp(62)

        if StudioFeedbackEmailRack._dark_tex is None:
            StudioFeedbackEmailRack._dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(feedback_assets.MAIL_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioFeedbackEmailRack._green_tex = CoreImage(
                io.BytesIO(base64.b64decode(feedback_assets.MAIL_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioFeedbackEmailRack._light_tex = CoreImage(
                io.BytesIO(base64.b64decode(feedback_assets.MAIL_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        with self.canvas.before:
            Color(1, 1, 1, 1)
            self._bg_rect = Rectangle(texture=self._dark_tex, pos=self.pos, size=self.size)

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)

        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

        self.inner_box = MDBoxLayout(
            orientation="horizontal",
            size_hint=(None, None),
            padding=[dp(12), dp(4), dp(8), dp(4)],
            spacing=dp(10),
        )

        self.mail_icon = MDIcon(
            icon="email-outline",
            font_size=sp(20),
            size_hint=(None, None),
            size=(dp(22), dp(22)),
            pos_hint={"center_y": 0.5},
            halign="center",
            valign="middle",
            theme_text_color="Custom",
        )

        text_col = MDBoxLayout(orientation="vertical", size_hint=(1, 1), spacing=dp(1))
        self.caption_lbl = MDLabel(
            text="Почта для связи",
            font_size=sp(11),
            valign="bottom",
            max_lines=1,
            size_hint=(1, 0.45),
            theme_text_color="Custom",
        )
        self.email_lbl = MDLabel(
            text=self.email,
            font_size=sp(13.5),
            bold=True,
            valign="top",
            max_lines=1,
            size_hint=(1, 0.55),
            theme_text_color="Custom",
        )
        text_col.add_widget(self.caption_lbl)
        text_col.add_widget(self.email_lbl)

        self.copy_btn = _CopyEmailKey(on_release=self._copy_email)

        self.inner_box.add_widget(self.mail_icon)
        self.inner_box.add_widget(text_col)
        self.inner_box.add_widget(self.copy_btn)
        self.add_widget(self.inner_box)

        self.bind(pos=self._sync_layout, size=self._sync_layout)
        self.update_theme_colors()

    def _copy_email(self):
        try:
            Clipboard.copy(self.email)
            notify.success(f"Скопировано: {self.email}")
        except Exception:
            notify.info(self.email)

    def _sync_layout(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        if self.width <= 10 or self.height <= 10:
            return

        bx_n, by_n, bw_n, bh_n = feedback_assets.MAIL_META["bay_box_norm"]
        bay_x = self.x + bx_n * self.width
        bay_y = self.y + by_n * self.height
        bay_w = bw_n * self.width
        bay_h = bh_n * self.height

        self.inner_box.pos = (bay_x, bay_y)
        self.inner_box.size = (max(dp(20), bay_w), max(dp(16), bay_h))

        theme_id = settings_manager.theme
        draw_chords_bay_rim(self._rim_group, bay_x, bay_y, bay_w, bay_h, theme_id, radius_dp=8)
        draw_chords_screws(self._screws_group, self.x, self.y, self.width, self.height, theme_id)

    def update_theme_colors(self):
        theme_id = settings_manager.theme
        if theme_id == "light":
            self._bg_rect.texture = self._light_tex
        elif theme_id == "green":
            self._bg_rect.texture = self._green_tex
        else:
            self._bg_rect.texture = self._dark_tex

        pal = get_feedback_palette(theme_id)
        self.mail_icon.text_color = pal["accent"]
        self.caption_lbl.text_color = pal["text_secondary"]
        self.email_lbl.text_color = pal["accent"]
        self.copy_btn.update_theme_colors()
        self._sync_layout()


class StudioChatMessageBubble(MDBoxLayout):
    """Пузырь сообщения в чате (справа — пользователь, слева — администратор)."""

    def __init__(self, sender="admin", text="", timestamp="", **kwargs):
        super().__init__(**kwargs)
        self.sender = sender
        self.msg_text = text
        self.timestamp = timestamp
        self.orientation = "horizontal"
        self.size_hint = (1, None)
        self.adaptive_height = True
        self.padding = [dp(2), dp(2), dp(2), dp(2)]
        is_user = (sender == "user")

        if is_user:
            self.add_widget(Widget(size_hint_x=0.14))

        self.bubble = MDBoxLayout(
            orientation="vertical",
            size_hint=(0.86, None),
            adaptive_height=True,
            padding=[dp(12), dp(8), dp(12), dp(8)],
            spacing=dp(4),
        )
        with self.bubble.canvas.before:
            self._bg_col = Color(0.1, 0.12, 0.14, 0.96)
            self._bg_rect = RoundedRectangle(pos=self.bubble.pos, size=self.bubble.size, radius=[dp(12)], segments=24)
        with self.bubble.canvas.after:
            self._line_col = Color(0.2, 0.8, 0.4, 0.5)
            self._line = Line(
                rounded_rectangle=(self.bubble.x, self.bubble.y, self.bubble.width, self.bubble.height, dp(12), 24),
                width=dp(0.9),
            )
        self.bubble.bind(pos=self._sync_bubble, size=self._sync_bubble)

        head_row = MDBoxLayout(orientation="horizontal", size_hint=(1, None), height=dp(18), spacing=dp(6))
        self.sender_icon = MDIcon(
            icon="account-outline" if is_user else "headset",
            font_size=sp(14),
            size_hint=(None, None),
            size=(dp(15), dp(15)),
            pos_hint={"center_y": 0.5},
            halign="center",
            valign="middle",
            theme_text_color="Custom",
        )
        self.sender_lbl = MDLabel(
            text="Вы" if is_user else "Администратор",
            font_size=sp(11.5),
            bold=True,
            valign="middle",
            max_lines=1,
            size_hint=(1, 1),
            theme_text_color="Custom",
        )
        self.time_lbl = MDLabel(
            text=self.timestamp,
            font_size=sp(10.5),
            halign="right",
            valign="middle",
            max_lines=1,
            size_hint=(None, 1),
            adaptive_width=True,
            theme_text_color="Custom",
        )
        head_row.add_widget(self.sender_icon)
        head_row.add_widget(self.sender_lbl)
        head_row.add_widget(self.time_lbl)

        self.body_lbl = MDLabel(
            text=self.msg_text,
            font_size=sp(13.2),
            halign="left",
            valign="top",
            size_hint=(1, None),
            adaptive_height=True,
            line_height=1.28,
            theme_text_color="Custom",
        )
        self.body_lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (max(dp(40), w), None)))

        self.bubble.add_widget(head_row)
        self.bubble.add_widget(self.body_lbl)
        self.add_widget(self.bubble)

        if not is_user:
            self.add_widget(Widget(size_hint_x=0.14))

        self.update_theme_colors()

    def _sync_bubble(self, *args):
        self._bg_rect.pos = self.bubble.pos
        self._bg_rect.size = self.bubble.size
        self._line.rounded_rectangle = (
            self.bubble.x,
            self.bubble.y,
            self.bubble.width,
            self.bubble.height,
            dp(12),
            24,
        )

    def update_theme_colors(self):
        pal = get_feedback_palette(settings_manager.theme)
        is_user = (self.sender == "user")
        if is_user:
            self._bg_col.rgba = pal["user_bubble_bg"]
            self._line_col.rgba = pal["user_bubble_line"]
            self.sender_icon.text_color = pal["accent"]
            self.sender_lbl.text_color = pal["accent"]
        else:
            self._bg_col.rgba = pal["admin_bubble_bg"]
            self._line_col.rgba = pal["admin_bubble_line"]
            self.sender_icon.text_color = pal["accent"]
            self.sender_lbl.text_color = pal["text_primary"]
        self.time_lbl.text_color = pal["text_secondary"]
        self.body_lbl.text_color = pal["text_primary"]


class _FeedbackSendKey(ButtonBehavior, Widget):
    """Аппаратная студийная кнопка отправки сообщения в чате."""

    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.95, 0.38, 1.0])

    def __init__(self, on_release=None, **kwargs):
        super().__init__(**kwargs)
        self._on_release_cb = on_release
        self.size_hint = (None, None)
        self.size = (dp(44), dp(44))
        self._icon = MDIcon(
            icon="send",
            font_size=sp(19),
            halign="center",
            valign="middle",
            size=(dp(22), dp(22)),
            theme_text_color="Custom",
        )
        self.add_widget(self._icon)
        self.bind(
            pos=self._redraw,
            size=self._redraw,
            is_pressed=self._redraw,
            accent_color=self._redraw,
            disabled=self._redraw,
        )
        self.update_theme_colors()

    def on_press(self):
        if self.disabled:
            return
        Clock.unschedule(self._reset)
        self.is_pressed = True

    def on_release(self):
        if self.disabled:
            return
        Clock.schedule_once(self._reset, 0.14)
        if self._on_release_cb:
            self._on_release_cb()

    def _reset(self, dt):
        self.is_pressed = False

    def update_theme_colors(self):
        pal = get_feedback_palette(settings_manager.theme)
        self.accent_color = pal["accent"]
        self._redraw()

    def _redraw(self, *args):
        self.canvas.before.clear()
        if self.width <= 4 or self.height <= 4:
            return
        is_light = settings_manager.theme == "light"
        r, g, b, _ = self.accent_color
        kx, ky, kw, kh = _draw_crisp_hardware_key(
            self.canvas.before,
            self.x,
            self.y,
            self.width,
            self.height,
            radius=dp(11),
            is_light=is_light,
            pressed=self.is_pressed,
            r=r,
            g=g,
            b=b,
            lit_rim=not self.disabled,
        )
        alpha = 0.45 if self.disabled else 1.0
        col = (
            (0.06, 0.48, 0.24, alpha)
            if is_light
            else (min(1.0, r + 0.28), min(1.0, g + 0.28), min(1.0, b + 0.28), alpha)
        )
        self._icon.text_color = col
        self._icon.icon_color = col
        self._icon.pos = (round(kx + (kw - self._icon.width) * 0.5), round(ky + (kh - self._icon.height) * 0.5))


class _FeedbackInputWell(MDBoxLayout):
    """Полностью векторный утопленный рэковый слот ввода без пустых зазоров в углах."""

    def __init__(self, hint_text="Сообщение…", on_validate=None, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "horizontal"
        self.size_hint = (1, None)
        self.height = dp(44)
        self.padding = [dp(14), dp(2), dp(10), dp(2)]
        self.spacing = dp(8)

        with self.canvas.before:
            self._outer_col = Color(0.16, 0.21, 0.19, 1.0)
            self._outer_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(11)], segments=32)

            self._bg_col = Color(0.045, 0.070, 0.060, 1.0)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(9.5)], segments=32)

            self._sh_col = Color(0.0, 0.0, 0.0, 0.55)
            self._sh_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(8)], segments=24)

        with self.canvas.after:
            self._line_col = Color(0.18, 0.95, 0.38, 0.45)
            self._line = Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, dp(10.25), 32),
                width=dp(0.95),
            )
        self.bind(pos=self._sync_bg, size=self._sync_bg)

        self.text_input = TextInput(
            hint_text=hint_text,
            multiline=False,
            font_size=sp(14),
            background_normal="",
            background_active="",
            background_color=[0, 0, 0, 0],
            padding=[0, dp(9), 0, dp(9)],
            size_hint=(1, 1),
            write_tab=False,
            use_bubble=False,
            use_handles=False,
        )
        if on_validate:
            self.text_input.bind(on_text_validate=on_validate)

        self.text_input.bind(
            focus=self._on_focus,
            height=self._center_input_padding,
            line_height=self._center_input_padding,
        )

        self.add_widget(self.text_input)
        self.update_theme_colors()

    def _center_input_padding(self, *args):
        v_pad = max(0.0, (self.text_input.height - self.text_input.line_height) * 0.5)
        self.text_input.padding = [0, v_pad, 0, v_pad]

    def _sync_bg(self, *args):
        x, y, w, h = self.x, self.y, self.width, self.height
        if w <= dp(6) or h <= dp(6):
            return

        r_out = dp(11)
        pad = dp(1.5)
        r_in = max(dp(4), r_out - pad)

        self._outer_rect.pos = (x, y)
        self._outer_rect.size = (w, h)
        self._outer_rect.radius = [r_out]

        self._bg_rect.pos = (x + pad, y + pad)
        self._bg_rect.size = (w - pad * 2, h - pad * 2)
        self._bg_rect.radius = [r_in]

        sh_h = min(dp(4.5), (h - pad * 2) * 0.14)
        self._sh_rect.pos = (x + pad + dp(1), y + h - pad - sh_h)
        self._sh_rect.size = (max(dp(4), w - (pad + dp(1)) * 2), sh_h)
        self._sh_rect.radius = [r_in, r_in, dp(2), dp(2)]

        rim_off = pad * 0.5
        self._line.rounded_rectangle = (
            x + rim_off,
            y + rim_off,
            w - rim_off * 2,
            h - rim_off * 2,
            r_out - rim_off,
            32,
        )
        self._center_input_padding()

    def _on_focus(self, instance, focused):
        pal = get_feedback_palette(settings_manager.theme)
        r, g, b, _ = pal["accent"]
        if focused:
            self._line_col.rgba = (r, g, b, 0.92)
            self._line.width = dp(1.2)
        else:
            self._line_col.rgba = (r, g, b, 0.45)
            self._line.width = dp(0.95)

    @property
    def text(self):
        return self.text_input.text

    @text.setter
    def text(self, val):
        self.text_input.text = val

    def update_theme_colors(self):
        pal = get_feedback_palette(settings_manager.theme)
        self._outer_col.rgba = pal["well_outer"]
        self._bg_col.rgba = pal["well_bg"]
        self._sh_col.rgba = pal["well_shadow"]
        self.text_input.foreground_color = pal["text_primary"]
        self.text_input.hint_text_color = pal["hint"]
        self.text_input.cursor_color = pal["accent"]
        self._on_focus(self.text_input, self.text_input.focus)


class StudioFeedbackConsole(MDBoxLayout):
    """Основная рэковая консоль чата поддержки (4 винта + тонкая рамка ниши)."""

    _dark_tex = None
    _green_tex = None
    _light_tex = None

    def __init__(self, on_send_message=None, **kwargs):
        super().__init__(**kwargs)
        self.on_send_message = on_send_message
        self.orientation = "vertical"
        self.size_hint = (1, 1)
        self.padding = [dp(28), dp(16), dp(28), dp(16)]
        self.spacing = dp(8)

        if StudioFeedbackConsole._dark_tex is None:
            StudioFeedbackConsole._dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(feedback_assets.PANEL_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioFeedbackConsole._green_tex = CoreImage(
                io.BytesIO(base64.b64decode(feedback_assets.PANEL_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioFeedbackConsole._light_tex = CoreImage(
                io.BytesIO(base64.b64decode(feedback_assets.PANEL_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        with self.canvas.before:
            Color(1, 1, 1, 1)
            self._bg_rect = Rectangle(texture=self._dark_tex, pos=self.pos, size=self.size)

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)
        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

        self.chat_scroll = ScrollView(
            size_hint=(1, 1),
            do_scroll_x=False,
            bar_width=dp(2.5),
            scroll_type=["bars", "content"],
        )
        self.messages_box = MDBoxLayout(
            orientation="vertical",
            size_hint_y=None,
            adaptive_height=True,
            spacing=dp(8),
            padding=[dp(2), dp(2), dp(2), dp(4)],
        )
        self.messages_box.bind(minimum_height=self.messages_box.setter("height"))
        self.chat_scroll.add_widget(self.messages_box)
        self.add_widget(self.chat_scroll)

        input_row = MDBoxLayout(
            orientation="horizontal",
            size_hint=(1, None),
            height=dp(44),
            spacing=dp(8),
        )
        self.input_well = _FeedbackInputWell(
            hint_text="Сообщение…",
            on_validate=lambda inst: self._handle_send(),
        )
        self.send_btn = _FeedbackSendKey(on_release=self._handle_send)
        input_row.add_widget(self.input_well)
        input_row.add_widget(self.send_btn)
        self.add_widget(input_row)

        self._load_demo_messages()
        self.bind(pos=self._sync_layout, size=self._sync_layout)
        self.update_theme_colors()

    def _load_demo_messages(self):
        self.messages_box.clear_widgets()
        self.add_message(
            sender="admin",
            text="Здравствуйте! Напишите сюда ваш вопрос, идею или сообщение об ошибке — администратор ответит в этом чате.",
            timestamp="Сейчас",
            scroll_to_bottom=False,
        )

    def set_messages(self, messages: list):
        self.messages_box.clear_widgets()
        for msg in messages:
            ts = msg.get("time") or msg.get("timestamp") or ""
            self.messages_box.add_widget(
                StudioChatMessageBubble(
                    sender=msg.get("sender", "user"),
                    text=msg.get("text", ""),
                    timestamp=ts,
                )
            )
        Clock.schedule_once(lambda dt: setattr(self.chat_scroll, "scroll_y", 0.0), 0.05)

    def add_message(self, sender="user", text="", timestamp=None, scroll_to_bottom=True):
        if not text:
            return
        ts = timestamp or datetime.now().strftime("%H:%M")
        bubble = StudioChatMessageBubble(sender=sender, text=text, timestamp=ts)
        self.messages_box.add_widget(bubble)
        if scroll_to_bottom:
            Clock.schedule_once(lambda dt: setattr(self.chat_scroll, "scroll_y", 0.0), 0.05)

    def _handle_send(self):
        msg = (self.input_well.text or "").strip()
        if not msg:
            notify.warning("Введите сообщение")
            return
        self.input_well.text = ""
        if callable(self.on_send_message):
            self.on_send_message(msg)
        else:
            self.add_message(sender="user", text=msg)

    def _sync_layout(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        if self.width <= 10 or self.height <= 10:
            return

        bx_n, by_n, bw_n, bh_n = feedback_assets.PANEL_META["bay_box_norm"]
        bay_x = self.x + bx_n * self.width
        bay_y = self.y + by_n * self.height
        bay_w = bw_n * self.width
        bay_h = bh_n * self.height

        pad_x = self.width * bx_n + dp(10)
        pad_y = self.height * by_n + dp(10)
        new_pad = [pad_x, pad_y, pad_x, pad_y]
        if [round(v, 1) for v in self.padding] != [round(v, 1) for v in new_pad]:
            self.padding = new_pad

        theme_id = settings_manager.theme
        draw_chords_bay_rim(self._rim_group, bay_x, bay_y, bay_w, bay_h, theme_id, radius_dp=9)
        draw_chords_screws(self._screws_group, self.x, self.y, self.width, self.height, theme_id)

    def update_theme_colors(self):
        theme_id = settings_manager.theme
        if theme_id == "light":
            self._bg_rect.texture = self._light_tex
        elif theme_id == "green":
            self._bg_rect.texture = self._green_tex
        else:
            self._bg_rect.texture = self._dark_tex

        pal = get_feedback_palette(theme_id)
        self.chat_scroll.bar_color = pal["accent"]
        self.chat_scroll.bar_inactive_color = [pal["accent"][0], pal["accent"][1], pal["accent"][2], 0.25]
        self.input_well.update_theme_colors()
        self.send_btn.update_theme_colors()
        for child in self.messages_box.children:
            if hasattr(child, "update_theme_colors"):
                child.update_theme_colors()
        self._sync_layout()