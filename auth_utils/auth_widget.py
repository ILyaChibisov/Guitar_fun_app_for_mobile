# auth_utils/auth_widget.py
import base64
import io

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.text import Label as CoreLabel
from kivy.graphics import Color, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, ListProperty, StringProperty
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDIconButton
from kivymd.uix.label import MDIcon, MDLabel

from settings_utils.flag_widget import WavingFlagImage
from songs_alfa_utils.menu_widget import AlfaArrowPad, _draw_crisp_hardware_key
from state.settings_state import settings_state as settings_manager

try:
    from data.auth import auth_assets
except ImportError:
    from auth_utils.auth_generator import save_auth_assets
    save_auth_assets()
    from data.auth import auth_assets


def get_auth_theme_palette(theme_id):
    """Единая палитра авторизации под все 3 темы (green, dark, light)."""
    if theme_id == "light":
        return {
            "accent": [0.08, 0.58, 0.30, 1.0],
            "accent_bright": [0.06, 0.52, 0.26, 1.0],
            "text_primary": [0.10, 0.16, 0.13, 1.0],
            "text_secondary": [0.36, 0.44, 0.40, 0.92],
            "field_bg": [0.88, 0.91, 0.90, 1.0],
            "field_border": [0.55, 0.62, 0.58, 0.70],
            "hint": [0.44, 0.50, 0.47, 0.90],
        }
    elif theme_id == "dark":
        return {
            "accent": [1.0, 0.52, 0.04, 1.0],
            "accent_bright": [1.0, 0.68, 0.24, 1.0],
            "text_primary": [0.96, 0.97, 0.98, 1.0],
            "text_secondary": [0.70, 0.74, 0.78, 0.88],
            "field_bg": [0.06, 0.07, 0.09, 0.96],
            "field_border": [0.32, 0.36, 0.40, 0.55],
            "hint": [0.56, 0.60, 0.64, 0.82],
        }
    return {
        "accent": [0.18, 0.92, 0.40, 1.0],
        "accent_bright": [0.42, 1.0, 0.60, 1.0],
        "text_primary": [0.94, 0.99, 0.96, 1.0],
        "text_secondary": [0.68, 0.82, 0.74, 0.88],
        "field_bg": [0.05, 0.08, 0.07, 0.96],
        "field_border": [0.22, 0.45, 0.32, 0.60],
        "hint": [0.54, 0.68, 0.60, 0.82],
    }


class StudioAuthPanel(MDBoxLayout):
    """Студийная рэковая карточка окна авторизации с винтами и неоновой окантовкой ниши."""

    _dark_tex = None
    _green_tex = None
    _light_tex = None

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.padding = [dp(24), dp(18), dp(24), dp(18)]
        self.spacing = dp(10)

        if StudioAuthPanel._dark_tex is None:
            StudioAuthPanel._dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(auth_assets.PANEL_DARK_B64)), ext="png"
            ).texture
            StudioAuthPanel._green_tex = CoreImage(
                io.BytesIO(base64.b64decode(auth_assets.PANEL_GREEN_B64)), ext="png"
            ).texture
            StudioAuthPanel._light_tex = CoreImage(
                io.BytesIO(base64.b64decode(auth_assets.PANEL_LIGHT_B64)), ext="png"
            ).texture

        self.bind(pos=self._redraw, size=self._redraw)
        self.update_theme_colors()

    def update_theme_colors(self):
        self._redraw()

    def _redraw(self, *args):
        self.canvas.before.clear()
        self.canvas.after.clear()
        if self.width <= 10 or self.height <= 10:
            return

        theme_id = settings_manager.theme
        pal = get_auth_theme_palette(theme_id)
        if theme_id == "light":
            tex = self._light_tex
        elif theme_id == "green":
            tex = self._green_tex
        else:
            tex = self._dark_tex

        bx_n, by_n, bw_n, bh_n = auth_assets.AUTH_PANEL_META["bay_box_norm"]
        bx = self.x + bx_n * self.width
        by = self.y + by_n * self.height
        bw = bw_n * self.width
        bh = bh_n * self.height
        br = auth_assets.AUTH_PANEL_META["bay_radius_norm"] * self.height
        r, g, b, _ = pal["accent"]

        with self.canvas.before:
            Color(1, 1, 1, 1)
            Rectangle(texture=tex, pos=self.pos, size=self.size)

        with self.canvas.after:
            Color(r, g, b, 0.30 if theme_id != "light" else 0.38)
            Line(rounded_rectangle=(bx, by, bw, bh, br), width=dp(1.1))


