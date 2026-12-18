# admin_feedback_utils/admin_feedback_widget.py
import base64
import io
from datetime import datetime

from kivy.clock import Clock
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
from songs_alfa_utils.menu_widget import AlfaArrowPad, _draw_crisp_hardware_key
from state.settings_state import settings_state as settings_manager
from utils.notifications import notify

try:
    from data.admin_feedback import admin_feedback_assets
    if getattr(admin_feedback_assets, "ASSETS_VERSION", "") != "v2_rack":
        raise ImportError("Outdated admin_feedback_assets")
except ImportError:
    from admin_feedback_utils.admin_feedback_generator import save_admin_feedback_assets
    save_admin_feedback_assets()
    from data.admin_feedback import admin_feedback_assets


def get_admin_feedback_palette(theme_id):
    if theme_id == "light":
        return {
            "accent": [0.08, 0.58, 0.30, 1.0],
            "text_primary": [0.10, 0.16, 0.13, 1.0],
            "text_secondary": [0.34, 0.42, 0.38, 0.92],
            "hint": [0.42, 0.48, 0.45, 0.90],
            "well_outer": [0.72, 0.76, 0.78, 1.0],
            "well_bg": [0.87, 0.90, 0.91, 1.0],
            "well_shadow": [0.0, 0.0, 0.0, 0.12],
            "user_bubble_bg": [0.94, 0.96, 0.95, 1.0],
            "user_bubble_line": [0.34, 0.44, 0.40, 0.42],
            "admin_bubble_bg": [0.08, 0.58, 0.30, 0.15],
            "admin_bubble_line": [0.08, 0.58, 0.30, 0.62],
            "badge_bg": [0.08, 0.58, 0.30, 1.0],
            "badge_text": [1.0, 1.0, 1.0, 1.0],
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
            "user_bubble_bg": [0.10, 0.11, 0.14, 0.98],
            "user_bubble_line": [0.45, 0.49, 0.55, 0.45],
            "admin_bubble_bg": [1.0, 0.52, 0.04, 0.15],
            "admin_bubble_line": [1.0, 0.52, 0.04, 0.60],
            "badge_bg": [1.0, 0.52, 0.04, 1.0],
            "badge_text": [0.08, 0.08, 0.08, 1.0],
        }
    return {
        "accent": [0.18, 0.95, 0.38, 1.0],
        "text_primary": [0.94, 0.99, 0.96, 1.0],
        "text_secondary": [0.68, 0.82, 0.74, 0.88],
        "hint": [0.50, 0.66, 0.58, 0.85],
        "well_outer": [0.16, 0.21, 0.19, 1.0],
        "well_bg": [0.045, 0.070, 0.060, 1.0],
        "well_shadow": [0.0, 0.0, 0.0, 0.55],
        "user_bubble_bg": [0.08, 0.12, 0.10, 0.98],
        "user_bubble_line": [0.30, 0.52, 0.40, 0.45],
        "admin_bubble_bg": [0.18, 0.95, 0.38, 0.14],
        "admin_bubble_line": [0.18, 0.95, 0.38, 0.58],
        "badge_bg": [0.18, 0.92, 0.40, 1.0],
        "badge_text": [0.04, 0.12, 0.07, 1.0],
    }


