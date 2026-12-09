"""
Состояние экрана статистики админки (AdminStatsScreen).
Хранит кэш разделов с TTL и выбранные вкладки / периоды графиков.
"""
import threading
import time
from kivy.logger import Logger

logger = Logger.getChild('State:AdminStats')


class AdminStatsStateManager:
    _instance = None

    VALID_CATEGORIES = ('songs', 'chords', 'terms', 'users')

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._lock = threading.RLock()

        # Кэш по категориям: {cat_id: {'data': dict, 'ts': float}}
        self._cache = {}
        self._default_ttl = 180  # 3 минуты

        # Состояние навигации и фильтров
        self._active_category = 'songs'
        self._active_subtab = {
            'songs': 'ru',
            'terms': 'ru',
            'chords': None,
            'users': 'registrations',
        }
        self._users_period = 'day'
        self._users_chart_mode = 'line'

    # ============ КЭШ ДАННЫХ РАЗДЕЛОВ ============

    def save_category(self, cat_id: str, data: dict):
        if not isinstance(data, dict):
            return
        with self._lock:
            self._cache[cat_id] = {
                'data': dict(data),
                'ts': time.time(),
            }
        logger.debug(f"💾 AdminStats[{cat_id}] сохранён в кэш")

    def get_category(self, cat_id: str, max_age: int = None, allow_stale: bool = False) -> dict | None:
        with self._lock:
            entry = self._cache.get(cat_id)
            if entry is None:
                return None
            age = time.time() - entry['ts']
            ttl = max_age if max_age is not None else self._default_ttl
            if age >= ttl and not allow_stale:
                logger.debug(f"⏳ AdminStats[{cat_id}] устарел ({age:.0f}с)")
                return None
            return dict(entry['data'])

    def is_fresh(self, cat_id: str, max_age: int = None) -> bool:
        with self._lock:
            entry = self._cache.get(cat_id)
            if entry is None:
                return False
            ttl = max_age if max_age is not None else self._default_ttl
            return (time.time() - entry['ts']) < ttl

    def invalidate_category(self, cat_id: str = None):
        with self._lock:
            if cat_id is None:
                self._cache.clear()
            else:
                self._cache.pop(cat_id, None)

    # ============ СОСТОЯНИЕ ВКЛАДОК И ГРАФИКОВ ============

    @property
    def active_category(self) -> str:
        return self._active_category

    def set_active_category(self, cat_id: str):
        if cat_id in self.VALID_CATEGORIES:
            self._active_category = cat_id

    def get_subtab(self, cat_id: str):
        return self._active_subtab.get(cat_id)

    def set_subtab(self, cat_id: str, sub_id):
        self._active_subtab[cat_id] = sub_id

    @property
    def users_period(self) -> str:
        return self._users_period

    def set_users_period(self, period_id: str):
        self._users_period = period_id

    @property
    def users_chart_mode(self) -> str:
        return self._users_chart_mode

    def set_users_chart_mode(self, mode_id: str):
        self._users_chart_mode = mode_id

    def clear_all(self):
        with self._lock:
            self._cache.clear()


admin_stats_state = AdminStatsStateManager()
