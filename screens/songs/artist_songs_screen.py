# screens/artist_songs_screen.py
"""
Экран списка песен исполнителя — в стиле студийной консоли (аналог favorites_screen).
- PageCardsContainer с невидимыми заполнителями.
- Карточки StudioArtistSongCard с металлической гитарой, винтами и двустрочной подписью (Артист / Песня).
- LED-счётчик X | Y сверху и мини-консоль пагинации снизу.
- Центрирование пачки карточек между счётчиком и пагинацией без касания краёв.
"""
import time
from io import BytesIO

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.widget import Widget

from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDRaisedButton
from kivymd.uix.label import MDLabel

from api.client import api
from artist_utils.card_widget import (
    StudioArtistSongCard as StaticSongCard,
    ArtistPaginationBar as PaginationBar,
    ArtistCounterBar as CounterBar,
)
from config.layout_config import layout_config
from config.logger_config import screen_logger
from config.navigation_config import navigate_back
from screens.base_screen import BaseScreen
from screens.components.loading_spinner import LoadingSpinner
from state.artist_songs_state import artist_songs_state
from state.previous_screen import previous_screen_state
from state.settings_state import settings_state as settings_manager
from localization.localization import get_text
from utils.notifications import notify
from utils.perf import perf, perf_registry

logger = screen_logger('ArtistSongs')

try:
    from data import load_asset_as_bytes
    HAS_ASSETS = True
except ImportError:
    HAS_ASSETS = False

    def load_asset_as_bytes(name):
        return None


class SongColors:
    @staticmethod
    def get_accent(theme_id):
        if theme_id == 'light':
            return [0.1, 0.55, 0.3, 1]
        elif theme_id == 'dark':
            return [1.0, 0.5, 0.0, 1]
        return [0.10, 0.42, 0.25, 1]

    @staticmethod
    def get_hint_color(theme_id):
        if theme_id == 'light':
            return [0.1, 0.1, 0.1, 1]
        return [1, 1, 1, 1]


