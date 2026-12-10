# screens/search/search_screen.py
from io import BytesIO
from threading import Thread

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.widget import Widget
from kivymd.uix.boxlayout import MDBoxLayout

from api.client import api
from config.layout_config import layout_config
from config.logger_config import screen_logger
from screens.base_screen import BaseScreen
from screens.components.loading_spinner import LoadingSpinner
from search_utils.search_widget import (
    SearchStudioCounterBar as CounterBar,
    SearchStudioPaginationBar as PaginationBar,
    StudioSearchHeaderBlock,
    StudioSearchResultCard as ResultCard,
)
from state.previous_screen import previous_screen_state
from state.search_state import search_state
from state.settings_state import settings_state as settings_manager
from localization.localization import get_text

logger = screen_logger('SearchScreen')

try:
    from data import load_asset_as_bytes
    HAS_ASSETS = True
except ImportError:
    HAS_ASSETS = False

    def load_asset_as_bytes(name):
        return None


# ============ КОНТЕЙНЕР КАРТОЧЕК ============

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
        self.max_cards = 6

    def _ensure_pool(self, count, on_click):
        while len(self._card_pool) < count:
            card = ResultCard(on_click=on_click)
            self._card_pool.append(card)

    def _apply_pool(self, items, on_click):
        visible_count = min(len(items), self.max_cards)
        self._ensure_pool(visible_count, on_click)
        self.clear_widgets()
        self.cards = []

        for i in range(visible_count):
            item = items[i]
            card = self._card_pool[i]
            card.height = ResultCard.CARD_HEIGHT
            card.opacity = 1
            card.disabled = False
            card.update_data(
                title=item.get('title', ''),
                result_type=item.get('result_type', 'song'),
                subtitle=item.get('subtitle', ''),
                song_id=item.get('song_id'),
                chord_name=item.get('chord_name'),
                term_id=item.get('term_id'),
                on_click=on_click,
                tabs_count=item.get('tabs_count', 1),
            )
            self.add_widget(card)
            self.cards.append(card)

        self.height = (
            visible_count * ResultCard.CARD_HEIGHT + max(0, visible_count - 1) * self.spacing
        ) if visible_count > 0 else 0

        if self.parent and hasattr(self.parent, '_update_cards_layout'):
            Clock.schedule_once(lambda dt: self.parent._update_cards_layout(visible_count), 0)

    def set_cards(self, items, on_click):
        self._apply_pool(items, on_click)

    def clear(self):
        self.clear_widgets()
        self.cards = []
        self.height = 0
        if self.parent and hasattr(self.parent, '_update_cards_layout'):
            Clock.schedule_once(lambda dt: self.parent._update_cards_layout(0), 0)

    def update_theme_colors(self):
        for c in self._card_pool:
            c.update_theme_colors()


# ============ ОБЁРТКА СО СВАЙПОМ ============

class SwipeableCardsWrapper(FloatLayout):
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
            dx = touch.x - self._touch_start[0]
            dy = touch.y - self._touch_start[1]
            if abs(dy) > dp(40) and abs(dy) > abs(dx) * 1.2:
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


# ============ ОСНОВНОЙ ЭКРАН ============

