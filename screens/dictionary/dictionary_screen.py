# screens/dictionary/dictionary_screen.py
import time
from io import BytesIO

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.widget import Widget

from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout

from api.client import api
from config.layout_config import layout_config
from config.logger_config import screen_logger
from dictionary_utils.card_widget import (
    StudioDictionaryHeaderBlock,
    StudioDictionaryTermCard as StaticTermCard,
    DictionaryPaginationBar as PaginationBar,
    DictionaryCounterBar as CounterBar,
)
from screens.base_screen import BaseScreen
from screens.components.loading_spinner import LoadingSpinner
from state.dictionary_state import dictionary_state
from state.previous_screen import previous_screen_state
from state.settings_state import settings_state as settings_manager
from localization.localization import get_text
from utils.perf import perf

logger = screen_logger('Dictionary')

try:
    from data import load_asset_as_bytes
    HAS_ASSETS = True
except ImportError:
    HAS_ASSETS = False

    def load_asset_as_bytes(name):
        return None


_shared_rus_flag_texture = None
_shared_eng_flag_texture = None


def load_shared_icons_sync():
    global _shared_rus_flag_texture, _shared_eng_flag_texture
    if _shared_rus_flag_texture is not None:
        return
    if HAS_ASSETS:
        try:
            rus_data = load_asset_as_bytes('rus_png')
            if rus_data:
                _shared_rus_flag_texture = CoreImage(BytesIO(rus_data), ext="png").texture
            eng_data = load_asset_as_bytes('eng_png')
            if eng_data:
                _shared_eng_flag_texture = CoreImage(BytesIO(eng_data), ext="png").texture
        except Exception as e:
            logger.error(f"Ошибка иконок: {e}")


class PageCardsContainer(MDBoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.spacing = dp(5)
        self.md_bg_color = [0, 0, 0, 0]
        self.cards = []
        self.padding = [0, 0, 0, 0]
        self._card_pool = []
        self.size_hint = (None, None)
        self.height = 0
        self.width = 0
        self.max_cards = 7

    def _ensure_pool(self, count, on_click):
        while len(self._card_pool) < count:
            card = StaticTermCard(on_click=on_click)
            self.add_widget(card)
            self._card_pool.append(card)

    def _apply_pool(self, items, on_click):
        self._ensure_pool(self.max_cards, on_click)
        for i, card in enumerate(self._card_pool):
            if i < len(items) and i < self.max_cards:
                card.update_data(items[i].get('id', 0), items[i].get('name', ''), on_click)
                card.height = StaticTermCard.CARD_HEIGHT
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
            visible_count * StaticTermCard.CARD_HEIGHT
            + max(0, visible_count - 1) * self.spacing
        ) if visible_count > 0 else 0

        if self.parent and hasattr(self.parent, '_update_cards_layout'):
            Clock.schedule_once(lambda dt: self.parent._update_cards_layout(visible_count), 0)

    def set_terms(self, terms, on_click):
        self._apply_pool(terms, on_click)

    def clear(self):
        for card in self._card_pool:
            card.opacity = 0
            card.disabled = True
        self.cards = []
        self.height = (
            self.max_cards * StaticTermCard.CARD_HEIGHT
            + max(0, self.max_cards - 1) * self.spacing
        ) if self.max_cards > 0 else 0
        if self.parent and hasattr(self.parent, '_update_cards_layout'):
            Clock.schedule_once(lambda dt: self.parent._update_cards_layout(0), 0)

    def update_theme_colors(self):
        for c in self._card_pool:
            c.update_theme_colors()


class SwipeableCardsWrapper(FloatLayout):
    SWIPE_THRESHOLD = dp(40)

    def __init__(self, on_swipe_up=None, on_swipe_down=None, **kwargs):
        super().__init__(**kwargs)
        self.on_swipe_up = on_swipe_up
        self.on_swipe_down = on_swipe_down
        self._touch_start = None
        self._swipe_handled = False

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)
        self._touch_start = touch.pos
        self._swipe_handled = False
        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        if self._touch_start is not None and not self._swipe_handled:
            dx, dy = touch.x - self._touch_start[0], touch.y - self._touch_start[1]
            if abs(dy) > self.SWIPE_THRESHOLD and abs(dy) > abs(dx) * 1.2:
                self._swipe_handled = True
                if dy > 0 and self.on_swipe_down:
                    self.on_swipe_down()
                elif dy < 0 and self.on_swipe_up:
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


