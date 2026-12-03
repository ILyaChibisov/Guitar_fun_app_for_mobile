# api/statistics_client.py
"""
Клиент для работы со статистикой.
Содержит методы для получения аналитики по песням, терминам, аккордам и пользователям.
"""
from kivy.logger import Logger
from api.client import api as base_api


class StatisticsClient:
    """Клиент для получения статистики с сервера"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._api = base_api

    def _get_headers(self):
        return self._api._get_headers(include_auth=True)

    def _request(self, url, method='GET', data=None, on_success=None, on_failure=None):
        return self._api._request(url, method, data, on_success, on_failure, include_auth=True)

    # ============ СТАТИСТИКА ПЕСЕН ============

    def get_songs_statistics(self, on_success=None, on_failure=None):
        """Получить статистику песен в БД по алфавитам"""
        url = f"{self._api.config.API_BASE_URL}/statistics/songs"
        Logger.info("StatisticsClient: запрос статистики песен")
        return self._request(url=url, method='GET', on_success=on_success, on_failure=on_failure)

    # ============ СТАТИСТИКА ТЕРМИНОВ ============

    def get_terms_statistics(self, on_success=None, on_failure=None):
        """Получить статистику словаря терминов по алфавитам"""
        url = f"{self._api.config.API_BASE_URL}/statistics/terms"
        Logger.info("StatisticsClient: запрос статистики терминов")
        return self._request(url=url, method='GET', on_success=on_success, on_failure=on_failure)

    # ============ СТАТИСТИКА АККОРДОВ ============

    def get_chords_statistics(self, on_success=None, on_failure=None):
        """Получить статистику аккордов по типам и вариантам"""
        url = f"{self._api.config.API_BASE_URL}/statistics/chords"
        Logger.info("StatisticsClient: запрос статистики аккордов")
        return self._request(url=url, method='GET', on_success=on_success, on_failure=on_failure)

    # ============ СТАТИСТИКА ПОЛЬЗОВАТЕЛЕЙ ============

    def get_users_statistics(self, on_success=None, on_failure=None):
        """Получить статистику пользователей, активности, избранного и промокодов"""
        url = f"{self._api.config.API_BASE_URL}/statistics/users"
        Logger.info("StatisticsClient: запрос статистики пользователей")
        return self._request(url=url, method='GET', on_success=on_success, on_failure=on_failure)


statistics_client = StatisticsClient()
