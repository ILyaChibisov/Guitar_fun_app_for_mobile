# screens/songs_screen.py
"""
Экран песен с оптимизированной раскладкой.
"""
import time
import unicodedata
from kivy.metrics import dp, sp
from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
from kivy.core.image import Image as CoreImage
from kivy.core.window import Window
from kivy.utils import platform
from kivy.uix.image import Image
from kivy.uix.widget import Widget
from io import BytesIO
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.animation import Animation

from kivymd.uix.label import MDLabel, MDIcon
from kivymd.uix.card import MDCard
from kivymd.uix.button import MDIconButton, MDRaisedButton
from kivymd.uix.boxlayout import MDBoxLayout

from config.logger_config import screen_logger
from config.layout_config import layout_config
from config.system_bars import get_navigation_bar_height
from screens.base_screen import BaseScreen
from api.client import api
from utils.notifications import notify
from state.previous_screen import previous_screen_state  # ✅ Прямой импорт
from state.artist_songs_state import artist_songs_state    # ✅ Прямой импорт
from state.songs_state import songs_state
from state.settings_state import settings_state as settings_manager
from utils.localization import get_text
from songs_alfa_utils.card_widget import (
    StudioSongsArtistCard as StaticArtistCard,
    StudioSongsSearchCard as StaticSearchSongCard,
    SongsStudioPaginationBar as PaginationBar,
    SongsStudioCounterBar as CounterBar,
)
from songs_alfa_utils.menu_widget import StudioSongsHeaderBlock
from screens.components.loading_spinner import LoadingSpinner

from utils.perf import perf, perf_registry
from kivy.logger import Logger

_perf_log = Logger.getChild('Songs:Perf')

logger = screen_logger('Songs')

try:
    from data import load_asset_as_bytes

    HAS_ASSETS = True
except ImportError:
    HAS_ASSETS = False


    def load_asset_as_bytes(name):
        return None


# ============================================================
# ЦВЕТА
# ============================================================

class SongsColors:
    @staticmethod
    def get_accent(theme_id):
        if theme_id == 'light':
            return [0.1, 0.55, 0.3, 1]
        elif theme_id == 'dark':
            return [1.0, 0.5, 0.0, 1]
        return [0.10, 0.42, 0.25, 1]

    @staticmethod
    def get_text_primary(theme_id):
        if theme_id == 'light':
            return [0.1, 0.1, 0.1, 1]
        return [1, 1, 1, 1]

    @staticmethod
    def get_text_secondary(theme_id):
        if theme_id == 'light':
            return [0.4, 0.4, 0.4, 1]
        return [1, 1, 1, 0.7]

    @staticmethod
    def get_card_bg(theme_id):
        if theme_id == 'light':
            return [1, 1, 1, 1]
        elif theme_id == 'dark':
            return [1, 1, 1, 0.1]
        return [0, 0, 0, 0.10]

    @staticmethod
    def get_card_line(theme_id):
        if theme_id == 'light':
            return [0.1, 0.55, 0.3, 0.5]
        elif theme_id == 'dark':
            return [1.0, 0.5, 0.0, 0.5]
        return [1, 1, 1, 0.25]

    @staticmethod
    def get_card_line_width(theme_id):
        return 2.0

    @staticmethod
    def get_hint_color(theme_id):
        if theme_id == 'light':
            return [0.1, 0.1, 0.1, 1]
        return [1, 1, 1, 1]

    @staticmethod
    def get_arrow_color(theme_id):
        if theme_id == 'light':
            return [0, 0, 0, 1]
        return [1, 1, 1, 1]


# ============ ГЛОБАЛЬНЫЕ ИКОНКИ ============
_shared_rus_flag_texture = None
_shared_eng_flag_texture = None
_shared_song_icon_texture = None
_shared_artist_icon_texture = None


def load_shared_icons_sync():
    global _shared_rus_flag_texture, _shared_eng_flag_texture
    global _shared_song_icon_texture, _shared_artist_icon_texture
    if _shared_rus_flag_texture is not None:
        return
    with perf('songs.load_shared_icons', log_every=False):
        if HAS_ASSETS:
            try:
                rus_data = load_asset_as_bytes('rus_png')
                if rus_data:
                    _shared_rus_flag_texture = CoreImage(BytesIO(rus_data), ext="png").texture
                eng_data = load_asset_as_bytes('eng_png')
                if eng_data:
                    _shared_eng_flag_texture = CoreImage(BytesIO(eng_data), ext="png").texture
                song_data = load_asset_as_bytes('song_png')
                if song_data:
                    _shared_song_icon_texture = CoreImage(BytesIO(song_data), ext="png").texture
                artist_data = load_asset_as_bytes('artist_png')
                if artist_data:
                    _shared_artist_icon_texture = CoreImage(BytesIO(artist_data), ext="png").texture
            except Exception as e:
                logger.error(f"Ошибка загрузки иконок: {e}")


# ============ ПОИСКОВАЯ СТРОКА ============

class SearchBar(MDCard):
    def __init__(self, on_search=None, on_clear=None, **kwargs):
        super().__init__(**kwargs)
        self.on_search = on_search
        self.on_clear = on_clear
        self.current_query = ""
        self.orientation = 'horizontal'
        self.size_hint = (1, None)
        self.height = dp(48)
        self.radius = [dp(16)] * 4
        self.elevation = 0
        self.padding = [dp(12), dp(4), dp(6), dp(4)]
        self.spacing = dp(6)

        self.search_field = TextInput(
            multiline=False, size_hint_x=1, height=dp(40), font_size=sp(16),
            background_color=[1, 1, 1, 0], background_normal="", background_active="",
            padding=[0, dp(10), 0, dp(4)], on_text_validate=self._on_search_pressed
        )
        self.search_field.bind(text=self._on_text_change)
        self.search_field.bind(focus=self._on_focus)

        self.clear_wrapper = MDCard(
            size_hint=(None, None), size=(dp(30), dp(30)), radius=[dp(15)] * 4,
            md_bg_color=[0, 0, 0, 0], elevation=0, pos_hint={'center_y': 0.5},
            opacity=0, disabled=True,
        )
        self.clear_btn = MDIconButton(
            icon="close-circle-outline", size_hint=(1, 1), theme_icon_color="Custom",
            md_bg_color=[0, 0, 0, 0], on_release=self._on_clear_pressed, ripple_scale=0
        )
        self.clear_wrapper.add_widget(self.clear_btn)

        self.search_btn = MDRaisedButton(
            text="", size_hint=(None, None), size=(dp(64), dp(36)),
            text_color=[1, 1, 1, 1], font_size=sp(13), elevation=0,
            pos_hint={'center_y': 0.5},
        )
        try:
            self.search_btn._radius = dp(10)
            self.search_btn.ripple_scale = 0
            self.search_btn.elevation = 0
        except Exception:
            pass
        self.search_btn.bind(on_release=self._on_search_pressed)

        self.add_widget(self.search_field)
        self.add_widget(self.clear_wrapper)
        self.add_widget(self.search_btn)
        self.update_language()
        self.update_theme_colors()

    def update_language(self):
        self.search_field.hint_text = get_text('search')
        self.search_btn.text = get_text('find')

    def update_theme_colors(self):
        theme_id = settings_manager.theme
        accent = SongsColors.get_accent(theme_id)
        text_p = SongsColors.get_text_primary(theme_id)
        text_s = SongsColors.get_text_secondary(theme_id)
        line = SongsColors.get_card_line(theme_id)
        if theme_id == 'light':
            self.md_bg_color = [1, 1, 1, 1]
            self.line_color = line
            self.line_width = 4.0
            self.search_field.foreground_color = text_p
            self.search_field.hint_text_color = text_s
            self.search_field.cursor_color = accent
            self.clear_btn.icon_color = accent
            self.search_btn.md_bg_color = accent
            self.search_btn.text_color = [0, 0, 0, 1]
        elif theme_id == 'dark':
            self.md_bg_color = [0.15, 0.15, 0.15, 1]
            self.line_color = line
            self.line_width = 4.0
            self.search_field.foreground_color = text_p
            self.search_field.hint_text_color = text_s
            self.search_field.cursor_color = accent
            self.clear_btn.icon_color = accent
            self.search_btn.md_bg_color = accent
            self.search_btn.text_color = [1, 1, 1, 1]
        else:
            self.md_bg_color = [1, 1, 1, 1]
            self.line_color = line
            self.line_width = 4.0
            self.search_field.foreground_color = [0.1, 0.1, 0.1, 1]
            self.search_field.hint_text_color = [0.55, 0.55, 0.55, 1]
            self.search_field.cursor_color = [0.1, 0.1, 0.1, 1]
            self.clear_btn.icon_color = [0.4, 0.4, 0.4, 0.8]
            self.search_btn.md_bg_color = accent
            self.search_btn.text_color = [1, 1, 1, 1]

    def _on_text_change(self, instance, text):
        self.current_query = text
        if text.strip():
            self.clear_wrapper.opacity = 1
            self.clear_wrapper.disabled = False
        else:
            self.clear_wrapper.opacity = 0
            self.clear_wrapper.disabled = True

    def _on_search_pressed(self, *args):
        if self.on_search:
            text = self.search_field.text.strip()
            if text:
                self.on_search(text)

    def _on_clear_pressed(self, instance):
        if self.on_clear:
            self.on_clear()
        self.search_field.text = ""
        self.clear_wrapper.opacity = 0
        self.clear_wrapper.disabled = True
        self.current_query = ""

    def _on_focus(self, instance, value):
        self.line_width = 5.0 if value else 4.0

    def set_text(self, text):
        self.search_field.text = text or ""
        self._on_text_change(None, self.search_field.text)

    def clear(self):
        self.search_field.text = ""
        self.clear_wrapper.opacity = 0
        self.clear_wrapper.disabled = True
        self.current_query = ""