class PageCardsContainer(MDBoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.spacing = dp(6)
        self.md_bg_color = [0, 0, 0, 0]
        self.cards = []
        self.padding = [0, 0, 0, 0]
        self._card_pool = []
        self.size_hint = (None, None)
        self.height = 0
        self.width = 0
        self.max_cards = 6

    def _ensure_pool(self, count):
        if len(self._card_pool) > count:
            while len(self._card_pool) > count:
                card = self._card_pool.pop()
                if card.parent:
                    self.remove_widget(card)
        while len(self._card_pool) < count:
            card = StaticSongCard()
            self.add_widget(card)
            self._card_pool.append(card)

    def sync_max_cards(self, max_cards):
        if self.max_cards == max_cards and len(self._card_pool) == max_cards:
            return
        self.max_cards = max_cards
        self._ensure_pool(max_cards)
        self.height = (
            self.max_cards * StaticSongCard.CARD_HEIGHT
            + (self.max_cards - 1) * self.spacing
        ) if self.max_cards > 0 else 0

    def _apply_pool(self, items, artist_name, on_click):
        self.sync_max_cards(self.max_cards)

        for i in range(self.max_cards):
            card = self._card_pool[i]
            if i < len(items):
                s = items[i]
                card.update_data(
                    song_id=s.get('song_id', 0),
                    artist=s.get('artist') or artist_name,
                    title=s.get('title', ''),
                    tabs_count=s.get('tabs_count', 1),
                    on_click=on_click,
                )
                card.height = StaticSongCard.CARD_HEIGHT
                card.opacity = 1
                card.disabled = False
            else:
                card.height = StaticSongCard.CARD_HEIGHT
                card.opacity = 0
                card.disabled = True
            card.update_theme_colors()

        self.cards = self._card_pool[:len(items)]
        self.height = (
            self.max_cards * StaticSongCard.CARD_HEIGHT
            + (self.max_cards - 1) * self.spacing
        ) if self.max_cards > 0 else 0

        if self.parent and hasattr(self.parent, '_update_cards_layout'):
            Clock.schedule_once(
                lambda dt: self.parent._update_cards_layout(len(items)), 0
            )

    def set_songs(self, songs, artist_name, on_click):
        with perf('artist_songs.cards.set_songs', log_every=False):
            self._apply_pool(songs, artist_name, on_click)

    def clear(self):
        for card in self._card_pool:
            card.opacity = 0
            card.disabled = True
        self.cards = []
        self.height = (
            self.max_cards * StaticSongCard.CARD_HEIGHT
            + (self.max_cards - 1) * self.spacing
        ) if self.max_cards > 0 else 0
        if self.parent and hasattr(self.parent, '_update_cards_layout'):
            Clock.schedule_once(
                lambda dt: self.parent._update_cards_layout(0), 0
            )

    def update_theme_colors(self):
        for c in self._card_pool:
            c.update_theme_colors()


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


class ArtistSongsScreen(BaseScreen):
    MIN_PAGE_SIZE = 3
    MAX_PAGE_SIZE = 15
    PAGINATION_HEIGHT = dp(40) + dp(2)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = 'artist_songs'
        self.artist_name = ''
        self._pending_artist = None

        self._page = 0
        self._page_size = 6
        self._page_size_locked = False
        self._batch_size = 200
        self._total_songs = 0
        self._songs_cache = {}

        self._batch_loading = False
        self._pending_page = None
        self._is_loading = False

        self._saved_scroll_position = 1.0
        self._is_restoring = False
        self._last_display_key = None

        self.cards_container = None
        self._cards_wrapper = None
        self._cards_top_offset = dp(6)
        self._cards_left_pad = dp(0)
        self._cards_right_pad = dp(0)

        self._main_layout = None
        self._counter_anchor = None
        self.counter_bar = None
        self.empty_label = None
        self.bg_color_inst = None
        self.bg_rect = None
        self.texture = None
        self._pagination_bar = None
        self._pagination_container = None
        self._pagination_anchor = None
        self._loading_spinner = None
        self._loading_spinner_widget = None
        self._spinner_pending = False
        self._retry_btn = None
        self._retry_container = None

        self._initialized = False
        self._going_back = False
        self._last_window_size = None

        self.load_background()
        self.init_ui()
        logger.info('Экран песен исполнителя создан (StudioArtistSongCard + StudioPaginationBar)')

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
            logger.error(f'Ошибка загрузки фона: {e}')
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
        theme_id = settings_manager.theme
        if hasattr(self, 'counter_bar') and self.counter_bar:
            self.counter_bar.update_theme_colors()
        if self.empty_label:
            self.empty_label.text_color = SongColors.get_hint_color(theme_id)
        if self._pagination_bar:
            self._pagination_bar.update_theme_colors()
        if self._retry_btn:
            self._retry_btn.md_bg_color = SongColors.get_accent(theme_id)
        if self.cards_container:
            self.cards_container.update_theme_colors()

    def update_language(self):
        if hasattr(self, 'counter_bar') and self.counter_bar and self.counter_bar.opacity > 0:
            self._update_count_label(self._total_songs)
        if self._retry_btn:
            self._retry_btn.text = get_text('retry', 'Повторить')

    # ============================================================
    # UI
    # ============================================================
    def init_ui(self):
        with perf('artist_songs.init_ui', log_every=False):
            main_layout = MDBoxLayout(
                orientation='vertical',
                spacing=dp(4),
                padding=[0, layout_config.get_top_padding() + dp(8), 0, 0],
            )
            self._main_layout = main_layout

            # === LED-счётчик "X | Y" ===
            self._counter_anchor = FloatLayout(
                size_hint=(1, None),
                height=dp(32),
            )
            self.counter_bar = CounterBar(opacity=0)
            self.counter_bar.pos_hint = {'center_x': 0.5, 'center_y': 0.5}
            self._counter_anchor.add_widget(self.counter_bar)
            main_layout.add_widget(self._counter_anchor)

            padding = layout_config.get_content_padding()

            # === Кнопка "Повторить" ===
            self._retry_container = MDBoxLayout(
                orientation='horizontal',
                size_hint=(1, None),
                height=0,
                md_bg_color=[0, 0, 0, 0],
                padding=[0, dp(4), 0, dp(4)]
            )
            self._retry_anchor = AnchorLayout(
                anchor_x='center', anchor_y='center', size_hint=(1, 1)
            )
            self._retry_btn = MDRaisedButton(
                text=get_text('retry', 'Повторить'),
                size_hint=(None, None),
                size=(dp(140), dp(40)),
                font_size=sp(13),
                md_bg_color=SongColors.get_accent(settings_manager.theme),
                text_color=[1, 1, 1, 1],
                on_release=self._on_retry_pressed
            )
            self._retry_anchor.add_widget(self._retry_btn)
            self._retry_container.add_widget(self._retry_anchor)
            main_layout.add_widget(self._retry_container)

            # === Карточки ===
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
            self.cards_container.sync_max_cards(self._page_size)
            self._cards_wrapper.add_widget(self.cards_container)
            self._cards_wrapper.bind(
                size=lambda *a: self._update_cards_layout(len(self.cards_container.cards)),
                pos=lambda *a: self._update_cards_layout(len(self.cards_container.cards)),
            )
            main_layout.add_widget(self._cards_wrapper)

            # === Студийная консоль пагинации ===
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

            # === Симметричный отступ снизу ===
            bottom_padding = layout_config.get_bottom_nav_total_height() + dp(6)
            main_layout.add_widget(Widget(size_hint_y=None, height=bottom_padding))

            self.add_widget(main_layout)
            self._initialized = True
            self.update_theme_colors()

        Clock.schedule_once(lambda dt: self._update_cards_layout(0), 0)
        Clock.schedule_once(lambda dt: self._update_cards_layout(0), 0.15)
        Clock.schedule_once(lambda dt: self._recalc_page_size(force=True), 0.3)

    def _update_cards_layout(self, count):
        if not self.cards_container or not self._cards_wrapper:
            return
        if self._cards_wrapper.height <= 1:
            return

        if self.cards_container.max_cards != self._page_size:
            self.cards_container.sync_max_cards(self._page_size)

        h_card = StaticSongCard.CARD_HEIGHT
        self.cards_container.x = self._cards_wrapper.x + self._cards_left_pad
        self.cards_container.width = max(
            dp(50),
            self._cards_wrapper.width - self._cards_left_pad - self._cards_right_pad
        )

        n_total = self.cards_container.max_cards
        self.cards_container.spacing = dp(6)
        expected_h = n_total * h_card + (n_total - 1) * self.cards_container.spacing
        if abs(self.cards_container.height - expected_h) > 1:
            self.cards_container.height = expected_h

        free_space = self._cards_wrapper.height - self.cards_container.height
        if free_space >= self._cards_top_offset * 2:
            self.cards_container.center_y = self._cards_wrapper.center_y
        else:
            self.cards_container.top = self._cards_wrapper.top - self._cards_top_offset

    # ============================================================
    # РАЗМЕР СТРАНИЦЫ
    # ============================================================
    def _calc_page_size(self):
        bottom_pad = layout_config.get_bottom_nav_total_height() + dp(6)
        min_edge_gap = self._cards_top_offset
        fixed_h = (
            layout_config.get_top_padding()
            + dp(8)
            + dp(32)
            + dp(8)
            + min_edge_gap * 2
            + self.PAGINATION_HEIGHT
            + bottom_pad
        )
        available_h = Window.height - fixed_h
        if available_h <= 0:
            return self.MIN_PAGE_SIZE
        spacing = dp(6)
        card_step = StaticSongCard.CARD_HEIGHT + spacing
        n = int((available_h + spacing) / card_step)
        return max(self.MIN_PAGE_SIZE, min(self.MAX_PAGE_SIZE, n))

    def _recalc_page_size(self, force=False):
        with perf('artist_songs._recalc_page_size', log_every=False):
            if self._page_size_locked and not force:
                return
            new_size = self._calc_page_size()
            if new_size == self._page_size:
                if not self._page_size_locked:
                    self._page_size_locked = True
                return
            self._page_size = new_size
            self._page_size_locked = True
            if self.cards_container:
                self.cards_container.sync_max_cards(new_size)
            if self.artist_name:
                self._ensure_valid_page()
            cache = self._songs_cache.get(self.artist_name)
            if cache:
                self._display_page(self._build_page_slice(cache, self._page))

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
            if self.cards_container:
                self.cards_container.sync_max_cards(new_size)
            if self.artist_name:
                self._ensure_valid_page()
            cache = self._songs_cache.get(self.artist_name)
            if cache:
                self._display_page(self._build_page_slice(cache, self._page))

    def _get_page_size(self):
        return self._page_size

    def _ensure_valid_page(self):
        page_size = self._get_page_size()
        if self._total_songs <= 0:
            self._page = 0
            return
        max_page = (self._total_songs - 1) // page_size
        if self._page > max_page:
            self._page = max_page

    # ============================================================
    # ЛЕЙБЛ СЧЁТЧИКА
    # ============================================================
    def _update_count_label(self, total):
        if not hasattr(self, 'counter_bar') or not self.counter_bar:
            return
        if total == 0:
            self.counter_bar.set_status(get_text('no_songs'), is_error=False)
            self.counter_bar.opacity = 1
            return
        page_size = self._get_page_size()
        current_count = min((self._page + 1) * page_size, total)
        self.counter_bar.set_counts(current_count, total)
        self.counter_bar.opacity = 1

    def _update_top_nav_title(self, artist=None):
        app = MDApp.get_running_app()
        if app and hasattr(app, 'top_nav'):
            artist_name = artist if artist is not None else self.artist_name
            if artist_name:
                display_name = artist_name if len(artist_name) <= 25 else artist_name[:22] + "..."
                app.top_nav.set_custom_title(display_name)

    # ============================================================
    # RETRY
    # ============================================================
    def _show_retry_button(self):
        if not self._retry_container:
            return
        self._retry_container.height = dp(56)
        self._retry_container.opacity = 1
        self._retry_container.disabled = False
        if self._retry_btn:
            self._retry_btn.text = get_text('retry', 'Повторить')

    def _hide_retry_button(self):
        if not self._retry_container:
            return
        self._retry_container.height = 0
        self._retry_container.opacity = 0
        self._retry_container.disabled = True

    def _on_retry_pressed(self, instance):
        if self.artist_name:
            self._load_artist_songs(self.artist_name)

    # ============================================================
    # ПАГИНАЦИЯ
    # ============================================================
    def _hide_pagination(self):
        if not self._pagination_container:
            return
        self._pagination_container.height = 0
        self._pagination_container.opacity = 0
        self._pagination_container.disabled = True

    def _show_pagination_bar(self):
        if not self._pagination_container:
            return
        self._pagination_container.height = self.PAGINATION_HEIGHT
        self._pagination_container.opacity = 1
        self._pagination_container.disabled = False
        self._pagination_bar.set_total(
            self._total_songs, self._get_page_size(), self._page
        )

    def _on_page_selected_from_bar(self, page_index):
        if page_index == self._page:
            return
        with perf('artist_songs.action.page_switch.total'):
            self._load_page(page_index)

    # ============================================================
    # КЭШ
    # ============================================================
    def _is_page_cached(self, cache, page):
        page_size = self._get_page_size()
        start = page * page_size
        total = cache['total']
        end = min(start + page_size, total) if total else start + page_size
        for idx in range(start, end):
            if idx not in cache['items']:
                return False
        return True

    def _build_page_slice(self, cache, page):
        page_size = self._get_page_size()
        start = page * page_size
        end = start + page_size
        total = cache['total']
        if total:
            end = min(end, total)
        return [cache['items'][i] for i in range(start, end) if i in cache['items']]

    def _load_page(self, page):
        with perf('artist_songs._load_page', log_every=False):
            if not self.artist_name:
                return
            cache = self._songs_cache.get(self.artist_name)
            if cache is None:
                return
            self._total_songs = cache['total']
            self._page = page
            if self._is_page_cached(cache, page):
                self._update_count_label(self._total_songs)
                self._display_page(self._build_page_slice(cache, page))
                return
            if self._batch_loading:
                self._pending_page = page
                return
            batch_offset = (page * self._get_page_size()) // self._batch_size * self._batch_size
            self._load_batch(self.artist_name, batch_offset, page)

    def _load_batch(self, artist, batch_offset, target_page):
        cache = self._songs_cache.get(artist)
        if cache is None:
            cache = {'items': {}, 'total': 0, 'batches': set()}
            self._songs_cache[artist] = cache

        if batch_offset in cache['batches']:
            self._batch_loading = False
            self._display_page(self._build_page_slice(cache, target_page))
            return

        self._batch_loading = True
        self._show_loading_spinner()
        t_net = time.perf_counter()

        def _on_success(data):
            dt_net = (time.perf_counter() - t_net) * 1000.0
            logger.info(f"🌐 GET songs '{artist}' offset={batch_offset} OK {dt_net:.1f} ms")
            perf_registry.add('artist_songs.net.songs', dt_net)
            with perf('artist_songs._load_batch.process', log_every=False):
                try:
                    self._batch_loading = False
                    self._is_loading = False
                    if data is None or not isinstance(data, dict):
                        data = {"songs": [], "total": 0}

                    if data.get('error'):
                        self._hide_loading_spinner()
                        if hasattr(self, 'counter_bar') and self.counter_bar:
                            self.counter_bar.set_status(get_text('loading_error'), is_error=True)
                            self.counter_bar.opacity = 1
                        self._show_empty(get_text('loading_error'))
                        self._show_retry_button()
                        return

                    songs = data.get('songs', [])
                    total = data.get('total', 0)
                    if not isinstance(songs, list):
                        songs = []

                    for i, s in enumerate(songs):
                        sid = s.get('song_id', 0) if isinstance(s, dict) else 0
                        title = s.get('title', '') if isinstance(s, dict) else ''
                        tabs = s.get('tabs_count', 1) if isinstance(s, dict) else 1
                        cache['items'][batch_offset + i] = {
                            'song_id': sid,
                            'artist': artist,
                            'title': title,
                            'tabs_count': tabs,
                        }

                    if total > 0:
                        cache['total'] = total
                    if batch_offset not in cache['batches']:
                        cache['batches'].add(batch_offset)

                    self._total_songs = cache['total']
                    show_page = self._pending_page
                    self._pending_page = None
                    if show_page is None:
                        show_page = target_page
                    self._page = show_page
                    self._ensure_valid_page()

                    if not self._is_page_cached(cache, self._page):
                        if cache['total'] and self._page * self._get_page_size() >= cache['total']:
                            self._hide_loading_spinner()
                            self._update_count_label(self._total_songs)
                            self._display_page(self._build_page_slice(cache, self._page))
                            return
                        page_size = self._get_page_size()
                        batch_offset2 = (self._page * page_size) // self._batch_size * self._batch_size
                        self._load_batch(artist, batch_offset2, self._page)
                        return

                    self._hide_loading_spinner()
                    self._update_top_nav_title(artist)
                    self._update_count_label(self._total_songs)
                    self._display_page(self._build_page_slice(cache, self._page))
                except Exception as e:
                    self._batch_loading = False
                    self._is_loading = False
                    self._pending_page = None
                    self._hide_loading_spinner()
                    logger.error(f"❌ Ошибка _on_success (artist_songs): {e}")
                    if hasattr(self, 'counter_bar') and self.counter_bar:
                        self.counter_bar.set_status(get_text('loading_error'), is_error=True)
                        self.counter_bar.opacity = 1
                    self._show_empty(get_text('loading_error'))
                    self._show_retry_button()

        def _on_error(req, err):
            dt_net = (time.perf_counter() - t_net) * 1000.0
            logger.warning(f"🌐 GET songs '{artist}' FAIL {dt_net:.1f} ms err={err}")
            self._batch_loading = False
            self._is_loading = False
            self._pending_page = None
            self._hide_loading_spinner()
            self._update_top_nav_title(artist)
            if hasattr(self, 'counter_bar') and self.counter_bar:
                self.counter_bar.set_status(get_text('loading_error'), is_error=True)
                self.counter_bar.opacity = 1
            self._show_empty(get_text('loading_error'))
            self._show_retry_button()

        api.get_songs_by_artist(
            artist=artist,
            limit=self._batch_size,
            offset=batch_offset,
            on_success=_on_success,
            on_failure=_on_error
        )

    def _display_page(self, songs_slice):
        with perf('artist_songs._display_page', log_every=False):
            if not songs_slice:
                if self._total_songs == 0:
                    self._show_empty()
                if self.cards_container:
                    self.cards_container.clear()
                self._hide_pagination()
                return

            self._hide_empty()
            self._hide_retry_button()

            first_song = songs_slice[0].get('song_id', 0) if songs_slice else 0
            display_key = (self.artist_name, self._page, len(songs_slice), first_song)
            if self._last_display_key != display_key:
                if self.cards_container:
                    self.cards_container.sync_max_cards(self._page_size)
                    self.cards_container.set_songs(
                        songs_slice, self.artist_name, self.on_song_selected
                    )
                self._last_display_key = display_key

            self._show_pagination_bar()
            self._update_count_label(self._total_songs)

            Clock.schedule_once(
                lambda dt: self._update_cards_layout(len(songs_slice)), 0
            )
            Clock.schedule_once(
                lambda dt: self._update_cards_layout(len(songs_slice)), 0.15
            )

    # ============================================================
    # СВАЙПЫ
    # ============================================================
    def _on_swipe_up(self):
        with perf('artist_songs.action.swipe_up', log_every=False):
            if self._total_songs <= 0:
                return
            max_page = (self._total_songs - 1) // self._get_page_size()
            if self._page < max_page:
                self._load_page(self._page + 1)

    def _on_swipe_down(self):
        with perf('artist_songs.action.swipe_down', log_every=False):
            if self._total_songs <= 0:
                return
            if self._page > 0:
                self._load_page(self._page - 1)

    # ============================================================
    # ОСНОВНЫЕ
    # ============================================================
    def set_artist(self, artist):
        self.artist_name = artist
        self._total_songs = 0
        self._page = 0
        self._is_loading = False
        self._batch_loading = False
        self._pending_page = None
        self._last_display_key = None
        self._hide_retry_button()
        self._update_top_nav_title(artist)
        self._update_count_label(0)
        if self.manager and self.manager.current == self.name:
            self._load_artist_songs(artist)
        else:
            self._pending_artist = artist

    def _load_artist_songs(self, artist):
        with perf('artist_songs._load_artist_songs', log_every=False):
            if self._is_loading:
                return
            self._is_loading = True
            self.artist_name = artist
            self._page = 0
            self._batch_loading = False
            self._pending_page = None
            self._last_display_key = None

            if self.cards_container:
                self.cards_container.clear()
            self._hide_empty()
            self._hide_pagination()
            self._hide_retry_button()
            self._show_loading_spinner()

            cache = self._songs_cache.get(artist)
            if cache is not None and self._is_page_cached(cache, 0):
                self._is_loading = False
                self._hide_loading_spinner()
                self._total_songs = cache['total']
                self._ensure_valid_page()
                self._update_top_nav_title(artist)
                self._update_count_label(self._total_songs)
                self._display_page(self._build_page_slice(cache, 0))
                return

            self._songs_cache[artist] = {'items': {}, 'total': 0, 'batches': set()}
            self._load_batch(artist, batch_offset=0, target_page=0)

    # ============================================================
    # СПИННЕР
    # ============================================================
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

    # ============================================================
    # EMPTY
    # ============================================================
    def _show_empty(self, text=None):
        if self.empty_label:
            if text:
                self.empty_label.text = text
            return

        theme_id = settings_manager.theme
        self.empty_label = MDLabel(
            text=text or get_text('no_artist_songs', 'Нет песен у этого исполнителя'),
            halign="center", font_size=sp(14),
            theme_text_color="Custom",
            text_color=SongColors.get_hint_color(theme_id),
            size_hint_y=None, height=dp(60)
        )
        if self._cards_wrapper:
            self._cards_wrapper.add_widget(self.empty_label)

    def _hide_empty(self):
        if self.empty_label and self.empty_label.parent:
            self.empty_label.parent.remove_widget(self.empty_label)
            self.empty_label = None

    # ============================================================
    # НАВИГАЦИЯ
    # ============================================================
    def on_song_selected(self, song_id, song_title):
        with perf('artist_songs.action.on_song_selected', log_every=False):
            if not song_id:
                notify.error(get_text('load_error'))
                return
            self._saved_scroll_position = 1.0
            self._save_state()
            previous_screen_state.set_previous('artist_songs')
            artist_songs_state.set(self.artist_name, self._saved_scroll_position)

            if hasattr(self, 'manager') and self.manager:
                if self.manager.has_screen('song_detail'):
                    screen = self.manager.get_screen('song_detail')
                    screen.set_previous_screen('artist_songs')
                    if hasattr(screen, 'prepare_clean_screen'):
                        screen.prepare_clean_screen(
                            song_id, artist=self.artist_name, title=song_title
                        )
                    screen.set_song(song_id, artist=self.artist_name, title=song_title)
                    self.manager.current = 'song_detail'

    def go_back(self, instance=None):
        if self._going_back:
            return
        self._going_back = True
        Clock.schedule_once(lambda dt: setattr(self, '_going_back', False), 0.5)
        navigate_back(self.manager, 'artist_songs')

    # ============================================================
    # STATE
    # ============================================================
    def _save_state(self):
        artist_songs_state.save({
            'artist_name': self.artist_name,
            'page': self._page,
            'total_songs': self._total_songs,
            'scroll_position': 1.0,
        })

    def _restore_state(self):
        with perf('artist_songs._restore_state', log_every=False):
            saved = artist_songs_state.get(allow_stale=True)
            if not saved:
                return False
            try:
                self._is_restoring = True
                self.artist_name = saved.get('artist_name', '')
                self._page = saved.get('page', 0)
                self._total_songs = saved.get('total_songs', 0)
                if not self.artist_name:
                    self._is_restoring = False
                    return False

                self._update_top_nav_title(self.artist_name)
                cache = self._songs_cache.get(self.artist_name)
                if cache is not None and self._is_page_cached(cache, self._page):
                    self._total_songs = cache['total']
                    self._ensure_valid_page()
                    self._update_count_label(self._total_songs)
                    self._display_page(self._build_page_slice(cache, self._page))
                else:
                    self._load_artist_songs(self.artist_name)
                self._is_restoring = False
                return True
            except Exception as e:
                logger.error(f"❌ Ошибка восстановления ArtistSongs: {e}")
                self._is_restoring = False
                return False

    # ============================================================
    # LIFECYCLE
    # ============================================================
    def on_enter(self):
        with perf('artist_songs.on_enter.total'):
            super().on_enter()

            if self._last_display_key is not None and self.artist_name:
                self._update_top_nav_title(self.artist_name)
                self._update_count_label(self._total_songs)
                self._show_pagination_bar()
                Clock.schedule_once(
                    lambda dt: self._update_cards_layout(len(self.cards_container.cards)), 0
                )
                return

            if self._restore_state():
                return

            if self._pending_artist:
                artist = self._pending_artist
                self._pending_artist = None
                self._load_artist_songs(artist)
                return

            if self.artist_name and not self._songs_cache.get(self.artist_name):
                self._load_artist_songs(self.artist_name)
                return

            cache = self._songs_cache.get(self.artist_name)
            if cache is not None:
                self._total_songs = cache['total']
                self._ensure_valid_page()
                self._update_count_label(self._total_songs)
                self._display_page(self._build_page_slice(cache, self._page))

    def on_pre_leave(self):
        with perf('artist_songs.on_pre_leave', log_every=False):
            self._save_state()
        return super().on_pre_leave()

    def on_leave(self):
        self._hide_loading_spinner()
        perf_registry.dump(prefix='[artist_songs]')
        if self.manager and self.manager.current != 'song_detail':
            app = MDApp.get_running_app()
            if app and hasattr(app, 'top_nav'):
                app.top_nav.clear_custom_title_widget()