class SearchScreen(BaseScreen):
    MIN_PAGE_SIZE = 3
    MAX_PAGE_SIZE = 12
    PAGINATION_HEIGHT = dp(40) + dp(2)
    SONGS_BATCH_SIZE = 200

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = 'search'
        self.bg_image = None
        self.bg_color_inst = None
        self.bg_rect = None
        self._search_thread = None
        self._is_searching = False
        self.current_query = ""
        self._state_restored = False
        self._block_transition = False
        self._search_req_id = 0

        self._all_chords = []
        self._all_songs = []
        self._all_terms = []
        self._songs_cache = {'items': {}, 'total': 0, 'batches': set()}
        self._songs_batch_loading = False
        self._pending_songs_page = None
        self._active_tab = 'songs'

        self._page = 0
        self._page_size = 6
        self._page_size_locked = False
        self._last_window_size = None

        self._loading_overlay = None
        self._loading_spinner_widget = None

        self.header_block = None
        self.search_bar = None
        self._counter_anchor = None
        self.counter_bar = None
        self._cards_wrapper = None
        self.cards_container = None
        self._cards_top_offset = dp(6)
        self._cards_left_pad = dp(0)
        self._cards_right_pad = dp(0)
        self._pagination_container = None
        self._pagination_anchor = None
        self._pagination_bar = None

        self.load_background()
        self.init_ui()
        logger.info('Студийный экран поиска создан')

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
                    img = CoreImage(BytesIO(bg_data), ext="jpg")
                    self.texture = img.texture
        except Exception as e:
            logger.error(f'Ошибка фона: {e}')
        self.update_screen_background()

    def _update_rect(self, *args):
        if hasattr(self, 'bg_rect') and self.bg_rect:
            self.bg_rect.pos = self.pos
            self.bg_rect.size = self.size

    def update_screen_background(self):
        if not hasattr(self, 'bg_color_inst') or not hasattr(self, 'bg_rect'):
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
        if getattr(self, 'counter_bar', None):
            self.counter_bar.update_theme_colors()
        if self.cards_container:
            self.cards_container.update_theme_colors()
        if self._pagination_bar:
            self._pagination_bar.update_theme_colors()

    def update_language(self):
        if getattr(self, 'header_block', None):
            self.header_block.update_language()
        if getattr(self, 'counter_bar', None) and self.counter_bar.opacity > 0:
            self._update_counter_display()

    def init_ui(self):
        main_layout = MDBoxLayout(orientation='vertical', spacing=0, size_hint=(1, 1))

        top_padding = layout_config.get_top_padding()
        main_layout.add_widget(Widget(size_hint_y=None, height=top_padding))

        pad_val = layout_config.get_content_padding()
        padding = [pad_val, 0, pad_val, 0] if isinstance(pad_val, (int, float)) else list(pad_val)

        # === ЕДИНЫЙ СТУДИЙНЫЙ БЛОК: ВКЛАДКИ КАТЕГОРИЙ + СТРОКА ПОИСКА ===
        header_container = MDBoxLayout(
            orientation='vertical',
            size_hint=(1, None),
            height=dp(114),
            padding=[padding[0], dp(8), padding[2], dp(2)],
        )
        self.header_block = StudioSearchHeaderBlock(
            on_search=self.perform_search,
            on_clear=self.clear_search,
            on_tab_select=self._switch_tab,
        )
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

        # === КОНТЕЙНЕР КАРТОЧЕК ===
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

        # === СТУДИЙНАЯ ПАГИНАЦИЯ ===
        self._pagination_container = MDBoxLayout(
            orientation='vertical',
            size_hint=(1, None),
            height=0,
            opacity=0,
            disabled=True,
            md_bg_color=[0, 0, 0, 0],
            padding=[padding[0], dp(0), padding[2], dp(0)],
        )
        self._pagination_container.clip = True
        self._pagination_anchor = FloatLayout(size_hint=(1, 1))
        self._pagination_bar = PaginationBar(on_page_select=self._on_page_selected)
        self._pagination_bar.pos_hint = {'center_x': 0.5, 'center_y': 0.5}
        self._pagination_anchor.add_widget(self._pagination_bar)
        self._pagination_container.add_widget(self._pagination_anchor)
        main_layout.add_widget(self._pagination_container)

        bottom_padding = layout_config.get_bottom_nav_total_height() + dp(10)
        main_layout.add_widget(Widget(size_hint_y=None, height=bottom_padding))

        self.clear_widgets()
        self.add_widget(main_layout)
        self.update_theme_colors()
        self.header_block.set_active_tab('songs')
        Clock.schedule_once(lambda dt: self._update_cards_layout(0), 0)
        Clock.schedule_once(lambda dt: self._recalc_page_size(force=True), 0.25)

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
        card_step = ResultCard.CARD_HEIGHT + spacing
        n = int((available_h + spacing) / card_step)
        return max(self.MIN_PAGE_SIZE, min(self.MAX_PAGE_SIZE, n))

    def _recalc_page_size(self, force=False):
        if self._page_size_locked and not force:
            return
        new_size = self._calc_page_size()
        self._page_size = new_size
        self._page_size_locked = True
        if self.current_query:
            self._display_results()

    def on_size(self, *args):
        current_size = (Window.width, Window.height)
        if self._last_window_size is not None:
            old_w, old_h = self._last_window_size
            if abs(old_w - current_size[0]) < dp(50) and abs(old_h - current_size[1]) < dp(50):
                return
        self._last_window_size = current_size
        if self._page_size_locked:
            Clock.schedule_once(lambda dt: self._recalc_page_size(force=True), 0.25)

    def _update_cards_layout(self, count):
        if not self.cards_container or not self._cards_wrapper:
            return
        if self._cards_wrapper.height <= 1:
            return
        h_card = ResultCard.CARD_HEIGHT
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
        visible_count = len(self.cards_container.cards)
        for card in self.cards_container.cards:
            card.height = h_card
        self.cards_container.spacing = spacing
        self.cards_container.height = (
            visible_count * h_card + max(0, visible_count - 1) * spacing
        ) if visible_count > 0 else 0
        full_h = effective_max * h_card + max(0, effective_max - 1) * spacing
        max_top = self._cards_wrapper.top - self._cards_top_offset
        full_center_top = self._cards_wrapper.center_y + full_h * 0.5
        self.cards_container.top = min(max_top, full_center_top)
        self.cards_container.do_layout()
        for card in self.cards_container.cards:
            card._sync_children()

    def _show_loading_spinner(self):
        if self._loading_overlay:
            return
        overlay = FloatLayout(size_hint=(1, 1))
        spinner = LoadingSpinner(text=get_text('loading', 'Поиск...'))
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
        self._loading_overlay = overlay
        self._loading_spinner_widget = spinner
        self.add_widget(overlay)

    def _hide_loading_spinner(self):
        if self._loading_spinner_widget:
            self._loading_spinner_widget.stop_animation()
            self._loading_spinner_widget = None
        if self._loading_overlay:
            if self._loading_overlay.parent:
                self._loading_overlay.parent.remove_widget(self._loading_overlay)
            self._loading_overlay = None

    def _switch_tab(self, tab):
        self._active_tab = tab
        self._page = 0
        self._update_tabs_buttons()
        self._display_results()

    def _update_tabs_buttons(self):
        if getattr(self, 'header_block', None):
            songs_total = self._songs_cache.get('total', 0) or len(self._all_songs)
            self.header_block.set_active_tab(self._active_tab)
            self.header_block.set_counts(
                songs_total,
                len(self._all_chords),
                len(self._all_terms),
            )

    def _on_page_selected(self, page_index):
        if page_index == self._page:
            return
        self._page = page_index
        self._display_results()

    def _hide_pagination(self):
        if self._pagination_container:
            self._pagination_container.height = 0
            self._pagination_container.opacity = 0
            self._pagination_container.disabled = True

    def _show_status_counter(self, text, is_error=False):
        if getattr(self, 'counter_bar', None):
            self.counter_bar.set_status(text, is_error=is_error)
            self.counter_bar.opacity = 1
            if getattr(self, '_counter_anchor', None):
                self._counter_anchor.do_layout()
                self.counter_bar._redraw()

    def _hide_counter(self):
        if getattr(self, 'counter_bar', None):
            self.counter_bar.opacity = 0

    def _get_active_total(self):
        if self._active_tab == 'songs':
            return self._songs_cache.get('total', 0) or len(self._all_songs)
        elif self._active_tab == 'chords':
            return len(self._all_chords)
        return len(self._all_terms)

    def _update_counter_display(self):
        total = self._get_active_total()
        if total <= 0 or not getattr(self, 'counter_bar', None):
            self._hide_counter()
            return
        end = min((self._page + 1) * self._page_size, total)
        self.counter_bar.set_counts(end, total)
        self.counter_bar.opacity = 1
        if getattr(self, '_counter_anchor', None):
            self._counter_anchor.do_layout()
            self.counter_bar._redraw()

    # ---------- БАТЧИ ПО 200 ДЛЯ ПЕСЕН В ГЛОБАЛЬНОМ ПОИСКЕ ----------
    def _get_missing_songs_batch_offset(self, page_idx):
        start = page_idx * self._page_size
        total = self._songs_cache.get('total', 0)
        end = min(start + self._page_size, total) if total else start + self._page_size
        for idx in range(start, end):
            if idx not in self._songs_cache['items']:
                b_off = (idx // self.SONGS_BATCH_SIZE) * self.SONGS_BATCH_SIZE
                if b_off not in self._songs_cache['batches']:
                    return b_off
        return None

    def _build_songs_page_slice(self, page_idx):
        start = page_idx * self._page_size
        end = start + self._page_size
        total = self._songs_cache.get('total', 0)
        if total:
            end = min(end, total)
        return [
            self._songs_cache['items'][i]
            for i in range(start, end)
            if i in self._songs_cache['items']
        ]

    def _prefetch_next_songs_batch(self, page_idx):
        total = self._songs_cache.get('total', 0)
        if self._songs_batch_loading or total <= 0 or not self.current_query:
            return
        lookahead_idx = min(total - 1, (page_idx + 2) * self._page_size)
        next_batch = (lookahead_idx // self.SONGS_BATCH_SIZE) * self.SONGS_BATCH_SIZE
        if next_batch < total and next_batch not in self._songs_cache['batches']:
            self._load_songs_batch(
                query=self.current_query,
                batch_offset=next_batch,
                target_page=page_idx,
                req_id=self._search_req_id,
                silent=True,
            )

    def _load_songs_batch(self, query, batch_offset, target_page, req_id, silent=False):
        if batch_offset in self._songs_cache['batches']:
            self._songs_batch_loading = False
            if not silent:
                Clock.schedule_once(lambda dt: self._display_results(), 0)
            return
        self._songs_batch_loading = True
        if not silent:
            self._show_loading_spinner()

        def _on_success(data):
            if req_id != self._search_req_id:
                return
            self._songs_batch_loading = False
            if not isinstance(data, dict):
                data = {"results": [], "total": 0}
            raw = data.get('results', []) or []
            total = data.get('total', 0) or 0
            if total == 0 and raw:
                total = batch_offset + len(raw)
            for i, r in enumerate(raw):
                if isinstance(r, dict):
                    self._songs_cache['items'][batch_offset + i] = r
            if total > 0:
                self._songs_cache['total'] = total
            self._songs_cache['batches'].add(batch_offset)
            show_page = self._pending_songs_page
            self._pending_songs_page = None
            if show_page is None:
                if silent:
                    return
                show_page = target_page
            self._page = show_page
            next_missing = self._get_missing_songs_batch_offset(self._page)
            if next_missing is not None:
                self._load_songs_batch(
                    query=query,
                    batch_offset=next_missing,
                    target_page=self._page,
                    req_id=req_id,
                    silent=False,
                )
                return
            self._hide_loading_spinner()
            self._update_tabs_buttons()
            self._display_results()

        def _on_error(req, err):
            if req_id != self._search_req_id:
                return
            self._songs_batch_loading = False
            self._pending_songs_page = None
            if not silent:
                self._hide_loading_spinner()
                self._show_status_counter(get_text('search_error', 'Ошибка поиска'), is_error=True)

        api.search_songs(
            query=query,
            limit=self.SONGS_BATCH_SIZE,
            offset=batch_offset,
            on_success=_on_success,
            on_failure=_on_error,
        )

    def _display_results(self):
        self.cards_container.clear()
        self._is_searching = False
        if not self.current_query:
            self._hide_pagination()
            self._hide_counter()
            return
        if self._active_tab == 'songs':
            total = self._songs_cache.get('total', 0)
            if total <= 0:
                self._hide_pagination()
                self._show_status_counter(get_text('no_songs_found', 'Песни не найдены'))
                return
            missing_offset = self._get_missing_songs_batch_offset(self._page)
            if missing_offset is not None:
                if self._songs_batch_loading:
                    self._pending_songs_page = self._page
                    return
                self._load_songs_batch(
                    query=self.current_query,
                    batch_offset=missing_offset,
                    target_page=self._page,
                    req_id=self._search_req_id,
                    silent=False,
                )
                return
            page_slice = self._build_songs_page_slice(self._page)
            self._all_songs = page_slice
            self._prefetch_next_songs_batch(self._page)
        else:
            items = self._all_chords if self._active_tab == 'chords' else self._all_terms
            total = len(items)
            if total <= 0:
                self._hide_pagination()
                self._show_status_counter(get_text('search_not_found', 'Ничего не найдено'))
                return
            start = self._page * self._page_size
            end = min(start + self._page_size, total)
            page_slice = items[start:end]

        cards_data = []
        for item in page_slice:
            if self._active_tab == 'songs':
                cards_data.append({
                    'title': item.get('artist', ''),
                    'result_type': 'song',
                    'subtitle': item.get('title', ''),
                    'song_id': item.get('song_id'),
                    'tabs_count': item.get('tabs_count', 1),
                })
            elif self._active_tab == 'chords':
                chord_title = item.get('main_name', '').replace('\\', '/')
                cards_data.append({
                    'title': chord_title,
                    'result_type': 'chord',
                    'chord_name': chord_title,
                })
            else:
                cards_data.append({
                    'title': item.get('name', ''),
                    'result_type': 'term',
                    'term_id': item.get('id'),
                })

        self.cards_container.set_cards(cards_data, self.on_result_selected)
        self._update_counter_display()
        self._pagination_container.height = self.PAGINATION_HEIGHT
        self._pagination_container.opacity = 1
        self._pagination_container.disabled = False
        self._pagination_bar.set_total(total, self._page_size, self._page)
        Clock.schedule_once(lambda dt: self._update_cards_layout(len(page_slice)), 0)
        Clock.schedule_once(lambda dt: self._update_cards_layout(len(page_slice)), 0.12)

    def _on_swipe_up(self):
        total = self._get_active_total()
        if total > 0:
            max_page = (total - 1) // self._page_size
            if self._page < max_page:
                self._on_page_selected(self._page + 1)

    def _on_swipe_down(self):
        if self._get_active_total() > 0 and self._page > 0:
            self._on_page_selected(self._page - 1)

    def save_current_state(self):
        if self._block_transition:
            return
        search_state.save({
            'query': self.current_query,
            'songs': self._all_songs,
            'songs_cache': self._songs_cache,
            'chords': self._all_chords,
            'terms': self._all_terms,
            'active_tab': self._active_tab,
            'page': self._page,
        })

    def restore_state(self):
        if self._block_transition or self._state_restored:
            return self._state_restored
        state = search_state.get(allow_stale=True)
        if not state:
            return False
        try:
            self._all_songs = state.get('songs', [])
            self._songs_cache = state.get('songs_cache') or {'items': {}, 'total': 0, 'batches': set()}
            self._all_chords = state.get('chords', [])
            self._all_terms = state.get('terms', [])
            self._active_tab = state.get('active_tab', 'songs')
            self._page = state.get('page', 0)
            if state.get('query'):
                self.current_query = state['query']
                self.search_bar.set_text(self.current_query)
            self._update_tabs_buttons()
            if self._songs_cache.get('total', 0) or self._all_songs or self._all_chords or self._all_terms:
                self._display_results()
            else:
                self.cards_container.clear()
                self._hide_pagination()
                self._hide_counter()
            self._state_restored = True
            return True
        except Exception as e:
            logger.error(f"Ошибка восстановления: {e}")
            return False

    def clear_search(self):
        self._search_req_id += 1
        self._is_searching = False
        self._songs_batch_loading = False
        self._pending_songs_page = None
        self._hide_loading_spinner()
        self.cards_container.clear()
        self.current_query = ""
        self._all_songs = []
        self._songs_cache = {'items': {}, 'total': 0, 'batches': set()}
        self._all_chords = []
        self._all_terms = []
        self._state_restored = False
        if self.search_bar:
            self.search_bar.clear()
        search_state.invalidate()
        self._update_tabs_buttons()
        self._hide_pagination()
        self._hide_counter()
        self._pagination_bar.set_total(0, self._page_size, 0)

    def perform_search(self, query):
        query = query.strip()
        self.current_query = query
        self._state_restored = False
        if not query:
            self.clear_search()
            return
        self._search_req_id += 1
        req_id = self._search_req_id
        self._is_searching = True
        self._songs_batch_loading = False
        self._pending_songs_page = None
        self._songs_cache = {'items': {}, 'total': 0, 'batches': set()}
        self._all_songs = []
        self._all_chords = []
        self._all_terms = []
        self.cards_container.clear()
        self._hide_pagination()
        self._hide_counter()
        self._recalc_page_size(force=True)
        self._show_loading_spinner()
        self._search_thread = Thread(target=self._search_worker, args=(query, req_id), daemon=True)
        self._search_thread.start()

    def _search_worker(self, query, req_id):
        try:
            chords = self._search_chords(query)
            songs_res = self._search_songs_batch_sync(query, limit=self.SONGS_BATCH_SIZE, offset=0)
            terms = self._search_terms(query)
            Clock.schedule_once(lambda dt: self._on_search_complete(songs_res, chords, terms, req_id), 0)
        except Exception as e:
            logger.error(f"Ошибка поиска: {e}")
            Clock.schedule_once(lambda dt: self.clear_search(), 0)

    def _search_chords(self, query):
        try:
            import urllib.parse
            from config.app_config import config
            q_enc = urllib.parse.quote(query.strip(), safe="")
            url = f"{config.API_BASE_URL}/chords/search?query={q_enc}&limit=50"
            res = api._request_sync(url, method="GET", include_auth=False)
            if isinstance(res, dict):
                return res.get('results', [])
        except Exception as e:
            logger.error(f"Ошибка поиска аккордов: {e}")
        return []

    def _search_songs_batch_sync(self, query, limit=200, offset=0):
        try:
            import urllib.parse
            from config.app_config import config
            q_enc = urllib.parse.quote(query, safe="")
            url = f"{config.API_BASE_URL}/songs/search?q={q_enc}&limit={limit}&offset={offset}"
            res = api._request_sync(url, method="GET", include_auth=False)
            if isinstance(res, dict):
                return res
        except Exception as e:
            logger.error(f"Ошибка поиска песен: {e}")
        return {"results": [], "total": 0}

    def _search_terms(self, query):
        if len(query) < 2:
            return []
        try:
            user_lang = settings_manager.language
            lang = 'ru' if user_lang == 'ru' else 'en'
            res = api.search_terms_sync(query, lang=lang, limit=200)
            if isinstance(res, dict):
                return res.get('results', [])
        except Exception:
            pass
        return []

    def _on_search_complete(self, songs_res, chords, terms, req_id):
        if req_id != self._search_req_id:
            return
        self._is_searching = False
        self._hide_loading_spinner()
        raw_songs = songs_res.get('results', []) if isinstance(songs_res, dict) else []
        songs_total = (songs_res.get('total', 0) if isinstance(songs_res, dict) else 0) or len(raw_songs)
        self._songs_cache = {'items': {}, 'total': songs_total, 'batches': {0}}
        for i, r in enumerate(raw_songs):
            if isinstance(r, dict):
                self._songs_cache['items'][i] = r
        self._all_songs = raw_songs
        self._all_chords = chords
        self._all_terms = terms
        if songs_total > 0:
            self._active_tab = 'songs'
        elif self._all_chords:
            self._active_tab = 'chords'
        elif self._all_terms:
            self._active_tab = 'terms'
        self._page = 0
        self._update_tabs_buttons()
        self._display_results()
        self.save_current_state()

    def on_result_selected(self, result_type, chord_name, song_id, term_id):
        if result_type == "chord" and chord_name:
            self.select_chord(chord_name)
        elif result_type == "song" and song_id:
            self.select_song(song_id)
        elif result_type == "term" and term_id:
            self.select_term(term_id)

    def select_chord(self, chord_name):
        self.save_current_state()
        previous_screen_state.set_previous('search')
        previous_screen_state.set_pending_chord(chord_name)
        if self.manager and self.manager.has_screen('chord_detail'):
            self.manager.current = 'chord_detail'

    def select_song(self, song_id):
        self.save_current_state()
        artist, title = "", ""
        for child in self.cards_container.cards:
            if hasattr(child, 'song_id') and child.song_id == song_id:
                artist = getattr(child, 'title', '')
                title = getattr(child, 'subtitle', '')
                break
        if self.manager and self.manager.has_screen('search_screen_detail'):
            scr = self.manager.get_screen('search_screen_detail')
            scr.set_previous_screen('search')
            if hasattr(scr, 'prepare_clean_screen'):
                scr.prepare_clean_screen(song_id, artist, title)
            scr.set_song(song_id, artist, title)
            self.manager.current = 'search_screen_detail'

    def select_term(self, term_id):
        self.save_current_state()
        previous_screen_state.set_previous('search')
        if self.manager and self.manager.has_screen('search_term_detail'):
            scr = self.manager.get_screen('search_term_detail')
            scr.set_term(term_id, previous_screen='search')
            self.manager.current = 'search_term_detail'

    def go_back(self, instance=None):
        self.save_current_state()
        if hasattr(self, 'manager') and self.manager:
            self.manager.current = 'home'