# ============ КОМПОНЕНТЫ АЛФАВИТА ============

class LetterButton(MDBoxLayout):
    def __init__(self, text, on_press=None, **kwargs):
        super().__init__(**kwargs)
        self.btn_text = text
        self.on_press_callback = on_press
        self.is_selected = False
        self.size_hint = (None, 1)
        self.width = dp(32)
        self.padding = [dp(2)] * 4
        self.md_bg_color = [0, 0, 0, 0]
        self.label = MDLabel(
            text=text, font_size=sp(15), halign="center", valign="middle",
            theme_text_color="Custom", text_color=[1, 1, 1, 0.7], bold=True,
            size_hint=(1, 1)
        )
        self.add_widget(self.label)
        self.bind(on_touch_down=self._on_touch_down)
        self._update_style()

    def _on_touch_down(self, instance, touch):
        if self.collide_point(*touch.pos):
            if self.on_press_callback:
                self.on_press_callback(self.btn_text)
            return True
        return False

    def set_selected(self, selected):
        if self.is_selected == selected:
            return
        self.is_selected = selected
        self._update_style()

    def _update_style(self):
        theme_id = settings_manager.theme
        if self.is_selected:
            self.md_bg_color = SongsColors.get_accent(theme_id)
            self.label.text_color = [1, 1, 1, 1]
            self.radius = [dp(8)]
        else:
            self.md_bg_color = [0, 0, 0, 0]
            self.label.text_color = SongsColors.get_text_secondary(theme_id)
            self.radius = [0]


class FlagLabel(MDBoxLayout):
    def __init__(self, flag_type='ru', **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (None, 1)
        self.width = dp(38)
        self.padding = [dp(2)] * 4
        self.md_bg_color = [0, 0, 0, 0]
        texture = (_shared_rus_flag_texture if flag_type == 'ru'
                   else _shared_eng_flag_texture if flag_type == 'en' else None)
        container = AnchorLayout(anchor_x='center', anchor_y='center', size_hint=(1, 1))
        if texture:
            container.add_widget(Image(
                texture=texture, size_hint=(None, None),
                size=(dp(22), dp(22)), allow_stretch=True, keep_ratio=True
            ))
        else:
            container.add_widget(MDLabel(
                text="RU" if flag_type == 'ru' else "EN",
                font_size=sp(10), halign="center", valign="middle",
                theme_text_color="Custom", text_color=[1, 1, 1, 0.6], bold=True
            ))
        self.add_widget(container)


class AlphabetMenu(MDBoxLayout):
    RU_LETTERS = ['А', 'Б', 'В', 'Г', 'Д', 'Е', 'Ё', 'Ж', 'З', 'И',
                  'Й', 'К', 'Л', 'М', 'Н', 'О', 'П', 'Р', 'С', 'Т',
                  'У', 'Ф', 'Х', 'Ц', 'Ч', 'Ш', 'Щ', 'Ъ', 'Ы', 'Ь',
                  'Э', 'Ю', 'Я']
    EN_LETTERS = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J',
                  'K', 'L', 'M', 'N', 'O', 'P', 'Q', 'R', 'S', 'T',
                  'U', 'V', 'W', 'X', 'Y', 'Z']
    DIGITS_LETTERS = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', '#']

    def __init__(self, on_letter_press=None, current_language='ru', **kwargs):
        super().__init__(**kwargs)
        self.on_letter_press = on_letter_press
        self.current_language = current_language
        self.current_selection = None
        self.orientation = 'horizontal'
        self.size_hint = (1, 1)
        self.spacing = dp(2)
        self.padding = [dp(4)] * 4
        self.md_bg_color = [0, 0, 0, 0]

        self._built_language = None

        self.left_arrow = MDIconButton(
            icon="chevron-left", size_hint=(None, 1), width=dp(32),
            theme_icon_color="Custom", md_bg_color=[0, 0, 0, 0],
            on_release=lambda x: self.scroll(-1), ripple_scale=0, ripple_alpha=0
        )
        self.right_arrow = MDIconButton(
            icon="chevron-right", size_hint=(None, 1), width=dp(32),
            theme_icon_color="Custom", md_bg_color=[0, 0, 0, 0],
            on_release=lambda x: self.scroll(1), ripple_scale=0, ripple_alpha=0
        )
        self.add_widget(self.left_arrow)

        self.scroll_view = ScrollView(
            size_hint=(1, 1), do_scroll_x=True, do_scroll_y=False,
            bar_width=0, bar_color=[0, 0, 0, 0],
            bar_inactive_color=[0, 0, 0, 0], bar_margin=0
        )
        self.container = MDBoxLayout(
            orientation='horizontal', size_hint_x=None,
            spacing=dp(2), padding=[dp(4)] * 4
        )
        self.container.bind(minimum_width=self.container.setter('width'))
        self.scroll_view.add_widget(self.container)
        self.add_widget(self.scroll_view)
        self.add_widget(self.right_arrow)

        self.buttons = []
        self._flag_widgets = []
        self._populate_items()
        self.update_theme_colors()

    def _populate_items(self, force=False):
        if (not force
                and self._built_language == self.current_language
                and self.buttons):
            return

        with perf('songs.alphabet.populate_items', log_every=False):
            self.container.clear_widgets()
            self.buttons = []
            self._flag_widgets = []
            user_lang = settings_manager.language
            if user_lang == 'ru':
                groups = [('ru', self.RU_LETTERS, True),
                          ('symbols', self.DIGITS_LETTERS, False),
                          ('en', self.EN_LETTERS, True)]
            else:
                groups = [('en', self.EN_LETTERS, True),
                          ('symbols', self.DIGITS_LETTERS, False)]
            total_width = dp(8)
            for group_type, letters, show_flag in groups:
                if show_flag:
                    flag = FlagLabel(flag_type=group_type)
                    self.container.add_widget(flag)
                    self._flag_widgets.append(flag)
                    total_width += flag.width + dp(2)
                for letter in letters:
                    btn = LetterButton(text=letter, on_press=self._on_letter_press)
                    if letter == self.current_selection:
                        btn.set_selected(True)
                    self.buttons.append(btn)
                    self.container.add_widget(btn)
                    total_width += btn.width + dp(2)
            self.container.width = total_width + dp(8)
            self._built_language = self.current_language

    def scroll(self, direction):
        new_scroll = max(0, min(1, self.scroll_view.scroll_x + direction * 0.2))
        Animation(scroll_x=new_scroll, duration=0.2, t='out_quad').start(self.scroll_view)

    def _on_letter_press(self, letter):
        self.current_selection = letter
        for btn in self.buttons:
            btn.set_selected(btn.btn_text == letter)
        if self.on_letter_press:
            self.on_letter_press(letter)

    def set_language(self, language):
        if self.current_language == language and self._built_language == language:
            return
        self.current_language = language
        self.current_selection = None
        self._populate_items(force=True)

    def set_current(self, letter):
        self.current_selection = letter
        for btn in self.buttons:
            btn.set_selected(btn.btn_text == letter)

    def update_theme_colors(self):
        arrow_color = SongsColors.get_arrow_color(settings_manager.theme)
        self.left_arrow.icon_color = arrow_color
        self.right_arrow.icon_color = arrow_color
        for btn in self.buttons:
            btn._update_style()


