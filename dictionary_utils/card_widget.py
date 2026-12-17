# dictionary_utils/card_widget.py
import base64
import io

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, InstructionGroup, Line, PushMatrix, PopMatrix, Rectangle, Rotate, Scale
from kivy.metrics import dp, sp
from kivy.properties import ListProperty, NumericProperty
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.widget import Widget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel

from favorites_utils.pagination_widget import (
    StudioPaginationBar as DictionaryPaginationBar,
    StudioFavoritesCounterBar as DictionaryCounterBar,
)
from songs_alfa_utils.menu_widget import (
    StudioAlphabetRow,
    StudioFlagBadge,
    StudioLetterKey,
    StudioSongsHeaderBlock,
    draw_songs_bay_rim,
    draw_songs_screws,
)
from state.settings_state import settings_state as settings_manager

try:
    from data.dictionary import card_assets
except ImportError:
    from dictionary_utils.card_generator import save_dictionary_card_assets
    save_dictionary_card_assets()
    from data.dictionary import card_assets


class DictionaryAlphabetRow(StudioAlphabetRow):
    """Лента алфавита словаря: строгий выбор языка RU или EN (как в DictionaryScreen)."""

    RU_DICT_LETTERS = list("АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЫЭЮЯ")
    EN_DICT_LETTERS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")

    def _populate_items(self, force=False):
        if not force and self._built_language == self.current_language and self.buttons:
            return

        self.container.clear_widgets()
        self.buttons = []

        if self.current_language == "ru":
            groups = [("ru", self.RU_DICT_LETTERS, True)]
        else:
            groups = [("en", self.EN_DICT_LETTERS, True)]

        total_width = dp(6)
        for group_type, letters, show_flag in groups:
            if show_flag:
                flag = StudioFlagBadge(
                    flag_type=group_type,
                    rus_tex=self._rus_tex,
                    eng_tex=self._eng_tex,
                )
                self.container.add_widget(flag)
                total_width += flag.width + dp(2)
            for letter in letters:
                btn = StudioLetterKey(text=letter, on_press=self._on_letter_press)
                if letter == self.current_selection:
                    btn.set_selected(True)
                self.buttons.append(btn)
                self.container.add_widget(btn)
                total_width += btn.width + dp(2)

        self.container.width = total_width + dp(6)
        self._built_language = self.current_language


class StudioDictionaryHeaderBlock(StudioSongsHeaderBlock):
    """Двухъярусная студийная консоль словаря: верх — алфавит словаря, низ — поиск."""

    def __init__(
        self,
        on_letter_press=None,
        on_search=None,
        on_clear=None,
        current_language="ru",
        rus_tex=None,
        eng_tex=None,
        **kwargs,
    ):
        super().__init__(
            on_letter_press=on_letter_press,
            on_search=on_search,
            on_clear=on_clear,
            current_language=current_language,
            rus_tex=rus_tex,
            eng_tex=eng_tex,
            **kwargs,
        )
        self.remove_widget(self.alphabet_row)
        self.alphabet_row = DictionaryAlphabetRow(
            on_letter_press=self._forward_letter_press,
            current_language=current_language,
            rus_tex=rus_tex,
            eng_tex=eng_tex,
        )
        self._external_on_letter_press = on_letter_press
        self.add_widget(self.alphabet_row)
        self._sync_layout()
        self.update_theme_colors()

    def _forward_letter_press(self, letter):
        if self._external_on_letter_press:
            self._external_on_letter_press(letter.lower())

    def set_current_letter(self, letter):
        super().set_current_letter(letter.upper() if letter else None)

    def update_language(self):
        from localization.localization import get_text
        self.search_field.hint_text = get_text("search", "Поиск")
        self.search_btn.text = get_text("find", "Найти")


class MetallicBooksIcon(Widget):
    """Металлизированная 4x SSAA иконка стопки книг с подсветкой при нажатии."""

    glow_alpha = NumericProperty(0.0)
    icon_scale = NumericProperty(1.0)
    icon_angle = NumericProperty(0.0)
    accent_color = ListProperty([0.18, 0.88, 0.28, 1.0])

    _loaded = False
    _dark_tex = None
    _light_tex = None
    _mask_tex = None

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (None, 1)
        self.width = dp(36)

        if not MetallicBooksIcon._loaded:
            def _load(b64_str):
                return CoreImage(io.BytesIO(base64.b64decode(b64_str)), ext="png", mipmap=True).texture

            MetallicBooksIcon._dark_tex = _load(card_assets.BOOKS_DARK_B64)
            MetallicBooksIcon._light_tex = _load(card_assets.BOOKS_LIGHT_B64)
            MetallicBooksIcon._mask_tex = _load(card_assets.BOOKS_MASK_B64)
            MetallicBooksIcon._loaded = True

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

        is_light = settings_manager.theme == "light"
        metal_tex = self._light_tex if is_light else self._dark_tex
        mask_tex = self._mask_tex
        if metal_tex is None or mask_tex is None:
            return

        icx, icy = self.center
        ico_s = round(min(self.width, self.height) * 0.84)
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