class _AdminRefreshKey(ButtonBehavior, Widget):
    """Компактная аппаратная кнопка обновления списка диалогов."""

    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.95, 0.38, 1.0])

    def __init__(self, on_release=None, **kwargs):
        super().__init__(**kwargs)
        self._on_release_cb = on_release
        self.size_hint = (None, None)
        self.size = (dp(34), dp(34))
        self.pos_hint = {"center_y": 0.5}

        self._icon = MDIcon(
            icon="refresh",
            font_size=sp(18),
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
        pal = get_admin_feedback_palette(settings_manager.theme)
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


class StudioAdminDialogRack(FloatLayout):
    """Верхняя рэковая панель выбора диалога с пользователем: < [Пользователь • статус] > + Обновить."""

    _dark_tex = None
    _green_tex = None
    _light_tex = None

    def __init__(self, on_dialog_changed=None, on_refresh=None, **kwargs):
        super().__init__(**kwargs)
        self.on_dialog_changed = on_dialog_changed
        self._dialogs = []
        self._index = 0

        self.size_hint = (1, None)
        self.height = dp(68)

        if StudioAdminDialogRack._dark_tex is None:
            StudioAdminDialogRack._dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_feedback_assets.DIALOG_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioAdminDialogRack._green_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_feedback_assets.DIALOG_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioAdminDialogRack._light_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_feedback_assets.DIALOG_LIGHT_B64)), ext="png", mipmap=True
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
            padding=[dp(8), dp(4), dp(8), dp(4)],
            spacing=dp(6),
        )

        self.prev_btn = AlfaArrowPad(direction="left", on_release=lambda: self._step(-1))
        self.prev_btn.width = dp(32)

        center_col = MDBoxLayout(orientation="vertical", size_hint=(1, 1), spacing=dp(1))

        top_line = MDBoxLayout(orientation="horizontal", size_hint=(1, 0.55), spacing=dp(6))
        self.user_icon = MDIcon(
            icon="account-circle-outline",
            font_size=sp(18),
            size_hint=(None, None),
            size=(dp(20), dp(20)),
            pos_hint={"center_y": 0.5},
            halign="center",
            valign="middle",
            theme_text_color="Custom",
        )
        self.user_lbl = MDLabel(
            text="Нет обращений",
            font_size=sp(13.5),
            bold=True,
            valign="middle",
            max_lines=1,
            shorten=True,
            shorten_from="right",
            size_hint=(1, 1),
            theme_text_color="Custom",
        )

        self.unread_box = MDBoxLayout(
            size_hint=(None, None),
            size=(dp(24), dp(18)),
            pos_hint={"center_y": 0.5},
            padding=[dp(2), 0, dp(2), 0],
        )
        with self.unread_box.canvas.before:
            self._badge_bg = Color(0.18, 0.92, 0.40, 1.0)
            self._badge_rect = RoundedRectangle(
                pos=self.unread_box.pos, size=self.unread_box.size, radius=[dp(6)], segments=16
            )
        self.unread_box.bind(
            pos=lambda inst, val: setattr(self._badge_rect, "pos", val),
            size=lambda inst, val: setattr(self._badge_rect, "size", val),
        )
        self.unread_lbl = MDLabel(
            text="0",
            font_size=sp(10.5),
            bold=True,
            halign="center",
            valign="middle",
            max_lines=1,
            theme_text_color="Custom",
        )
        self.unread_box.add_widget(self.unread_lbl)

        top_line.add_widget(self.user_icon)
        top_line.add_widget(self.user_lbl)
        top_line.add_widget(self.unread_box)

        self.sub_lbl = MDLabel(
            text="Диалог 0 из 0",
            font_size=sp(11),
            valign="top",
            max_lines=1,
            shorten=True,
            shorten_from="right",
            size_hint=(1, 0.45),
            theme_text_color="Custom",
        )

        center_col.add_widget(top_line)
        center_col.add_widget(self.sub_lbl)

        self.next_btn = AlfaArrowPad(direction="right", on_release=lambda: self._step(1))
        self.next_btn.width = dp(32)

        self.refresh_btn = _AdminRefreshKey(on_release=on_refresh)

        self.inner_box.add_widget(self.prev_btn)
        self.inner_box.add_widget(center_col)
        self.inner_box.add_widget(self.next_btn)
        self.inner_box.add_widget(self.refresh_btn)
        self.add_widget(self.inner_box)

        self.bind(pos=self._sync_layout, size=self._sync_layout)
        self.update_theme_colors()

    def set_dialogs(self, dialogs, keep_user_id=None):
        self._dialogs = list(dialogs or [])
        if not self._dialogs:
            self._index = 0
            self._render_current(notify_cb=True)
            return
        if keep_user_id is not None:
            for idx, d in enumerate(self._dialogs):
                if d.get("user_id") == keep_user_id:
                    self._index = idx
                    break
            else:
                self._index = min(self._index, len(self._dialogs) - 1)
        else:
            self._index = min(self._index, len(self._dialogs) - 1)
        self._render_current(notify_cb=True)

    def get_current_dialog(self):
        if 0 <= self._index < len(self._dialogs):
            return self._dialogs[self._index]
        return None

    def mark_current_read(self):
        dlg = self.get_current_dialog()
        if dlg:
            dlg["unread"] = 0
            self._render_current(notify_cb=False)

    def _step(self, delta):
        total = len(self._dialogs)
        if total <= 1:
            return
        self._index = (self._index + delta) % total
        self._render_current(notify_cb=True)

    def _render_current(self, notify_cb=True):
        total = len(self._dialogs)
        if total == 0:
            self.user_lbl.text = "Нет обращений"
            self.sub_lbl.text = "Ожидание сообщений"
            self.unread_box.opacity = 0
            if notify_cb and self.on_dialog_changed:
                self.on_dialog_changed(None)
            return

        dlg = self._dialogs[self._index]
        name = dlg.get("username") or f"User #{dlg.get('user_id', '?')}"
        sub_tag = dlg.get("tag", "")
        unread = int(dlg.get("unread", 0) or 0)

        self.user_lbl.text = name
        meta_parts = [f"Чат {self._index + 1} из {total}"]
        if sub_tag:
            meta_parts.append(sub_tag)
        self.sub_lbl.text = " • ".join(meta_parts)

        if unread > 0:
            self.unread_lbl.text = str(unread)
            self.unread_box.opacity = 1
        else:
            self.unread_lbl.text = "0"
            self.unread_box.opacity = 0

        if notify_cb and self.on_dialog_changed:
            self.on_dialog_changed(dlg)

    def _sync_layout(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        if self.width <= 10 or self.height <= 10:
            return

        bx_n, by_n, bw_n, bh_n = admin_feedback_assets.DIALOG_META["bay_box_norm"]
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

        pal = get_admin_feedback_palette(theme_id)
        self.user_icon.text_color = pal["accent"]
        self.user_lbl.text_color = pal["text_primary"]
        self.sub_lbl.text_color = pal["text_secondary"]
        self._badge_bg.rgba = pal["badge_bg"]
        self.unread_lbl.text_color = pal["badge_text"]
        self.prev_btn.update_theme_colors()
        self.next_btn.update_theme_colors()
        self.refresh_btn.update_theme_colors()
        self._sync_layout()


class StudioAdminChatBubble(MDBoxLayout):
    """Пузырь сообщения в админском чате (слева — пользователь, справа — администратор)."""

    def __init__(self, sender="user", sender_name="Пользователь", text="", timestamp="", **kwargs):
        super().__init__(**kwargs)
        self.sender = sender
        self.sender_name = sender_name
        self.msg_text = text
        self.timestamp = timestamp

        self.orientation = "horizontal"
        self.size_hint = (1, None)
        self.adaptive_height = True
        self.padding = [dp(2), dp(2), dp(2), dp(2)]

        is_admin = (sender == "admin")
        if is_admin:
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
            icon="shield-crown-outline" if is_admin else "account-outline",
            font_size=sp(14),
            size_hint=(None, None),
            size=(dp(15), dp(15)),
            pos_hint={"center_y": 0.5},
            halign="center",
            valign="middle",
            theme_text_color="Custom",
        )
        self.sender_lbl = MDLabel(
            text="Вы (Админ)" if is_admin else self.sender_name,
            font_size=sp(11.5),
            bold=True,
            valign="middle",
            max_lines=1,
            shorten=True,
            shorten_from="right",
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

        if not is_admin:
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
        pal = get_admin_feedback_palette(settings_manager.theme)
        is_admin = (self.sender == "admin")
        if is_admin:
            self._bg_col.rgba = pal["admin_bubble_bg"]
            self._line_col.rgba = pal["admin_bubble_line"]
            self.sender_icon.text_color = pal["accent"]
            self.sender_lbl.text_color = pal["accent"]
        else:
            self._bg_col.rgba = pal["user_bubble_bg"]
            self._line_col.rgba = pal["user_bubble_line"]
            self.sender_icon.text_color = pal["accent"]
            self.sender_lbl.text_color = pal["text_primary"]
        self.time_lbl.text_color = pal["text_secondary"]
        self.body_lbl.text_color = pal["text_primary"]


class _AdminReplySendKey(ButtonBehavior, Widget):
    """Аппаратная студийная кнопка отправки ответа администратора."""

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
        pal = get_admin_feedback_palette(settings_manager.theme)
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


class _AdminReplyInputWell(MDBoxLayout):
    """Полностью векторный утопленный рэковый слот ввода ответа без пустых зазоров в углах."""

    def __init__(self, hint_text="Ответ пользователю…", on_validate=None, **kwargs):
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
        pal = get_admin_feedback_palette(settings_manager.theme)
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
        pal = get_admin_feedback_palette(settings_manager.theme)
        self._outer_col.rgba = pal["well_outer"]
        self._bg_col.rgba = pal["well_bg"]
        self._sh_col.rgba = pal["well_shadow"]
        self.text_input.foreground_color = pal["text_primary"]
        self.text_input.hint_text_color = pal["hint"]
        self.text_input.cursor_color = pal["accent"]
        self._on_focus(self.text_input, self.text_input.focus)


class StudioAdminChatConsole(MDBoxLayout):
    """Рэковая консоль переписки администратора с выбранным пользователем."""

    _dark_tex = None
    _green_tex = None
    _light_tex = None

    def __init__(self, on_send_reply=None, **kwargs):
        super().__init__(**kwargs)
        self.on_send_reply = on_send_reply
        self._active_dialog = None
        self.orientation = "vertical"
        self.size_hint = (1, 1)
        self.padding = [dp(28), dp(16), dp(28), dp(16)]
        self.spacing = dp(8)

        if StudioAdminChatConsole._dark_tex is None:
            StudioAdminChatConsole._dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_feedback_assets.CHAT_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioAdminChatConsole._green_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_feedback_assets.CHAT_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioAdminChatConsole._light_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_feedback_assets.CHAT_LIGHT_B64)), ext="png", mipmap=True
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
        self.input_well = _AdminReplyInputWell(
            hint_text="Ответ пользователю…",
            on_validate=lambda inst: self._handle_send(),
        )
        self.send_btn = _AdminReplySendKey(on_release=self._handle_send)
        input_row.add_widget(self.input_well)
        input_row.add_widget(self.send_btn)
        self.add_widget(input_row)

        self.bind(pos=self._sync_layout, size=self._sync_layout)
        self.update_theme_colors()

    def load_dialog(self, dialog: dict):
        self._active_dialog = dialog
        self.messages_box.clear_widgets()

        if not dialog:
            pal = get_admin_feedback_palette(settings_manager.theme)
            lbl = MDLabel(
                text="Выберите диалог сверху",
                font_size=sp(13.5),
                halign="center",
                valign="middle",
                size_hint_y=None,
                height=dp(80),
                theme_text_color="Custom",
                text_color=pal["text_secondary"],
            )
            self.messages_box.add_widget(lbl)
            self.send_btn.disabled = True
            return

        self.send_btn.disabled = False
        user_name = dialog.get("username") or f"User #{dialog.get('user_id', '?')}"
        for msg in dialog.get("messages", []):
            self.messages_box.add_widget(
                StudioAdminChatBubble(
                    sender=msg.get("sender", "user"),
                    sender_name=user_name,
                    text=msg.get("text", ""),
                    timestamp=msg.get("timestamp", ""),
                )
            )
        Clock.schedule_once(lambda dt: setattr(self.chat_scroll, "scroll_y", 0.0), 0.05)

    def append_reply(self, text: str, timestamp=None):
        if not text or not self._active_dialog:
            return
        ts = timestamp or datetime.now().strftime("%H:%M")
        self._active_dialog.setdefault("messages", []).append(
            {"sender": "admin", "text": text, "timestamp": ts}
        )
        self.messages_box.add_widget(
            StudioAdminChatBubble(
                sender="admin",
                sender_name="Вы (Админ)",
                text=text,
                timestamp=ts,
            )
        )
        Clock.schedule_once(lambda dt: setattr(self.chat_scroll, "scroll_y", 0.0), 0.05)

    def _handle_send(self):
        if not self._active_dialog:
            return
        msg = (self.input_well.text or "").strip()
        if not msg:
            notify.warning("Введите текст ответа")
            return
        self.input_well.text = ""
        self.append_reply(msg)
        if self.on_send_reply:
            self.on_send_reply(self._active_dialog, msg)
        else:
            notify.info("Отправка ответа на сервер будет подключена позже")

    def _sync_layout(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        if self.width <= 10 or self.height <= 10:
            return

        bx_n, by_n, bw_n, bh_n = admin_feedback_assets.CHAT_META["bay_box_norm"]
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

        pal = get_admin_feedback_palette(theme_id)
        self.chat_scroll.bar_color = pal["accent"]
        self.chat_scroll.bar_inactive_color = [pal["accent"][0], pal["accent"][1], pal["accent"][2], 0.25]
        self.input_well.update_theme_colors()
        self.send_btn.update_theme_colors()
        for child in self.messages_box.children:
            if hasattr(child, "update_theme_colors"):
                child.update_theme_colors()
            elif isinstance(child, MDLabel):
                child.text_color = pal["text_secondary"]
        self._sync_layout()