class AuthLanguagePager(MDBoxLayout):
    """Компактный переключатель языков с 3D-флагами и стрелками < / >, синхронизированный с настройками."""

    LANGUAGES = [
        ("ru", "RU"),
        ("en", "EN"),
        ("es", "ES"),
        ("pt", "PT"),
        ("de", "DE"),
        ("fr", "FR"),
        ("it", "IT"),
        ("pl", "PL"),
        ("hu", "HU"),
        ("uk", "UK"),
        ("kk", "KK"),
        ("tr", "TR"),
    ]

    def __init__(self, on_lang_changed=None, **kwargs):
        super().__init__(**kwargs)
        self.on_lang_changed = on_lang_changed
        self.orientation = "horizontal"
        self.size_hint = (None, None)
        self.size = (dp(146), dp(34))
        self.padding = [dp(3), dp(3), dp(3), dp(3)]
        self.spacing = dp(4)

        with self.canvas.before:
            self._bg_col = Color(0, 0, 0, 0.45)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(10)])
        with self.canvas.after:
            self._line_col = Color(0.2, 0.8, 0.4, 0.35)
            self._line_rect = Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, dp(10)),
                width=dp(1.0),
            )

        self.bind(pos=self._sync_canvas, size=self._sync_canvas)

        self.left_btn = AlfaArrowPad(direction="left", on_release=lambda: self._step(-1))
        self.left_btn.width = dp(28)

        self.center_box = MDBoxLayout(
            orientation="horizontal",
            size_hint=(1, 1),
            spacing=dp(5),
            padding=[dp(2), 0, dp(2), 0],
        )
        self.flag_holder = AnchorLayout(anchor_x="center", anchor_y="center", size_hint=(None, 1), width=dp(30))
        self.code_label = MDLabel(
            text="RU",
            font_size=sp(12.5),
            bold=True,
            halign="center",
            valign="middle",
            theme_text_color="Custom",
        )
        self.center_box.add_widget(self.flag_holder)
        self.center_box.add_widget(self.code_label)

        self.right_btn = AlfaArrowPad(direction="right", on_release=lambda: self._step(1))
        self.right_btn.width = dp(28)

        self.add_widget(self.left_btn)
        self.add_widget(self.center_box)
        self.add_widget(self.right_btn)

        self.sync_from_settings()
        self.update_theme_colors()

    def _sync_canvas(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._line_rect.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(10))

    def sync_from_settings(self):
        cur = settings_manager.language
        codes = [c for c, _ in self.LANGUAGES]
        idx = codes.index(cur) if cur in codes else 0
        code, short = self.LANGUAGES[idx]
        self.code_label.text = short

        self.flag_holder.clear_widgets()
        self.flag_holder.add_widget(
            WavingFlagImage(lang_code=code, flag_width=dp(28), flag_height=dp(19))
        )

    def _step(self, delta):
        codes = [c for c, _ in self.LANGUAGES]
        cur = settings_manager.language
        idx = codes.index(cur) if cur in codes else 0
        new_code = codes[(idx + delta) % len(codes)]

        settings_manager.set_language(new_code)
        self.sync_from_settings()
        if self.on_lang_changed:
            self.on_lang_changed(new_code)

    def update_theme_colors(self):
        pal = get_auth_theme_palette(settings_manager.theme)
        self._bg_col.rgba = pal["field_bg"]
        r, g, b, _ = pal["accent"]
        self._line_col.rgba = (r, g, b, 0.35)
        self.code_label.text_color = pal["text_primary"]
        self.left_btn.update_theme_colors()
        self.right_btn.update_theme_colors()