class SongsMenu(MDBoxLayout):
    def __init__(self, on_language_toggle=None, on_letter_press=None,
                 current_language='ru', **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'horizontal'
        self.size_hint = (1, None)
        self.height = dp(40)
        self.md_bg_color = [0, 0, 0, 0]
        self.alphabet_menu = AlphabetMenu(
            on_letter_press=on_letter_press,
            current_language=current_language
        )
        self.add_widget(self.alphabet_menu)

    def update_theme_colors(self):
        if self.alphabet_menu:
            self.alphabet_menu.update_theme_colors()

    def set_language(self, language):
        self.alphabet_menu.set_language(language)

    def set_current_letter(self, letter):
        self.alphabet_menu.set_current(letter)


# ============ LONG PRESS MIXIN ============

class LongPressCardMixin:
    TAP_THRESHOLD = dp(15)
    LONG_PRESS_TIME = 0.5
    LONG_PRESS_MOVE_TOLERANCE = dp(10)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._touch_down_pos = None
        self._long_press_event = None
        self._long_press_triggered = False

    def on_touch_down(self, touch):
        if getattr(self, 'disabled', False) or self.opacity < 0.1:
            return False
        if not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)
        self._touch_down_pos = touch.pos
        self._long_press_triggered = False
        self._long_press_event = Clock.schedule_once(
            self._trigger_long_press, self.LONG_PRESS_TIME
        )
        touch.grab(self)
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self:
            return False
        if getattr(self, 'disabled', False) or self.opacity < 0.1:
            return False
        if self._touch_down_pos is None:
            return False
        dx = touch.x - self._touch_down_pos[0]
        dy = touch.y - self._touch_down_pos[1]
        if (abs(dx) > self.LONG_PRESS_MOVE_TOLERANCE
                or abs(dy) > self.LONG_PRESS_MOVE_TOLERANCE):
            self._cancel_long_press()
            touch.ungrab(self)
            return False
        return False

    def on_touch_up(self, touch):
        if touch.grab_current is not self:
            return False
        touch.ungrab(self)
        if getattr(self, 'disabled', False) or self.opacity < 0.1:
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
            return True
        if abs(dx) < self.TAP_THRESHOLD and abs(dy) < self.TAP_THRESHOLD:
            self._handle_normal_click()
        return True

    def _trigger_long_press(self, dt):
        self._long_press_event = None
        if self._touch_down_pos is None:
            return
        self._long_press_triggered = True
        self._handle_long_press()

    def _cancel_long_press(self):
        if self._long_press_event:
            self._long_press_event.cancel()
            self._long_press_event = None

    def _flash_feedback(self):
        if not hasattr(self, 'md_bg_color'):
            return
        accent = SongsColors.get_accent(settings_manager.theme)
        bright = [min(1.0, c * 1.4 + 0.15) for c in accent[:3]] + [0.7]
        original = list(self.md_bg_color)

        anim = (
                Animation(md_bg_color=bright, duration=0.1, t='out_quad') +
                Animation(md_bg_color=original, duration=0.3, t='in_quad')
        )
        anim.start(self)

    def _handle_normal_click(self):
        pass

    def _handle_long_press(self):
        pass


# ============ ОБЁРТКА СО СВАЙПОМ ============

class SwipeableCardsWrapper(FloatLayout):
    SWIPE_THRESHOLD = dp(40)
    SWIPE_TIME_LIMIT = 0.5

    def __init__(self, on_swipe_up=None, on_swipe_down=None, **kwargs):
        super().__init__(**kwargs)
        self.on_swipe_up = on_swipe_up
        self.on_swipe_down = on_swipe_down
        self._touch_start = None
        self._touch_start_time = None
        self._swipe_handled = False

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)

        self._touch_start = touch.pos
        self._touch_start_time = time.perf_counter()
        self._swipe_handled = False
        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        if self._touch_start is not None and not self._swipe_handled:
            dx = touch.x - self._touch_start[0]
            dy = touch.y - self._touch_start[1]
            if abs(dy) > self.SWIPE_THRESHOLD and abs(dy) > abs(dx) * 1.2:
                self._swipe_handled = True
                if dy > 0:
                    if self.on_swipe_down:
                        self.on_swipe_down()
                else:
                    if self.on_swipe_up:
                        self.on_swipe_up()
                self._touch_start = None
                return True
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        if self._touch_start is None:
            return super().on_touch_up(touch)
        self._touch_start = None
        self._swipe_handled = False
        return super().on_touch_up(touch)


# ============ КОНТЕЙНЕР КАРТОЧЕК ============

class PageCardsContainer(MDBoxLayout):
    CARD_TYPE_ARTISTS = 'artists'
    CARD_TYPE_SONGS = 'songs'

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.spacing = dp(6)
        self.md_bg_color = [0, 0, 0, 0]
        self.cards = []
        self.padding = [0, 0, 0, 0]
        self._current_type = None
        self._card_pool = []
        self._pool_class = None
        self.size_hint = (None, None)
        self.height = 0
        self.width = 0
        self.max_cards = 8

    def _ensure_pool(self, count, card_class, on_click):
        if self._pool_class is not card_class:
            for old_card in list(self._card_pool):
                if old_card.parent:
                    old_card.parent.remove_widget(old_card)
            self.clear_widgets()
            self._card_pool = []
            self._pool_class = card_class

        while len(self._card_pool) < count:
            card = card_class(on_click=on_click)
            self.add_widget(card)
            self._card_pool.append(card)

    def _apply_pool(self, items, card_class, on_click, update_fn):
        self._ensure_pool(self.max_cards, card_class, on_click)

        for i, card in enumerate(self._card_pool):
            if i < len(items) and i < self.max_cards:
                update_fn(card, items[i], on_click)
                card.height = card_class.CARD_HEIGHT
                card.opacity = 1
                card.disabled = False
                card.update_theme_colors()
            else:
                card.height = 0
                card.opacity = 0
                card.disabled = True

        visible_count = min(len(items), self.max_cards)
        self.cards = self._card_pool[:visible_count]

        self.height = (
                visible_count * card_class.CARD_HEIGHT
                + max(0, visible_count - 1) * self.spacing
        ) if visible_count > 0 else 0

        if self.parent and hasattr(self.parent, '_update_cards_layout'):
            Clock.schedule_once(
                lambda dt: self.parent._update_cards_layout(visible_count), 0
            )

    def set_artists(self, artists, on_click):
        with perf('songs.cards.set_artists', log_every=False):
            self._current_type = self.CARD_TYPE_ARTISTS

            def _update(card, data, cb):
                card.update_data(
                    artist_name=data.get('artist', ''),
                    songs_count=data.get('songs_count', 0),
                    on_click=cb,
                )

            self._apply_pool(artists, StaticArtistCard, on_click, _update)

    def set_songs(self, songs, on_click):
        with perf('songs.cards.set_songs', log_every=False):
            self._current_type = self.CARD_TYPE_SONGS

            def _update(card, data, cb):
                card.update_data(
                    artist=data.get('artist', ''),
                    title=data.get('title', ''),
                    song_id=data.get('song_id', 0),
                    on_click=cb,
                    tabs_count=data.get('tabs_count', 1),
                )

            self._apply_pool(songs, StaticSearchSongCard, on_click, _update)

    def clear(self):
        for card in self._card_pool:
            card.opacity = 0
            card.disabled = True
        self.cards = []
        card_h = self._pool_class.CARD_HEIGHT if self._pool_class else StaticArtistCard.CARD_HEIGHT
        self.height = (
                self.max_cards * card_h
                + (self.max_cards - 1) * self.spacing
        ) if self.max_cards > 0 else 0
        if self.parent and hasattr(self.parent, '_update_cards_layout'):
            Clock.schedule_once(
                lambda dt: self.parent._update_cards_layout(0), 0
            )

    def update_theme_colors(self):
        for c in self._card_pool:
            c.update_theme_colors()


# ============ ОСНОВНОЙ ЭКРАН ============