class StudioDictionaryTermCard(FloatLayout):
    """Компактная студийная карточка термина словаря (dp(48)) с векторными винтами и тонкими рамками."""

    CARD_HEIGHT = dp(48)
    TAP_THRESHOLD = dp(15)
    LONG_PRESS_TIME = 0.5
    LONG_PRESS_MOVE_TOLERANCE = dp(10)

    press_glow = NumericProperty(0.0)
    card_scale = NumericProperty(1.0)
    accent_color = ListProperty([0.18, 0.88, 0.28, 1.0])

    _panel_dark_tex = None
    _panel_green_tex = None
    _panel_light_tex = None

    def __init__(self, term_id=0, name="", on_click=None, **kwargs):
        super().__init__(**kwargs)
        self.term_id = term_id
        self.name = name
        self.on_click_callback = on_click

        self._touch_down_pos = None
        self._long_press_event = None
        self._long_press_triggered = False

        self.size_hint = (1, None)
        self.height = self.CARD_HEIGHT

        if StudioDictionaryTermCard._panel_dark_tex is None:
            StudioDictionaryTermCard._panel_dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(card_assets.TERM_CARD_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioDictionaryTermCard._panel_green_tex = CoreImage(
                io.BytesIO(base64.b64decode(card_assets.TERM_CARD_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioDictionaryTermCard._panel_light_tex = CoreImage(
                io.BytesIO(base64.b64decode(card_assets.TERM_CARD_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)

        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

        self.content = MDBoxLayout(
            orientation="horizontal",
            size_hint=(None, None),
            pos=self.pos,
            size=self.size,
            padding=[dp(24), dp(4), dp(24), dp(4)],
            spacing=dp(8),
            md_bg_color=[0, 0, 0, 0],
        )

        self.icon = MetallicBooksIcon()
        self.name_label = MDLabel(
            font_size=sp(15),
            theme_text_color="Custom",
            bold=True,
            shorten=True,
            shorten_from="right",
            valign="middle",
            size_hint_x=1,
        )
        self.name_label.bind(width=lambda inst, val: setattr(inst, "text_size", (val, inst.height)))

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
        self.content.add_widget(self.name_label)
        self.content.add_widget(self.arrow)
        self.add_widget(self.content)

        self.name_label.text = name
        self.bind(
            pos=self._redraw_frame,
            size=self._redraw_frame,
            opacity=self._redraw_frame,
            press_glow=self._redraw_frame,
            card_scale=self._redraw_frame,
            accent_color=self._redraw_frame,
        )
        self.update_theme_colors()

    @staticmethod
    def _get_theme_palette(theme_id):
        if theme_id == "light":
            return {
                "accent": [0.06, 0.56, 0.28, 1.0],
                "primary": [0.06, 0.54, 0.28, 1.0],
            }
        elif theme_id == "dark":
            return {
                "accent": [1.0, 0.52, 0.04, 1.0],
                "primary": [1.0, 0.62, 0.14, 1.0],
            }
        return {
            "accent": [0.18, 0.95, 0.38, 1.0],
            "primary": [1.0, 1.0, 1.0, 1.0],
        }

    def update_data(self, term_id, name, on_click):
        self.term_id = term_id
        self.name = name
        self.on_click_callback = on_click
        self.name_label.text = name

    def update_theme_colors(self):
        pal = self._get_theme_palette(settings_manager.theme)
        self.accent_color = pal["accent"]
        self.icon.accent_color = pal["accent"]
        self.name_label.text_color = pal["primary"]
        self.arrow.text_color = pal["accent"]
        self._redraw_frame()

    def _redraw_frame(self, *args):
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
        if theme_id == "light":
            panel_tex = self._panel_light_tex
        elif theme_id == "green":
            panel_tex = self._panel_green_tex
        else:
            panel_tex = self._panel_dark_tex

        cx, cy = self.center
        sc = float(self.card_scale)
        w = self.width * sc
        h = self.height * sc
        x = cx - w * 0.5
        y = cy - h * 0.5

        r, g, b, _ = self.accent_color
        pg = float(self.press_glow)
        meta = card_assets.TERM_CARD_META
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
        if trigger_callback and self.on_click_callback:
            Clock.schedule_once(
                lambda dt: self.on_click_callback(self.term_id, self.name),
                0.11,
            )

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