class StudioAuthInput(FloatLayout):
    """Утопленное рэковое поле ввода, где сам TextInput занимает 100% площади рамки."""

    def __init__(self, hint_text="", icon_name="account-outline", password=False, on_validate=None, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (1, None)
        self.height = dp(48)
        self._is_password = password

        with self.canvas.before:
            self._bg_col = Color(0.06, 0.08, 0.09, 0.95)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(10)])
        with self.canvas.after:
            self._border_col = Color(0.3, 0.3, 0.3, 0.5)
            self._border_line = Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, dp(10)),
                width=dp(1.1),
            )

        self.bind(pos=self._sync_canvas, size=self._sync_canvas)

        # TextInput растянут на 100% площади контейнера (никаких мёртвых зон)
        self.text_input = TextInput(
            hint_text=hint_text,
            multiline=False,
            password=password,
            size_hint=(1, 1),
            pos_hint={"x": 0, "y": 0},
            font_size=sp(14.5),
            background_color=[0, 0, 0, 0],
            background_normal="",
            background_active="",
            padding=[dp(42), dp(12), dp(44) if password else dp(12), dp(12)],
            write_tab=False,
            use_bubble=False,
            use_handles=False,
            allow_copy=True,
        )
        if on_validate:
            self.text_input.bind(on_text_validate=on_validate)
        self.text_input.bind(
            focus=self._on_focus_change,
            height=self._center_text,
            line_height=self._center_text,
        )
        self.add_widget(self.text_input)

        # Иконка слева как декоративный слой (не перехватывает касания)
        self.icon_widget = MDIcon(
            icon=icon_name,
            font_size=sp(19),
            halign="center",
            valign="middle",
            size_hint=(None, None),
            size=(dp(24), dp(24)),
            pos_hint={"x": 0, "center_y": 0.5},
            theme_text_color="Custom",
        )
        self.add_widget(self.icon_widget)

        self.eye_btn = None
        if password:
            self.eye_btn = MDIconButton(
                icon="eye-off-outline",
                size_hint=(None, None),
                size=(dp(34), dp(34)),
                pos_hint={"right": 0.985, "center_y": 0.5},
                theme_icon_color="Custom",
                md_bg_color=[0, 0, 0, 0],
                ripple_scale=0,
                on_release=self._toggle_password_visibility,
            )
            self.add_widget(self.eye_btn)

        self.update_theme_colors()

    @property
    def text(self):
        return self.text_input.text

    @text.setter
    def text(self, val):
        self.text_input.text = val

    @property
    def hint_text(self):
        return self.text_input.hint_text

    @hint_text.setter
    def hint_text(self, val):
        self.text_input.hint_text = val

    def _center_text(self, *args):
        pad_y = max(0.0, (self.text_input.height - self.text_input.line_height) * 0.5)
        pad_r = dp(44) if self._is_password else dp(12)
        self.text_input.padding = [dp(42), pad_y, pad_r, pad_y]

    def _sync_canvas(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._border_line.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(10))
        self.icon_widget.pos = (self.x + dp(10), self.center_y - self.icon_widget.height * 0.5)
        self._center_text()

    def _toggle_password_visibility(self, *args):
        self.text_input.password = not self.text_input.password
        if self.eye_btn:
            self.eye_btn.icon = "eye-off-outline" if self.text_input.password else "eye-outline"
        self.text_input.focus = True

    def _on_focus_change(self, inst, focused):
        pal = get_auth_theme_palette(settings_manager.theme)
        r, g, b, _ = pal["accent"]
        if focused:
            self._border_col.rgba = (r, g, b, 0.92)
            self._border_line.width = dp(1.45)
            self.icon_widget.text_color = pal["accent"]
        else:
            self._border_col.rgba = pal["field_border"]
            self._border_line.width = dp(1.1)
            self.icon_widget.text_color = pal["text_secondary"]

    def update_theme_colors(self):
        pal = get_auth_theme_palette(settings_manager.theme)
        self._bg_col.rgba = pal["field_bg"]
        self.text_input.foreground_color = pal["text_primary"]
        self.text_input.hint_text_color = pal["hint"]
        self.text_input.cursor_color = pal["accent"]
        if self.eye_btn:
            self.eye_btn.icon_color = pal["text_secondary"]
        self._on_focus_change(self.text_input, self.text_input.focus)


class StudioAuthActionButton(ButtonBehavior, Widget):
    """Аппаратная металлическая кнопка входа / регистрации с неоновой подсветкой темы."""

    text = StringProperty("Войти")
    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.92, 0.40, 1.0])

    def __init__(self, text="Войти", on_release=None, **kwargs):
        super().__init__(**kwargs)
        self.text = text
        self._callback = on_release
        self.size_hint = (1, None)
        self.height = dp(48)
        self.bind(
            pos=self.update_canvas,
            size=self.update_canvas,
            text=self.update_canvas,
            is_pressed=self.update_canvas,
            accent_color=self.update_canvas,
            disabled=self.update_canvas,
        )
        self.update_theme_colors()

    def update_theme_colors(self):
        pal = get_auth_theme_palette(settings_manager.theme)
        self.accent_color = pal["accent"]
        self.update_canvas()

    def on_press(self):
        if self.disabled:
            return
        Clock.unschedule(self._reset_press)
        self.is_pressed = True

    def on_release(self):
        if self.disabled:
            return
        Clock.schedule_once(self._reset_press, 0.14)
        if self._callback:
            self._callback(self)

    def _reset_press(self, dt):
        self.is_pressed = False

    def update_canvas(self, *args):
        self.canvas.clear()
        if self.width <= 4 or self.height <= 4:
            return

        is_light = settings_manager.theme == "light"
        c = list(self.accent_color)
        r, g, b = float(c[0]), float(c[1]), float(c[2])

        kx, ky, kw, kh = _draw_crisp_hardware_key(
            self.canvas,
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

        with self.canvas:
            alpha = 0.45 if self.disabled else 1.0
            txt_col = (
                (0.06, 0.50, 0.24, alpha)
                if is_light
                else (min(1.0, r + 0.28), min(1.0, g + 0.28), min(1.0, b + 0.28), alpha)
            )
            lbl = CoreLabel(text=self.text, font_size=sp(15.5), bold=True, color=txt_col)
            lbl.refresh()
            tex = lbl.texture
            if tex:
                tcx = kx + kw * 0.5
                tcy = ky + kh * 0.5
                Color(1, 1, 1, 1)
                Rectangle(
                    texture=tex,
                    pos=(round(tcx - tex.width * 0.5), round(tcy - tex.height * 0.5)),
                    size=tex.size,
                )