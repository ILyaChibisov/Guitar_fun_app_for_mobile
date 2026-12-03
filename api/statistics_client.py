# api/statistics_client.py
"""
Клиент для работы со статистикой.
Содержит методы для получения аналитики по песням, пользователям и парсерам.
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
        """Получить заголовки с JWT-токеном"""
        return self._api._get_headers(include_auth=True)

    def _request(self, url, method='GET', data=None, on_success=None, on_failure=None):
        """Выполнить асинхронный запрос через основной API клиент"""
        return self._api._request(url, method, data, on_success, on_failure, include_auth=True)

    def _request_sync(self, url, method='GET', data=None):
        """Выполнить синхронный запрос через основной API клиент"""
        return self._api._request_sync(url, method, data, include_auth=True)

    # ============ СТАТИСТИКА ПЕСЕН ============

    def get_songs_statistics(self, on_success=None, on_failure=None):
        """Получить статистику песен в БД по алфавитам (асинхронно)"""
        url = f"{self._api.config.API_BASE_URL}/statistics/songs"
        Logger.info("StatisticsClient: запрос статистики песен")
        return self._request(
            url=url,
            method='GET',
            on_success=on_success,
            on_failure=on_failure,
        )

    def get_songs_statistics_sync(self):
        """Получить статистику песен в БД по алфавитам (синхронно, для фоновых потоков)"""
        url = f"{self._api.config.API_BASE_URL}/statistics/songs"
        try:
            response = self._api.session.get(
                url,
                headers=self._get_headers(),
                timeout=self._api.config.CONNECTION_TIMEOUT,
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"StatisticsClient.get_songs_statistics_sync: {e}")
            return {
                "total_songs": 0,
                "total_artists": 0,
                "ru_total": 0,
                "en_total": 0,
                "digits_total": 0,
                "other_total": 0,
                "other_artists": 0,
                "ru": [],
                "en": [],
                "digits": [],
            }


# Экземпляр клиента статистики
statistics_client = StatisticsClient()