class SongsScreen(BaseScreen):
    MIN_PAGE_SIZE = 3
    MAX_PAGE_SIZE = 12
    PAGINATION_HEIGHT = dp(40) + dp(2)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = 'songs'
        self.current_letter = None
        self.current_artist = None
        self.is_search_mode = False
        self.search_results = []
        self.current_language = 'ru'

        self._all_artists = []
        self._page = 0
        self._page_size = 6
        self._page_size_locked = False
        self._last_window_size = None
        self._batch_size = 200
        self._total_artists = 0
        self._artists_cache = {}
        self._batch_loading = False
        self._pending_page = None

        self._all_search_results = []
        self._search_cache = {'items': {}, 'total': 0, 'batches': set(), 'failed': False}
        self._search_total = 0
        self._search_batch_size = 200
        self._search_batch_loading = False
        self._pending_search_page = None
        self._search_query = ""
        self._search_page = 0
        self._search_token = ""
        self._search_in_progress = False
        self._search_request_id = 0

        self._load_token = 0
        self._last_display_key = None
        self._last_search_display_key = None

        self.search_bar = None
        self._result_label = None
        self.songs_menu = None
        self.header_block = None
        self._hint_timer = None
        self.cards_container = None
        self._cards_wrapper = None
        self._cards_top_offset = dp(6)
        self._cards_left_pad = dp(0)
        self._cards_right_pad = dp(0)
        self._pagination_bar = None
        self._search_pagination_bar = None
        self._pagination_container = None
        self._search_pagination_container = None
        self._pagination_anchor = None
        self._search_pagination_anchor = None
        self._loading_spinner = None
        self._loading_spinner_widget = None
        self._spinner_pending = False
        self._counter_anchor = None
        self.counter_bar = None

        with perf('songs.init.load_shared_icons', log_every=False):
            load_shared_icons_sync()
        with perf('songs.init.init_ui', log_every=False):
            self.init_ui()
        with perf('songs.init.load_background', log_every=False):
            self.load_background()
        logger.info('Экран песен создан')

    def load_background(self):
        with self.canvas.before:
            self.bg_color_inst = Color(0, 0, 0, 0)
            self.bg_rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_rect, size=self._update_rect)
        self.texture = None
        try:
            if HAS_ASSETS:
                bg_data = load_asset_as_bytes("background_jpg")
                if bg_data:
                    self.texture = CoreImage(BytesIO(bg_data), ext="jpg").texture
        except Exception as e:
            logger.error(f'Ошибка загрузки фона: {e}')
        self.update_screen_background()

    def _update_rect(self, *args):
        if hasattr(self, 'bg_rect') and self.bg_rect:
            self.bg_rect.pos = self.pos
            self.bg_rect.size = self.size

    def update_screen_background(self):
        if not hasattr(self, 'bg_color_inst'):
            return
        theme_id = settings_manager.theme
        if theme_id == 'green':
            if self.texture:
                self.bg_rect.texture = self.texture
                self.bg_color_inst.rgba = (1, 1, 1, 1)
            else:
                self.bg_rect.texture = None
                self.bg_color_inst.rgba = (0.1, 0.3, 0.2, 1)
        elif theme_id == 'dark':
            self.bg_rect.texture = None
            self.bg_color_inst.rgba = (0.07, 0.07, 0.07, 1)
        elif theme_id == 'light':
            self.bg_rect.texture = None
            self.bg_color_inst.rgba = (0.969, 0.976, 0.969, 1)

    def update_theme_colors(self):
        with perf('songs.update_theme_colors', log_every=False):
            self.update_screen_background()
            if getattr(self, 'header_block', None):
                self.header_block.update_theme_colors()
            if self._pagination_bar:
                self._pagination_bar.update_theme_colors()
            if self._search_pagination_bar:
                self._search_pagination_bar.update_theme_colors()
            if getattr(self, 'counter_bar', None):
                self.counter_bar.update_theme_colors()
            if self.cards_container:
                self.cards_container.update_theme_colors()

    def update_language(self):
        with perf('songs.update_language', log_every=False):
            if self.search_bar:
                self.search_bar.update_language()
            if self.songs_menu:
                self.songs_menu.set_language(settings_manager.language)
            if getattr(self, 'counter_bar', None) and self.counter_bar.opacity > 0:
                if self.is_search_mode:
                    self._update_search_result_label()
                elif self.current_letter and self._all_artists:
                    self._update_result_label_for_artists()

    def init_ui(self):
        with perf('songs.init_ui.build', log_every=False):
            main_layout = MDBoxLayout(orientation='vertical', spacing=0, size_hint=(1, 1))

            top_padding = layout_config.get_top_padding()
            main_layout.add_widget(Widget(size_hint_y=None, height=top_padding))

            pad_val = layout_config.get_content_padding()
            padding = [pad_val, 0, pad_val, 0] if isinstance(pad_val, (int, float)) else list(pad_val)

            # === ОБЪЕДИНЁННЫЙ СТУДИЙНЫЙ БЛОК: АЛФАВИТ + ПОИСК ===
            header_container = MDBoxLayout(
                orientation='vertical', size_hint=(1, None), height=dp(114),
                padding=[padding[0], dp(8), padding[2], dp(2)],
            )

            self.header_block = StudioSongsHeaderBlock(
                on_letter_press=self.on_letter_press,
                on_search=self.do_search,
                on_clear=self.clear_search,
                current_language=self.current_language,
                rus_tex=_shared_rus_flag_texture,
                eng_tex=_shared_eng_flag_texture,
            )
            self.songs_menu = self.header_block
            self.search_bar = self.header_block
            header_container.add_widget(self.header_block)
            main_layout.add_widget(header_container)

            # === ВЕРХНЯЯ LED-ПЛАШКА СЧЁТЧИКА "X | Y" ===
            self._counter_anchor = FloatLayout(
                size_hint=(1, None),
                height=dp(32),
            )
            self.counter_bar = CounterBar(opacity=0)
            self.counter_bar.pos_hint = {'center_x': 0.5, 'center_y': 0.5}
            self._counter_anchor.add_widget(self.counter_bar)
            self._counter_anchor.bind(
                pos=lambda *a: self.counter_bar._redraw(),
                size=lambda *a: self.counter_bar._redraw(),
            )
            main_layout.add_widget(self._counter_anchor)

            # === КАРТОЧКИ ===
            self._cards_wrapper = SwipeableCardsWrapper(
                on_swipe_up=self._on_swipe_up,
                on_swipe_down=self._on_swipe_down,
                size_hint=(1, 1),
            )
            self._cards_wrapper.clip = True

            self._cards_top_offset = dp(6)
            self._cards_left_pad = padding[0]
            self._cards_right_pad = padding[2]

            self.cards_container = PageCardsContainer()
            self.cards_container.max_cards = self._page_size
            self._cards_wrapper.add_widget(self.cards_container)

            self._cards_wrapper.bind(
                size=lambda *a: self._update_cards_layout(len(self.cards_container.cards)),
                pos=lambda *a: self._update_cards_layout(len(self.cards_container.cards)),
            )

            main_layout.add_widget(self._cards_wrapper)

            # === ПАГИНАЦИЯ АРТИСТОВ ===
            self._pagination_container = MDBoxLayout(
                orientation='vertical',
                size_hint=(1, None),
                height=0,
                md_bg_color=[0, 0, 0, 0],
                padding=[padding[0], dp(0), padding[2], dp(0)],
            )
            self._pagination_container.clip = True

            self._pagination_anchor = FloatLayout(size_hint=(1, 1))

            self._pagination_bar = PaginationBar(
                on_page_select=self._on_page_selected_from_bar,
            )
            self._pagination_bar.pos_hint = {'center_x': 0.5, 'center_y': 0.5}
            self._pagination_anchor.add_widget(self._pagination_bar)
            self._pagination_container.add_widget(self._pagination_anchor)
            main_layout.add_widget(self._pagination_container)

            # === ПАГИНАЦИЯ ПОИСКА ===
            self._search_pagination_container = MDBoxLayout(
                orientation='vertical',
                size_hint=(1, None),
                height=0,
                md_bg_color=[0, 0, 0, 0],
                padding=[padding[0], dp(0), padding[2], dp(0)],
            )
            self._search_pagination_container.clip = True

            self._search_pagination_anchor = FloatLayout(size_hint=(1, 1))

            self._search_pagination_bar = PaginationBar(
                on_page_select=self._on_search_page_selected,
            )
            self._search_pagination_bar.pos_hint = {'center_x': 0.5, 'center_y': 0.5}
            self._search_pagination_anchor.add_widget(self._search_pagination_bar)
            self._search_pagination_container.add_widget(self._search_pagination_anchor)
            main_layout.add_widget(self._search_pagination_container)

            bottom_padding = layout_config.get_bottom_nav_total_height() + dp(10)
            main_layout.add_widget(Widget(size_hint_y=None, height=bottom_padding))

            self.clear_widgets()
            self.add_widget(main_layout)
            self.update_theme_colors()

            Clock.schedule_once(lambda dt: self._update_cards_layout(0), 0)
            Clock.schedule_once(lambda dt: self._update_cards_layout(0), 0.15)
            Clock.schedule_once(lambda dt: self._recalc_page_size(force=True), 0.3)

    def _current_card_height(self):
        return (
            StaticSearchSongCard.CARD_HEIGHT
            if self.is_search_mode
            else StaticArtistCard.CARD_HEIGHT
        )

    def _update_cards_layout(self, count):
        if not getattr(self, 'cards_container', None) or not getattr(self, '_cards_wrapper', None):
            return
        if self._cards_wrapper.height <= 1:
            return

        h_card = self._current_card_height()
        spacing = dp(5)
        avail_h = self._cards_wrapper.height - self._cards_top_offset * 2
        max_fit = max(1, int((avail_h + spacing) / (h_card + spacing)))
        effective_max = min(self._page_size, max_fit)

        self.cards_container.max_cards = effective_max
        self.cards_container.x = self._cards_wrapper.x + self._cards_left_pad
        self.cards_container.width = max(
            dp(50),
            self._cards_wrapper.width - self._cards_left_pad - self._cards_right_pad
        )

        visible_count = 0
        for idx, card in enumerate(self.cards_container._card_pool):
            if idx < effective_max and card.opacity > 0.5:
                card.height = h_card
                visible_count += 1
            else:
                card.height = 0
                card.opacity = 0
                card.disabled = True

        self.cards_container.spacing = spacing
        self.cards_container.height = (
                visible_count * h_card + max(0, visible_count - 1) * spacing
        ) if visible_count > 0 else 0

        # Вычисляем точную позицию top для полной страницы из effective_max карточек
        full_h = effective_max * h_card + max(0, effective_max - 1) * spacing
        max_top = self._cards_wrapper.top - self._cards_top_offset
        full_center_top = self._cards_wrapper.center_y + full_h * 0.5
        full_top = min(max_top, full_center_top)

        # Компенсируем spacing скрытых карточек (height=0) в MDBoxLayout пула
        hidden_slots = max(0, len(self.cards_container._card_pool) - visible_count)
        self.cards_container.top = full_top - hidden_slots * spacing

        self.cards_container.do_layout()

    def _toggle_language(self):
        pass

    # ---------- СВАЙП ----------

    def _on_swipe_up(self):
        if self.is_search_mode:
            if self._search_total <= 0:
                return
            total_pages = (self._search_total + self._page_size - 1) // self._page_size
            if self._search_page < total_pages - 1:
                self._show_search_page(self._search_page + 1)
        else:
            if self._total_artists <= 0:
                return
            max_page = (self._total_artists - 1) // self._page_size
            if self._page < max_page:
                self._load_page(self._page + 1)

    def _on_swipe_down(self):
        if self.is_search_mode:
            if self._search_total <= 0:
                return
            if self._search_page > 0:
                self._show_search_page(self._search_page - 1)
        else:
            if self._total_artists <= 0:
                return
            if self._page > 0:
                self._load_page(self._page - 1)

    # ---------- РАЗМЕР СТРАНИЦЫ ----------

    def _calc_page_size(self):
        bottom_pad = layout_config.get_bottom_nav_total_height() + dp(10)
        min_edge_gap = self._cards_top_offset
        fixed_h = (
                layout_config.get_top_padding()
                + dp(114)
                + dp(32)
                + min_edge_gap * 2
                + self.PAGINATION_HEIGHT
                + bottom_pad
        )
        available_h = Window.height - fixed_h
        if available_h <= 0:
            return self.MIN_PAGE_SIZE

        spacing = dp(5)
        card_step = self._current_card_height() + spacing
        n = int((available_h + spacing) / card_step)
        return max(self.MIN_PAGE_SIZE, min(self.MAX_PAGE_SIZE, n))

    def _recalc_page_size(self, force=False):
        with perf('songs._recalc_page_size', log_every=False):
            if self._page_size_locked and not force:
                return
            new_size = self._calc_page_size()
            if new_size == self._page_size:
                if not self._page_size_locked:
                    self._page_size_locked = True
                    logger.info(f"📐 PAGE_SIZE зафиксирован: {new_size}")
                return
            self._page_size = new_size
            self._page_size_locked = True
            logger.info(f"📐 PAGE_SIZE определён: {new_size}")
            if self.current_letter:
                self._ensure_valid_page()
                self._display_current_page()

    def on_size(self, *args):
        current_size = (Window.width, Window.height)
        if self._last_window_size is not None:
            old_w, old_h = self._last_window_size
            if (abs(old_w - current_size[0]) < dp(50)
                    and abs(old_h - current_size[1]) < dp(50)):
                return
        self._last_window_size = current_size

        if self._page_size_locked:
            Clock.schedule_once(lambda dt: self._recalc_on_rotation(), 0.3)

    def _recalc_on_rotation(self):
        new_size = self._calc_page_size()
        if new_size != self._page_size:
            self._page_size = new_size
            logger.info(f"📐 PAGE_SIZE пересчитан (real resize): {new_size}")
            if self.current_letter:
                self._ensure_valid_page()
                self._display_current_page()

    def _ensure_valid_page(self):
        if self._total_artists <= 0:
            self._page = 0
            return
        max_page = (self._total_artists - 1) // self._page_size
        if self._page > max_page:
            self._page = max_page

    # ---------- ЗАГРУЗЧИК С ОТЛОЖЕННЫМ ПОКАЗОМ ----------

    def _show_loading_spinner(self):
        if self._loading_spinner or self._spinner_pending:
            return
        self._spinner_pending = True

        def _actually_show(dt):
            if not self._spinner_pending:
                return
            self._spinner_pending = False
            if self._loading_spinner:
                return
            overlay = FloatLayout(size_hint=(1, 1))
            spinner = LoadingSpinner(text=get_text('loading', 'Загрузка'))
            spinner.pos_hint = {'center_x': 0.5, 'center_y': 0.5}
            overlay_color = spinner.get_overlay_color()
            with overlay.canvas.before:
                Color(*overlay_color)
                rect = Rectangle(pos=overlay.pos, size=overlay.size)
            overlay.bind(
                pos=lambda inst, val: setattr(rect, 'pos', val),
                size=lambda inst, val: setattr(rect, 'size', val),
            )
            overlay.add_widget(spinner)
            spinner.start_animation()
            self._loading_spinner = overlay
            self._loading_spinner_widget = spinner
            self.add_widget(overlay)

        Clock.schedule_once(_actually_show, 0.25)

    def _hide_loading_spinner(self):
        if self._spinner_pending:
            self._spinner_pending = False
        if not self._loading_spinner:
            return
        if self._loading_spinner_widget:
            self._loading_spinner_widget.stop_animation()
            self._loading_spinner_widget = None
        if self._loading_spinner.parent:
            self._loading_spinner.parent.remove_widget(self._loading_spinner)
        self._loading_spinner = None

    # ---------- ПОИСК БАТЧАМИ ПО 200 ----------

    def _get_missing_search_batch_offset(self, page_idx):
        start = page_idx * self._page_size
        total = self._search_cache.get('total', 0)
        end = min(start + self._page_size, total) if total else start + self._page_size
        for idx in range(start, end):
            if idx not in self._search_cache['items']:
                b_off = (idx // self._search_batch_size) * self._search_batch_size
                if b_off not in self._search_cache['batches']:
                    return b_off
        return None

    def _build_search_page_slice(self, page_idx):
        start = page_idx * self._page_size
        end = start + self._page_size
        if self._search_total:
            end = min(end, self._search_total)
        return [
            self._search_cache['items'][i]
            for i in range(start, end)
            if i in self._search_cache['items']
        ]

    def _prefetch_next_search_batch(self, page_idx):
        if self._search_batch_loading or self._search_total <= 0 or not self._search_query:
            return
        lookahead_idx = min(self._search_total - 1, (page_idx + 2) * self._page_size)
        next_batch = (lookahead_idx // self._search_batch_size) * self._search_batch_size
        if next_batch < self._search_total and next_batch not in self._search_cache['batches']:
            self._load_search_batch(
                query=self._search_query,
                batch_offset=next_batch,
                target_page=page_idx,
                req_id=self._search_request_id,
                silent=True,
            )

    def _show_search_page(self, page_idx):
        with perf('songs._show_search_page', log_every=False):
            if not self._search_query:
                self._hide_search_pagination()
                return

            self._search_page = page_idx
            missing_offset = self._get_missing_search_batch_offset(page_idx)
            if missing_offset is not None:
                if self._search_batch_loading:
                    self._pending_search_page = page_idx
                    return
                self._load_search_batch(
                    query=self._search_query,
                    batch_offset=missing_offset,
                    target_page=page_idx,
                    req_id=self._search_request_id,
                    silent=False,
                )
                return

            page_slice = self._build_search_page_slice(page_idx)
            self._all_search_results = page_slice

            if not page_slice and self._search_total == 0:
                self._hide_search_pagination()
                return

            self._search_pagination_container.height = self.PAGINATION_HEIGHT
            self._search_pagination_container.opacity = 1
            self._search_pagination_container.disabled = False
            self._search_pagination_bar.set_total(
                max(self._search_total, 1), self._page_size, self._search_page,
                on_click=self._on_search_page_selected
            )

            first_song = page_slice[0]['song_id'] if page_slice else 0
            display_key = (
                self._search_query,
                self._search_page,
                len(page_slice),
                first_song,
                self._page_size,
            )
            if self._last_search_display_key != display_key:
                self.cards_container.set_songs(page_slice, self.on_song_selected)
                self._last_search_display_key = display_key

            self._update_search_result_label()
            songs_state.save_search({
                'query': self._search_query,
                'search_page': self._search_page,
            })

            self._prefetch_next_search_batch(page_idx)

            Clock.schedule_once(
                lambda dt: self._update_cards_layout(len(page_slice)), 0
            )
            Clock.schedule_once(
                lambda dt: self._update_cards_layout(len(page_slice)), 0.15
            )

    def _update_search_result_label(self):
        if not getattr(self, 'counter_bar', None):
            return
        if self._search_total <= 0:
            self._hide_result_label()
            return
        end = min((self._search_page + 1) * self._page_size, self._search_total)
        self.counter_bar.set_counts(end, self._search_total)
        self.counter_bar.opacity = 1
        if getattr(self, '_counter_anchor', None):
            self._counter_anchor.do_layout()
        self.counter_bar._redraw()

    def _hide_search_pagination(self):
        if not self._search_pagination_container:
            return
        self._search_pagination_container.height = 0
        self._search_pagination_container.opacity = 0
        self._search_pagination_container.disabled = True

    def _on_search_page_selected(self, page_index):
        if page_index == self._search_page:
            return
        with perf('songs.action.search_page_switch.total'):
            self._show_search_page(page_index)

    # ---------- ПАГИНАЦИЯ АРТИСТОВ ----------

    def _hide_pagination(self):
        if not self._pagination_container:
            return
        self._pagination_container.height = 0
        self._pagination_container.opacity = 0
        self._pagination_container.disabled = True

    def _show_pagination_bar(self):
        with perf('songs._show_pagination_bar', log_every=False):
            if not self._pagination_bar:
                return
            self._pagination_container.height = self.PAGINATION_HEIGHT
            self._pagination_container.opacity = 1
            self._pagination_container.disabled = False
            self._pagination_bar.set_total(
                max(self._total_artists, 1), self._page_size, self._page
            )

    def _on_page_selected_from_bar(self, page_index):
        if page_index == self._page:
            return
        with perf('songs.action.page_switch.total'):
            self._load_page(page_index)

    # ---------- КЭШ И ЗАГРУЗКА АРТИСТОВ ----------

    def _get_missing_batch_offset(self, cache, page):
        """Возвращает offset первого недостающего батча для страницы (включая стык двух батчей)."""
        start = page * self._page_size
        total = cache.get('total', 0)
        end = min(start + self._page_size, total) if total else start + self._page_size
        for idx in range(start, end):
            if idx not in cache['items']:
                b_off = (idx // self._batch_size) * self._batch_size
                if b_off not in cache['batches']:
                    return b_off
        return None

    def _is_page_cached(self, cache, page):
        with perf('songs._is_page_cached', log_every=False):
            return self._get_missing_batch_offset(cache, page) is None

    def _build_page_slice(self, cache, page):
        with perf('songs._build_page_slice', log_every=False):
            start = page * self._page_size
            end = start + self._page_size
            total = cache['total']
            if total:
                end = min(end, total)
            return [cache['items'][i] for i in range(start, end) if i in cache['items']]

    def _prefetch_adjacent_batches(self, letter, page):
        """Фоново подгружает следующий/предыдущий батч при приближении к границе 200 элементов."""
        cache = self._artists_cache.get(letter)
        if not cache or cache.get('failed') or self._batch_loading:
            return
        total = cache.get('total', 0)
        if total <= 0:
            return

        # Если до конца текущего загруженного батча осталось <= 2 страниц — грузим следующий батч заранее
        lookahead_idx = min(total - 1, (page + 2) * self._page_size)
        next_batch = (lookahead_idx // self._batch_size) * self._batch_size
        if next_batch < total and next_batch not in cache['batches']:
            self._load_batch(letter=letter, batch_offset=next_batch, target_page=page, silent=True)

    def _load_page(self, page):
        with perf('songs._load_page', log_every=False):
            if not self.current_letter:
                return
            cache = self._artists_cache.get(self.current_letter)
            if cache is None:
                return
            if cache.get('failed'):
                self._load_batch(letter=self.current_letter, batch_offset=0, target_page=page)
                return
            self._total_artists = cache['total']
            self._page = page

            missing_offset = self._get_missing_batch_offset(cache, page)
            if missing_offset is None:
                self._all_artists = self._build_page_slice(cache, page)
                self._display_current_page()
                self._prefetch_adjacent_batches(self.current_letter, page)
                return

            if self._batch_loading:
                self._pending_page = page
                return
            self._load_batch(letter=self.current_letter, batch_offset=missing_offset, target_page=page)

    def _load_batch(self, letter, batch_offset, target_page, token=None, silent=False):
        cache = self._artists_cache.get(letter)
        if cache is None:
            cache = {'items': {}, 'total': 0, 'batches': set(), 'failed': False}
            self._artists_cache[letter] = cache
        if batch_offset in cache['batches']:
            self._batch_loading = False
            if not silent:
                self._all_artists = self._build_page_slice(cache, target_page)
                Clock.schedule_once(lambda dt: self._display_current_page(), 0)
            return

        if token is None:
            self._load_token += 1
            token = self._load_token
        my_token = token

        self._batch_loading = True
        if not silent:
            self._show_loading_spinner()

        t_net = time.perf_counter()

        def _on_success(data):
            if my_token != self._load_token:
                return

            if isinstance(data, dict) and data.get('error'):
                self._batch_loading = False
                if not silent:
                    self._hide_loading_spinner()
                    cache['failed'] = True
                    logger.warning(f"⚠️ Сетевая ошибка для '{letter}': {data.get('error')}")
                    self.cards_container.clear()
                    self._show_result_label("Нет ответа от сервера. Проверьте интернет.", is_error=True)
                return

            dt_net = (time.perf_counter() - t_net) * 1000.0
            _perf_log.info(
                f"🌐 GET artists '{letter}' offset={batch_offset} OK {dt_net:.1f} ms"
            )
            perf_registry.add('songs.net.artists', dt_net)
            try:
                with perf('songs._load_batch.process', log_every=False):
                    self._batch_loading = False
                    cache['failed'] = False
                    if not isinstance(data, dict):
                        data = {"artists": [], "total": 0}
                    artists = data.get('artists', []) or []
                    total = data.get('total', 0) or 0

                    if total == 0 and len(artists) == 0 and not cache['items']:
                        self._hide_loading_spinner()
                        self.cards_container.clear()
                        self._show_result_label("Исполнителей не найдено")
                        self._hide_pagination()
                        return

                    for i, a in enumerate(artists):
                        name = a.get('artist') if isinstance(a, dict) else None
                        count = a.get('songs_count', 0) if isinstance(a, dict) else 0
                        if name and (letter != '#' or self._matches_letter(name, '#')):
                            cache['items'][batch_offset + i] = {
                                'artist': name, 'songs_count': count,
                            }
                    if total > 0:
                        cache['total'] = total
                    cache['batches'].add(batch_offset)
                    self._total_artists = cache['total']
                    logger.info(
                        f"📦 Батч '{letter}' offset={batch_offset}: "
                        f"+{len(artists)} (в кеше {len(cache['items'])}/{cache['total']})"
                    )

                    show_page = self._pending_page
                    self._pending_page = None
                    if show_page is None:
                        if silent:
                            return
                        show_page = target_page

                    self._page = show_page
                    self._ensure_valid_page()

                    # Проверяем, не нужен ли второй батч для стыка страниц (например, 196..202)
                    next_missing = self._get_missing_batch_offset(cache, self._page)
                    if next_missing is not None:
                        self._load_batch(
                            letter=letter,
                            batch_offset=next_missing,
                            target_page=self._page,
                            silent=False,
                        )
                        return

                    self._hide_loading_spinner()
                    self._all_artists = self._build_page_slice(cache, self._page)
                    Clock.schedule_once(lambda dt: self._display_current_page(), 0)
                    self._prefetch_adjacent_batches(letter, self._page)
            except Exception as e:
                self._batch_loading = False
                self._pending_page = None
                self._hide_loading_spinner()
                logger.error(f"❌ Ошибка _on_success: {e}")
                if not silent:
                    self._show_result_label("Ошибка загрузки", is_error=True)

        def _on_error(req, err):
            if my_token != self._load_token:
                return
            dt_net = (time.perf_counter() - t_net) * 1000.0
            _perf_log.warning(
                f"🌐 GET artists '{letter}' FAIL {dt_net:.1f} ms err={err}"
            )
            self._batch_loading = False
            self._pending_page = None
            if not silent:
                self._hide_loading_spinner()
                cache['failed'] = True
                logger.warning(f"⚠️ Ошибка загрузки '{letter}': {err}")
                self._show_retry_error(letter)

        api.get_artists_by_letter(
            letter=letter, limit=self._batch_size, offset=batch_offset,
            on_success=_on_success, on_failure=_on_error
        )

    def _show_retry_error(self, letter):
        self.cards_container.clear()
        self._show_result_label(
            "Нет ответа. Нажмите букву ещё раз",
            is_error=True
        )

    def _matches_letter(self, name, letter):
        if not name or not letter:
            return False
        first = name[0]
        if letter == '#':
            stripped = name.strip()
            if not stripped:
                return False
            first_ch = stripped[0]
            return not first_ch.isalpha() and not first_ch.isdigit()

        return first == letter

    def _load_artists(self, letter):
        with perf('songs._load_artists', log_every=False):
            self.current_artist = None
            self.current_letter = letter
            self._page = 0
            self._batch_loading = False
            self._pending_page = None

            self._load_token += 1
            my_token = self._load_token

            cache = self._artists_cache.get(letter)
            if (cache is not None
                    and not cache.get('failed')
                    and (cache.get('total', 0) > 0 or cache.get('batches'))):
                self._total_artists = cache['total']
                if self._is_page_cached(cache, 0):
                    self._all_artists = self._build_page_slice(cache, 0)
                    Clock.schedule_once(lambda dt: self._display_current_page(), 0)
                else:
                    self._load_page(0)
                return

            self._all_artists = []
            self._total_artists = 0
            self._artists_cache[letter] = {'items': {}, 'total': 0, 'batches': set(), 'failed': False}

            self._load_batch(letter=letter, batch_offset=0, target_page=0, token=my_token)

    # ---------- КЛИКИ ----------

    def on_song_selected(self, song_id, title):
        with perf('songs.action.on_song_selected', log_every=False):
            if not song_id:
                notify.error(get_text('load_error'))
                return
            self.save_search_state()
            self.save_current_state()
            previous_screen_state.set_previous('songs')
            if self.manager:
                if self.manager.has_screen('search_detail'):
                    scr = self.manager.get_screen('search_detail')
                    scr.set_previous_screen('songs')
                    if hasattr(scr, 'prepare_clean_screen'):
                        scr.prepare_clean_screen(song_id, title=title)
                    scr.set_song(song_id, title=title)
                    self.manager.current = 'search_detail'
                elif self.manager.has_screen('song_detail'):
                    scr = self.manager.get_screen('song_detail')
                    scr.set_previous_screen('songs')
                    if hasattr(scr, 'prepare_clean_screen'):
                        scr.prepare_clean_screen(song_id, title=title)
                    scr.set_song(song_id, title=title)
                    self.manager.current = 'song_detail'

    def on_letter_press(self, letter):
        with perf('songs.action.on_letter_press'):
            self._search_request_id += 1
            self.is_search_mode = False
            self.current_artist = None

            if self.search_bar:
                self.search_bar.clear()
            songs_state.invalidate_search()

            self._hide_search_pagination()
            self._recalc_page_size(force=True)

            self.current_letter = letter
            if self.songs_menu:
                self.songs_menu.set_current_letter(letter)

            self._page = 0
            self._last_display_key = None

            if self.cards_container:
                self.cards_container.clear()

            self._load_artists(letter)

    def on_artist_selected(self, artist, songs_count):
        with perf('songs.action.on_artist_selected', log_every=False):
            self.save_current_state()
            # ✅ Прямые вызовы
            previous_screen_state.set_previous('songs')
            artist_songs_state.set(artist, 1.0)
            if self.manager and self.manager.has_screen('artist_songs'):
                scr = self.manager.get_screen('artist_songs')
                scr.artist_name = artist
                scr._total_songs = 0
                scr._page = 0
                scr._is_loading = False
                scr._batch_loading = False
                scr._pending_page = None
                scr._update_top_nav_title(artist)
                scr._load_artist_songs(artist)
                self.manager.current = 'artist_songs'

    # ---------- ПОИСК ----------

    def _load_search_batch(self, query, batch_offset, target_page, req_id, silent=False):
        if batch_offset in self._search_cache['batches']:
            self._search_batch_loading = False
            if not silent:
                Clock.schedule_once(lambda dt: self._show_search_page(target_page), 0)
            return

        self._search_batch_loading = True
        if not silent:
            self._show_loading_spinner()

        t_net = time.perf_counter()

        def _on_success(data):
            if req_id != self._search_request_id:
                return
            self._search_batch_loading = False

            if data is None or not isinstance(data, dict):
                data = {"results": [], "total": 0}

            if data.get('error'):
                if not silent:
                    self._hide_loading_spinner()
                    self.cards_container.clear()
                    self._hide_search_pagination()
                    self._show_result_label(get_text('search_error'), is_error=True)
                return

            dt_net = (time.perf_counter() - t_net) * 1000.0
            logger.info(f"🌐 SEARCH '{query}' offset={batch_offset} OK {dt_net:.1f} ms")
            perf_registry.add('songs.net.search', dt_net)

            raw = data.get('results', []) or []
            total = data.get('total', 0) or 0
            if total == 0 and raw:
                total = batch_offset + len(raw)

            if total == 0 and not raw and not self._search_cache['items']:
                self._hide_loading_spinner()
                if self.cards_container:
                    self.cards_container.clear()
                self._hide_search_pagination()
                self._show_result_label(get_text('no_songs_found', 'Песни не найдены'))
                return

            for i, r in enumerate(raw):
                if isinstance(r, dict):
                    self._search_cache['items'][batch_offset + i] = {
                        'song_id': r.get('song_id', 0),
                        'artist': r.get('artist', ''),
                        'title': r.get('title', ''),
                        'tabs_count': r.get('tabs_count', 1),
                    }

            if total > 0:
                self._search_cache['total'] = total
            self._search_cache['batches'].add(batch_offset)
            self._search_total = self._search_cache['total']

            show_page = self._pending_search_page
            self._pending_search_page = None
            if show_page is None:
                if silent:
                    return
                show_page = target_page

            max_page = max(0, (self._search_total - 1) // self._page_size)
            show_page = min(show_page, max_page)

            next_missing = self._get_missing_search_batch_offset(show_page)
            if next_missing is not None:
                self._load_search_batch(
                    query=query,
                    batch_offset=next_missing,
                    target_page=show_page,
                    req_id=req_id,
                    silent=False,
                )
                return

            self._hide_loading_spinner()
            self._recalc_page_size(force=True)
            self._last_search_display_key = None
            self._show_search_page(show_page)

        def _on_error(req, err):
            if req_id != self._search_request_id:
                return
            self._search_batch_loading = False
            self._pending_search_page = None
            if not silent:
                self._on_search_error(err)

        api.search_songs(
            query=query,
            limit=self._search_batch_size,
            offset=batch_offset,
            on_success=_on_success,
            on_failure=_on_error,
        )

    def do_search(self, query):
        with perf('songs.action.do_search'):
            if not query or not query.strip():
                self.clear_search()
                return
            query = query.strip()

            self._search_request_id += 1
            req_id = self._search_request_id

            self.is_search_mode = True
            self.current_letter = None
            self.current_artist = None
            if self.songs_menu:
                self.songs_menu.set_current_letter(None)

            self._search_query = query
            self._search_page = 0
            self._search_total = 0
            self._search_batch_loading = False
            self._pending_search_page = None
            self._search_cache = {'items': {}, 'total': 0, 'batches': set(), 'failed': False}

            self._hide_pagination()
            self._hide_search_pagination()
            self._hide_result_label()
            if self.cards_container:
                self.cards_container.clear()

            self._recalc_page_size(force=True)
            self._last_search_display_key = None

            songs_state.save_search({
                'query': query,
                'search_page': 0,
            })

            self._load_search_batch(
                query=query,
                batch_offset=0,
                target_page=0,
                req_id=req_id,
                silent=False,
            )

    def _on_search_error(self, error):
        self._search_in_progress = False
        self._hide_loading_spinner()
        self._all_search_results = []
        self._search_results = []
        if self.cards_container:
            self.cards_container.clear()
        self._hide_search_pagination()
        self._show_result_label("Нет ответа от сервера. Проверьте интернет.", is_error=True)
        logger.error(f"Ошибка поиска: {error}")

    def clear_search(self):
        with perf('songs.action.clear_search', log_every=False):
            self.is_search_mode = False
            self.search_results = []
            self._all_search_results = []
            self._search_query = ""
            self._search_total = 0
            self._search_batch_loading = False
            self._pending_search_page = None
            self._search_cache = {'items': {}, 'total': 0, 'batches': set(), 'failed': False}
            self._search_in_progress = False
            self._search_token = str(time.time())
            self._last_search_display_key = None
            songs_state.invalidate_search()
            self._hide_result_label()
            self._hide_loading_spinner()
            self._hide_empty()
            self._hide_pagination()
            self._hide_search_pagination()
            self.current_letter = None
            self.current_artist = None
            if self.songs_menu:
                self.songs_menu.set_current_letter(None)
            self.cards_container.clear()
            self._recalc_page_size(force=True)

    # ---------- ОТОБРАЖЕНИЕ ----------

    def _display_current_page(self):
        with perf('songs._display_current_page', log_every=False):
            self._hide_loading_spinner()
            self._hide_search_pagination()
            if not self._all_artists:
                self._show_empty()
                self.cards_container.clear()
                self._hide_pagination()
                return
            self._hide_empty()

            self._show_pagination_bar()

            artists_to_show = self._all_artists[:self._page_size]

            first_artist = artists_to_show[0].get('artist', '') if artists_to_show else ''
            display_key = (
                self.current_letter,
                self._page,
                len(artists_to_show),
                first_artist,
                self._page_size,
            )
            if self._last_display_key != display_key:
                self.cards_container.set_artists(artists_to_show, self.on_artist_selected)
                self._last_display_key = display_key

            self._update_result_label_for_artists()
            self.save_current_state()

            Clock.schedule_once(
                lambda dt: self._update_cards_layout(len(artists_to_show)), 0
            )
            Clock.schedule_once(
                lambda dt: self._update_cards_layout(len(artists_to_show)), 0.15
            )

    def _show_temporary_hint(self, text, duration=1.5):
        self._show_result_label(text)
        if self._hint_timer:
            Clock.unschedule(self._hint_timer)
        self._hint_timer = Clock.schedule_once(lambda dt: self._restore_hint(), duration)

    def _restore_hint(self):
        self._hint_timer = None
        if self._all_artists:
            self._update_result_label_for_artists()
        elif self._all_search_results:
            self._update_search_result_label()
        elif getattr(self, 'counter_bar', None):
            self._hide_result_label()

    def _show_result_label(self, text, is_error=False):
        if getattr(self, 'counter_bar', None):
            self.counter_bar.set_status(text, is_error=is_error)
            self.counter_bar.opacity = 1
            if getattr(self, '_counter_anchor', None):
                self._counter_anchor.do_layout()
            self.counter_bar._redraw()

    def _hide_result_label(self):
        if getattr(self, 'counter_bar', None):
            self.counter_bar.opacity = 0

    def _show_empty(self, text=None):
        self._show_result_label(text or get_text('no_artists'))

    def _hide_empty(self):
        self._hide_result_label()

    def _show_loading(self, text=None):
        self._show_result_label(text or get_text('loading', 'Загрузка'))
        self._show_loading_spinner()

    def _hide_loading(self):
        self._hide_loading_spinner()

    def _update_result_label_for_artists(self):
        if not getattr(self, 'counter_bar', None):
            return
        if self.current_letter and self._all_artists:
            current_count = min((self._page + 1) * self._page_size, self._total_artists)
            self.counter_bar.set_counts(current_count, self._total_artists)
            self.counter_bar.opacity = 1
            if getattr(self, '_counter_anchor', None):
                self._counter_anchor.do_layout()
            self.counter_bar._redraw()

    # ---------- СОХРАНЕНИЕ / ВОССТАНОВЛЕНИЕ ----------

    def save_current_state(self):
        songs_state.save_alphabet({
            'current_letter': self.current_letter,
            'current_language': self.current_language,
            'page': self._page,
            'total_artists': self._total_artists,
            'has_more': True,
            'scroll_position': 1.0,
        })

    def save_search_state(self):
        if not self.is_search_mode:
            return
        songs_state.save_search({
            'query': self.search_bar.current_query if self.search_bar else "",
            'search_page': self._search_page,
        })

    def restore_search_state(self):
        with perf('songs.restore_search_state', log_every=False):
            saved = songs_state.get_search(allow_stale=True)
            if not saved:
                return False
            query = (saved.get('query') or '').strip()
            if not query:
                return False

            if self.search_bar:
                self.search_bar.set_text(query)

            self.is_search_mode = True
            self.current_letter = None
            self.current_artist = None
            if self.songs_menu:
                self.songs_menu.set_current_letter(None)

            self._recalc_page_size(force=True)
            target_page = saved.get('search_page', 0)
            self._search_query = query
            self._search_page = target_page
            self._search_total = 0
            self._search_batch_loading = False
            self._pending_search_page = None
            self._search_cache = {'items': {}, 'total': 0, 'batches': set(), 'failed': False}

            self._hide_pagination()
            self._hide_search_pagination()
            self._hide_result_label()
            if self.cards_container:
                self.cards_container.clear()

            self._search_request_id += 1
            req_id = self._search_request_id
            self._last_search_display_key = None

            start_batch = ((target_page * self._page_size) // self._search_batch_size) * self._search_batch_size
            self._load_search_batch(
                query=query,
                batch_offset=start_batch,
                target_page=target_page,
                req_id=req_id,
                silent=False,
            )
            return True

    def restore_state(self):
        with perf('songs.restore_state', log_every=False):
            if self.is_search_mode:
                return False
            if self.manager and self.manager.current != 'songs':
                return False
            saved = songs_state.get_alphabet(allow_stale=True)
            if not saved:
                return False
            try:
                self.current_letter = saved.get('current_letter')
                self.current_language = saved.get('current_language', 'ru')
                self._total_artists = saved.get('total_artists', 0)
                self._page = saved.get('page', 0)
                if self.songs_menu:
                    self.songs_menu.set_language(self.current_language)
                if self.current_letter and self.songs_menu:
                    self.songs_menu.set_current_letter(self.current_letter)
                if self.current_letter and self.current_letter in self._artists_cache:
                    cache = self._artists_cache[self.current_letter]
                    self._total_artists = cache['total']
                    self._ensure_valid_page()
                    if self._is_page_cached(cache, self._page):
                        self._all_artists = self._build_page_slice(cache, self._page)
                        Clock.schedule_once(lambda dt: self._display_current_page(), 0)
                    else:
                        self._load_page(self._page)
                else:
                    self.cards_container.clear()
                    self._restore_hint()
                    self._hide_result_label()
                    self._hide_pagination()
                return True
            except Exception as e:
                logger.error(f"❌ Ошибка восстановления: {e}")
                return False

    # ---------- LIFECYCLE ----------

    def on_pre_leave(self):
        with perf('songs.on_pre_leave', log_every=False):
            self.save_search_state()
            self.save_current_state()
        return super().on_pre_leave()

    def on_enter(self):
        with perf('songs.on_enter.total'):
            super().on_enter()

            if self._last_display_key is not None and not self.is_search_mode and self._all_artists:
                self._show_pagination_bar()
                self._update_result_label_for_artists()
                Clock.schedule_once(
                    lambda dt: self._update_cards_layout(len(self.cards_container.cards)), 0
                )
                return

            with perf('songs.on_enter.restore_search', log_every=False):
                self.restore_search_state()
            with perf('songs.on_enter.restore_state', log_every=False):
                restored = self.restore_state()
            if not restored and not self.is_search_mode:
                self._restore_hint()
                self._hide_result_label()
                self.cards_container.clear()
                self._hide_pagination()
                self._hide_search_pagination()

    def on_leave(self):
        try:
            total_rebuilds = 0
            if self._pagination_bar:
                total_rebuilds += self._pagination_bar._total_rebuilds
            if self._search_pagination_bar:
                total_rebuilds += self._search_pagination_bar._total_rebuilds
            _perf_log.info(f"📊 total_pagination_rebuilds={total_rebuilds}")
        except Exception:
            pass

        perf_registry.dump(prefix=f'[{self.name}]')
        self.save_current_state()
        if self._hint_timer:
            Clock.unschedule(self._hint_timer)
            self._hint_timer = None
        self._hide_loading_spinner()
        return super().on_leave()