class DictionaryScreen(BaseScreen):
    MIN_PAGE_SIZE = 3
    MAX_PAGE_SIZE = 12
    PAGINATION_HEIGHT = dp(40) + dp(2)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = 'dictionary'
        self.current_letter = None
        self.is_search_mode = False
        self.current_language = self._get_dict_lang()

        self._all_terms = []
        self._page = 0
        self._page_size = 7
        self._page_size_locked = False
        self._last_window_size = None
        self._batch_size = 200
        self._total_terms = 0
        self._terms_cache = {}
        self._batch_loading = False
        self._pending_page = None

        self._all_search_results = []
        self._search_page = 0
        self._search_token = ""
        self._search_in_progress = False

        self._load_token = 0
        self._last_display_key = None
        self._last_search_display_key = None

        self.header_block = None
        self.search_bar = None
        self.dictionary_menu = None
        self._counter_anchor = None
        self.counter_bar = None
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

        load_shared_icons_sync()
        self.init_ui()
        self.load_background()
        logger.info('Экран словаря создан (StudioDictionaryTermCard + StudioDictionaryHeaderBlock)')

    def _get_dict_lang(self):
        return 'ru' if settings_manager.language == 'ru' else 'en'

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
            logger.error(f'Ошибка фона: {e}')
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
        if getattr(self, 'header_block', None):
            self.header_block.update_language()
        new_lang = self._get_dict_lang()
        if self.current_language != new_lang:
            self.current_language = new_lang
            self._terms_cache.clear()
            self._last_display_key = None
            self.current_letter = None
            if self.dictionary_menu:
                self.dictionary_menu.set_language(self.current_language)
                self.dictionary_menu.set_current_letter(None)
            if self.cards_container:
                self.cards_container.clear()
            self._hide_pagination()
            self._hide_result_label()
        if getattr(self, 'counter_bar', None) and self.counter_bar.opacity > 0:
            if self.is_search_mode:
                self._update_search_result_label()
            elif self.current_letter and self._all_terms:
                self._update_result_label_for_letter()

    def init_ui(self):
        main_layout = MDBoxLayout(orientation='vertical', spacing=0, size_hint=(1, 1))
        main_layout.add_widget(Widget(size_hint_y=None, height=layout_config.get_top_padding()))
        pad_val = layout_config.get_content_padding()
        padding = [pad_val, 0, pad_val, 0] if isinstance(pad_val, (int, float)) else list(pad_val)

        # === ОБЪЕДИНЁННЫЙ СТУДИЙНЫЙ БЛОК: АЛФАВИТ + ПОИСК (идентично SongsScreen) ===
        header_container = MDBoxLayout(
            orientation='vertical',
            size_hint=(1, None),
            height=dp(114),
            padding=[padding[0], dp(8), padding[2], dp(2)],
        )

        self.header_block = StudioDictionaryHeaderBlock(
            on_letter_press=self.on_letter_press,
            on_search=self.do_search,
            on_clear=self.clear_search,
            current_language=self.current_language,
            rus_tex=_shared_rus_flag_texture,
            eng_tex=_shared_eng_flag_texture,
        )
        self.dictionary_menu = self.header_block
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

        # === КАРТОЧКИ ТЕРМИНОВ ===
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

        # === СТУДИЙНАЯ КОНСОЛЬ ПАГИНАЦИИ (АЛФАВИТ) ===
        self._pagination_container = MDBoxLayout(
            orientation='vertical',
            size_hint=(1, None),
            height=0,
            md_bg_color=[0, 0, 0, 0],
            padding=[padding[0], dp(0), padding[2], dp(0)],
        )
        self._pagination_container.clip = True
        self._pagination_anchor = FloatLayout(size_hint=(1, 1))
        self._pagination_bar = PaginationBar(on_page_select=self._on_page_selected_from_bar)
        self._pagination_bar.pos_hint = {'center_x': 0.5, 'center_y': 0.5}
        self._pagination_anchor.add_widget(self._pagination_bar)
        self._pagination_container.add_widget(self._pagination_anchor)
        main_layout.add_widget(self._pagination_container)

        # === СТУДИЙНАЯ КОНСОЛЬ ПАГИНАЦИИ (ПОИСК) ===
        self._search_pagination_container = MDBoxLayout(
            orientation='vertical',
            size_hint=(1, None),
            height=0,
            md_bg_color=[0, 0, 0, 0],
            padding=[padding[0], dp(0), padding[2], dp(0)],
        )
        self._search_pagination_container.clip = True
        self._search_pagination_anchor = FloatLayout(size_hint=(1, 1))
        self._search_pagination_bar = PaginationBar(on_page_select=self._on_search_page_selected)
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
        Clock.schedule_once(lambda dt: self._recalc_page_size(force=True), 0.3)

    def _update_cards_layout(self, count):
        if not self.cards_container or not self._cards_wrapper or self._cards_wrapper.height <= 1:
            return

        h_card = StaticTermCard.CARD_HEIGHT
        spacing = dp(5)
        avail_h = self._cards_wrapper.height - self._cards_top_offset * 2
        max_fit = max(1, int((avail_h + spacing) / (h_card + spacing)))
        effective_max = min(self._page_size, max_fit)
        self.cards_container.max_cards = effective_max

        self.cards_container.x = self._cards_wrapper.x + self._cards_left_pad
        self.cards_container.width = max(
            dp(50),
            self._cards_wrapper.width - self._cards_left_pad - self._cards_right_pad,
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

        max_top = self._cards_wrapper.top - self._cards_top_offset
        free_space = self._cards_wrapper.height - self.cards_container.height
        if free_space >= self._cards_top_offset * 2:
            self.cards_container.center_y = self._cards_wrapper.center_y
            if self.cards_container.top > max_top:
                self.cards_container.top = max_top
        else:
            self.cards_container.top = max_top

        self.cards_container.do_layout()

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
        card_step = StaticTermCard.CARD_HEIGHT + spacing
        n = int((available_h + spacing) / card_step)
        return max(self.MIN_PAGE_SIZE, min(self.MAX_PAGE_SIZE, n))

    def _recalc_page_size(self, force=False):
        if self._page_size_locked and not force:
            return
        new_size = self._calc_page_size()
        if new_size == self._page_size:
            if not self._page_size_locked:
                self._page_size_locked = True
            return
        self._page_size = new_size
        self._page_size_locked = True
        if self.current_letter:
            self._ensure_valid_page()
            self._display_current_page()

    def on_size(self, *args):
        current_size = (Window.width, Window.height)
        if self._last_window_size is not None:
            old_w, old_h = self._last_window_size
            if abs(old_w - current_size[0]) < dp(50) and abs(old_h - current_size[1]) < dp(50):
                return
        self._last_window_size = current_size
        if self._page_size_locked:
            Clock.schedule_once(lambda dt: self._recalc_on_rotation(), 0.3)

    def _recalc_on_rotation(self):
        new_size = self._calc_page_size()
        if new_size != self._page_size:
            self._page_size = new_size
            if self.current_letter:
                self._ensure_valid_page()
                self._display_current_page()

    def _ensure_valid_page(self):
        if self._total_terms <= 0:
            self._page = 0
            return
        max_page = (self._total_terms - 1) // self._page_size
        if self._page > max_page:
            self._page = max_page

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

    def _on_swipe_up(self):
        if self.is_search_mode:
            if not self._all_search_results:
                return
            total_pages = (len(self._all_search_results) + self._page_size - 1) // self._page_size
            if self._search_page < total_pages - 1:
                self._show_search_page(self._search_page + 1)
        else:
            if self._total_terms <= 0:
                return
            max_page = (self._total_terms - 1) // self._page_size
            if self._page < max_page:
                self._load_page(self._page + 1)

    def _on_swipe_down(self):
        if self.is_search_mode:
            if not self._all_search_results:
                return
            if self._search_page > 0:
                self._show_search_page(self._search_page - 1)
        else:
            if self._total_terms <= 0:
                return
            if self._page > 0:
                self._load_page(self._page - 1)

    def _show_search_page(self, page_idx):
        if not self._all_search_results:
            self._hide_search_pagination()
            return
        self._search_page = page_idx
        start = page_idx * self._page_size
        end = min(start + self._page_size, len(self._all_search_results))
        page_slice = self._all_search_results[start:end][:self._page_size]

        self._search_pagination_container.height = self.PAGINATION_HEIGHT
        self._search_pagination_container.opacity = 1
        self._search_pagination_container.disabled = False
        self._search_pagination_bar.set_total(
            len(self._all_search_results),
            self._page_size,
            self._search_page,
            on_click=self._on_search_page_selected,
        )

        first_term = page_slice[0]['id'] if page_slice else 0
        display_key = (self._search_page, len(page_slice), first_term, self._page_size)
        if self._last_search_display_key != display_key:
            self.cards_container.set_terms(page_slice, self.on_term_selected)
            self._last_search_display_key = display_key

        self._update_search_result_label()
        dictionary_state.save({
            'is_search_mode': True,
            'query': self.search_bar.current_query if self.search_bar else "",
            'search_page': self._search_page,
        })

        Clock.schedule_once(lambda dt: self._update_cards_layout(len(page_slice)), 0)
        Clock.schedule_once(lambda dt: self._update_cards_layout(len(page_slice)), 0.15)

    def _update_search_result_label(self):
        if not getattr(self, 'counter_bar', None):
            return
        if not self._all_search_results:
            self._hide_result_label()
            return
        end = min((self._search_page + 1) * self._page_size, len(self._all_search_results))
        self.counter_bar.set_counts(end, len(self._all_search_results))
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
        self._show_search_page(page_index)

    def _hide_pagination(self):
        if not self._pagination_container:
            return
        self._pagination_container.height = 0
        self._pagination_container.opacity = 0
        self._pagination_container.disabled = True

    def _show_pagination_bar(self):
        if not self._pagination_bar:
            return
        self._pagination_container.height = self.PAGINATION_HEIGHT
        self._pagination_container.opacity = 1
        self._pagination_container.disabled = False
        self._pagination_bar.set_total(max(self._total_terms, 1), self._page_size, self._page)

    def _on_page_selected_from_bar(self, page_index):
        if page_index == self._page:
            return
        self._load_page(page_index)

    def _is_page_cached(self, cache, page):
        start = page * self._page_size
        total = cache['total']
        end = min(start + self._page_size, total) if total else start + self._page_size
        for idx in range(start, end):
            if idx not in cache['items']:
                return False
        return True

    def _build_page_slice(self, cache, page):
        start = page * self._page_size
        end = start + self._page_size
        total = cache['total']
        if total:
            end = min(end, total)
        return [cache['items'][i] for i in range(start, end) if i in cache['items']]

    def _load_page(self, page):
        if not self.current_letter:
            return
        cache = self._terms_cache.get(self.current_letter)
        if cache is None:
            return
        if cache.get('failed'):
            self._load_batch(letter=self.current_letter, batch_offset=0, target_page=page)
            return
        self._total_terms = cache['total']
        self._page = page
        if self._is_page_cached(cache, page):
            self._all_terms = self._build_page_slice(cache, page)
            self._display_current_page()
            return
        if self._batch_loading:
            self._pending_page = page
            return
        batch_offset = (page * self._page_size) // self._batch_size * self._batch_size
        self._load_batch(letter=self.current_letter, batch_offset=batch_offset, target_page=page)

    def _load_batch(self, letter, batch_offset, target_page, token=None):
        cache = self._terms_cache.get(letter)
        if cache is None:
            cache = {'items': {}, 'total': 0, 'batches': set(), 'failed': False}
            self._terms_cache[letter] = cache
        if batch_offset in cache['batches']:
            self._batch_loading = False
            self._all_terms = self._build_page_slice(cache, target_page)
            Clock.schedule_once(lambda dt: self._display_current_page(), 0)
            return

        if token is None:
            self._load_token += 1
            token = self._load_token
        my_token = token

        self._batch_loading = True
        self._show_loading_spinner()

        def _on_success(data):
            if my_token != self._load_token:
                return
            if isinstance(data, dict) and data.get('error'):
                self._batch_loading = False
                self._hide_loading_spinner()
                cache['failed'] = True
                self.cards_container.clear()
                self._show_result_label("Нет ответа от сервера. Проверьте интернет.", is_error=True)
                return

            try:
                self._batch_loading = False
                cache['failed'] = False
                if not isinstance(data, dict):
                    data = {"terms": [], "total": 0}
                terms = data.get('terms', []) or []
                total = data.get('total', 0) or 0

                if total == 0 and len(terms) == 0:
                    self._hide_loading_spinner()
                    self.cards_container.clear()
                    self._show_result_label("Терминов не найдено")
                    self._hide_pagination()
                    return

                for i, a in enumerate(terms):
                    if isinstance(a, dict):
                        cache['items'][batch_offset + i] = {
                            'id': a.get('id', 0),
                            'name': a.get('name', ''),
                        }
                if total > 0:
                    cache['total'] = total
                cache['batches'].add(batch_offset)
                self._total_terms = cache['total']

                show_page = self._pending_page
                self._pending_page = None
                if show_page is None:
                    show_page = target_page
                self._page = show_page
                self._ensure_valid_page()

                if not self._is_page_cached(cache, self._page):
                    if cache['total'] and self._page * self._page_size >= cache['total']:
                        self._hide_loading_spinner()
                        self._all_terms = self._build_page_slice(cache, self._page)
                        Clock.schedule_once(lambda dt: self._display_current_page(), 0)
                        return
                    batch_offset2 = (self._page * self._page_size) // self._batch_size * self._batch_size
                    self._load_batch(letter=letter, batch_offset=batch_offset2, target_page=self._page)
                    return

                self._hide_loading_spinner()
                self._all_terms = self._build_page_slice(cache, self._page)
                Clock.schedule_once(lambda dt: self._display_current_page(), 0)
            except Exception as e:
                self._batch_loading = False
                self._pending_page = None
                self._hide_loading_spinner()
                logger.error(f"❌ Ошибка _on_success: {e}")
                self._show_result_label("Ошибка загрузки", is_error=True)

        def _on_error(req, err):
            if my_token != self._load_token:
                return
            self._batch_loading = False
            self._pending_page = None
            self._hide_loading_spinner()
            cache['failed'] = True
            self._show_retry_error(letter)

        api.get_terms_by_letter(
            letter=letter,
            lang=self.current_language,
            limit=self._batch_size,
            offset=batch_offset,
            on_success=_on_success,
            on_failure=_on_error,
        )

    def _show_retry_error(self, letter):
        self.cards_container.clear()
        self._show_result_label("Нет ответа. Нажмите букву ещё раз", is_error=True)

    def _load_terms(self, letter):
        self.current_letter = letter
        self._page = 0
        self._batch_loading = False
        self._pending_page = None
        self._load_token += 1
        my_token = self._load_token

        cache = self._terms_cache.get(letter)
        if cache is not None and not cache.get('failed') and (cache.get('total', 0) > 0 or cache.get('batches')):
            self._total_terms = cache['total']
            if self._is_page_cached(cache, 0):
                self._all_terms = self._build_page_slice(cache, 0)
                Clock.schedule_once(lambda dt: self._display_current_page(), 0)
            else:
                self._load_page(0)
            return

        self._all_terms = []
        self._total_terms = 0
        self._terms_cache[letter] = {'items': {}, 'total': 0, 'batches': set(), 'failed': False}
        self._load_batch(letter=letter, batch_offset=0, target_page=0, token=my_token)

    def on_term_selected(self, term_id, term_name):
        if not term_id:
            return
        self.save_current_state()
        previous_screen_state.set_previous('dictionary')
        if self.manager and self.manager.has_screen('term_detail'):
            scr = self.manager.get_screen('term_detail')
            if hasattr(scr, 'prepare_clean_screen'):
                scr.prepare_clean_screen(term_id, term_name, previous_screen='dictionary')
            self.manager.current = 'term_detail'
            Clock.schedule_once(lambda dt: scr.set_term(term_id, previous_screen='dictionary'), 0.05)

    def on_letter_press(self, letter):
        self._load_token += 1
        self._search_token = str(time.time())
        if self.dictionary_menu:
            self.dictionary_menu.set_current_letter(letter)
        self.is_search_mode = False
        if self.search_bar and self.search_bar.search_field.text:
            self.search_bar.clear()
        self._hide_search_pagination()
        self._recalc_page_size(force=True)
        self._last_display_key = None
        if self.cards_container:
            self.cards_container.clear()
        self._load_terms(letter)

    # ---------- ПОИСК ----------

    def do_search(self, query):
        query = query.strip()
        if len(query) < 2:
            self._show_temporary_hint(get_text('min_chars'), 1.5)
            return
        self.current_language = self._get_dict_lang()
        self.is_search_mode = True
        self.current_letter = None
        if self.dictionary_menu:
            self.dictionary_menu.set_current_letter(None)

        self._hide_pagination()
        self._hide_search_pagination()
        self._hide_result_label()
        if self.cards_container:
            self.cards_container.clear()
        self._recalc_page_size(force=True)

        self._search_token = str(time.time())
        token = self._search_token
        self._search_in_progress = True
        self._last_search_display_key = None
        dictionary_state.save({'is_search_mode': True, 'query': query, 'search_page': 0})

        self._show_loading_spinner()

        def _on_success(res):
            Clock.schedule_once(lambda dt: self._on_search_success(res, token), 0)

        def _on_failure(req, err):
            Clock.schedule_once(lambda dt: self._on_search_failed(req, err, token), 0)

        api.search_terms(
            query=query,
            lang=self.current_language,
            limit=200,
            on_success=_on_success,
            on_failure=_on_failure,
        )

    def _on_search_success(self, results, token):
        if token != self._search_token:
            return
        self._search_in_progress = False
        self._hide_loading_spinner()

        if isinstance(results, dict) and results.get('error'):
            self._all_search_results = []
            self.cards_container.clear()
            self._hide_search_pagination()
            self._show_result_label("Нет ответа от сервера. Проверьте интернет.", is_error=True)
            return

        raw = results.get('results', []) if isinstance(results, dict) else (
            results if isinstance(results, list) else []
        )
        self._all_search_results = [
            {'id': r.get('id', 0), 'name': r.get('name', '')}
            for r in raw if isinstance(r, dict)
        ]
        self._search_page = 0
        self._last_search_display_key = None

        if not self._all_search_results:
            self.cards_container.clear()
            self._hide_search_pagination()
            self._show_result_label(get_text('nothing_found', 'Ничего не найдено'))
        else:
            self._recalc_page_size(force=True)
            self._show_search_page(0)

    def _on_search_failed(self, req, error, token):
        if token != self._search_token:
            return
        self._search_in_progress = False
        self._hide_loading_spinner()
        self._all_search_results = []
        self.cards_container.clear()
        self._hide_result_label()
        self._hide_search_pagination()
        self._show_result_label("Нет ответа от сервера. Проверьте интернет.", is_error=True)

    def clear_search(self):
        self.is_search_mode = False
        self._all_search_results = []
        self._search_in_progress = False
        self._search_token = str(time.time())
        self._last_search_display_key = None
        self._hide_result_label()
        self._hide_loading_spinner()
        self._hide_pagination()
        self._hide_search_pagination()
        self.current_letter = None
        if self.dictionary_menu:
            self.dictionary_menu.set_current_letter(None)
        self.cards_container.clear()
        self._recalc_page_size(force=True)

    def _display_current_page(self):
        self._hide_loading_spinner()
        self._hide_search_pagination()
        if not self._all_terms:
            self._show_empty()
            self.cards_container.clear()
            self._hide_pagination()
            return
        self._hide_empty()

        self._show_pagination_bar()

        terms_to_show = self._all_terms[:self._page_size]

        first_term = terms_to_show[0].get('id', '') if terms_to_show else ''
        display_key = (self.current_letter, self._page, len(terms_to_show), first_term, self._page_size)
        if self._last_display_key != display_key:
            self.cards_container.set_terms(terms_to_show, self.on_term_selected)
            self._last_display_key = display_key

        self._update_result_label_for_letter()
        self.save_current_state()

        Clock.schedule_once(lambda dt: self._update_cards_layout(len(terms_to_show)), 0)
        Clock.schedule_once(lambda dt: self._update_cards_layout(len(terms_to_show)), 0.15)

    def _show_temporary_hint(self, text, duration=1.5):
        self._show_result_label(text)
        if self._hint_timer:
            Clock.unschedule(self._hint_timer)
        self._hint_timer = Clock.schedule_once(lambda dt: self._restore_hint(), duration)

    def _restore_hint(self):
        self._hint_timer = None
        if self._all_terms:
            self._update_result_label_for_letter()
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
        self._show_result_label(text or get_text('no_terms_for_letter', 'Нет терминов на эту букву'))

    def _hide_empty(self):
        self._hide_result_label()

    def save_current_state(self):
        dictionary_state.save({
            'current_letter': self.current_letter,
            'is_search_mode': self.is_search_mode,
            'current_language': self.current_language,
            'page': self._page,
            'total_terms': self._total_terms,
            'search_page': self._search_page,
            'query': self.search_bar.current_query if self.search_bar else "",
        })

    def restore_state(self):
        saved = dictionary_state.get(allow_stale=True)
        if not saved:
            return False
        try:
            self.current_letter = saved.get('current_letter')
            self.is_search_mode = saved.get('is_search_mode', False)
            self._page = saved.get('page', 0)
            self._total_terms = saved.get('total_terms', 0)
            self._search_page = saved.get('search_page', 0)

            if self.dictionary_menu:
                self.dictionary_menu.set_language(self.current_language)
                self.dictionary_menu.set_current_letter(self.current_letter)

            if self.is_search_mode:
                query = saved.get('query', '')
                if query:
                    self.search_bar.set_text(query)
                if self._all_search_results:
                    self._show_search_page(self._search_page)
                    return True
                else:
                    self.do_search(query)
                    return True

            if self.current_letter and self.current_letter in self._terms_cache:
                cache = self._terms_cache[self.current_letter]
                self._total_terms = cache['total']
                self._ensure_valid_page()
                if self._is_page_cached(cache, self._page):
                    self._all_terms = self._build_page_slice(cache, self._page)
                    Clock.schedule_once(lambda dt: self._display_current_page(), 0)
                else:
                    self._load_page(self._page)
            elif self.current_letter:
                self._load_terms(self.current_letter)
            else:
                self.cards_container.clear()
                self._restore_hint()
                self._hide_result_label()
                self._hide_pagination()
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка восстановления: {e}")
            return False

    def _update_result_label_for_letter(self):
        if not getattr(self, 'counter_bar', None):
            return
        if self.current_letter and self._all_terms:
            current_count = min((self._page + 1) * self._page_size, self._total_terms)
            self.counter_bar.set_counts(current_count, self._total_terms)
            self.counter_bar.opacity = 1
            if getattr(self, '_counter_anchor', None):
                self._counter_anchor.do_layout()
                self.counter_bar._redraw()

    def on_pre_leave(self):
        self.save_current_state()
        return super().on_pre_leave()

    def on_enter(self):
        with perf('dictionary.on_enter.total'):
            super().on_enter()

            new_lang = self._get_dict_lang()
            if self.current_language != new_lang:
                self.current_language = new_lang
                self._terms_cache.clear()
                self._last_display_key = None
                self.current_letter = None
                self.is_search_mode = False
                self._all_search_results = []
                if self.dictionary_menu:
                    self.dictionary_menu.set_language(self.current_language)
                    self.dictionary_menu.set_current_letter(None)
                if self.cards_container:
                    self.cards_container.clear()
                self._hide_pagination()
                self._hide_search_pagination()
                self._hide_result_label()

            try:
                app = MDApp.get_running_app()
                if app and hasattr(app, 'top_nav'):
                    app.top_nav.set_custom_title(get_text('dictionary'))
            except Exception:
                pass

            if self._last_search_display_key is not None and self.is_search_mode:
                self._show_search_page(self._search_page)
                return

            restored = self.restore_state()
            if not restored:
                self._restore_hint()
                self._hide_result_label()
                self.cards_container.clear()
                self._hide_pagination()
                self._hide_search_pagination()

    def on_leave(self):
        self.save_current_state()
        if hasattr(self, '_hint_timer') and self._hint_timer:
            Clock.unschedule(self._hint_timer)
            self._hint_timer = None
        self._hide_loading_spinner()