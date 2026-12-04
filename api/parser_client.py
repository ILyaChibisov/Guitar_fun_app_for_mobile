# api/parser_client.py
"""
Клиент для работы с парсерами
Содержит все методы для управления парсерами (AMDM, MyTabs, AccordPro и т.д.)
"""
from kivy.logger import Logger
from api.client import api as base_api


class ParserClient:
    """Клиент для работы с парсерами"""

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
        """Получить заголовки для запросов"""
        return self._api._get_headers(include_auth=True)

    def _request(self, url, method='GET', data=None, on_success=None, on_failure=None):
        """Выполнить запрос через основной API клиент"""
        return self._api._request(url, method, data, on_success, on_failure, include_auth=True)

    def _request_sync(self, url, method='GET', data=None):
        """Синхронный запрос"""
        return self._api._request_sync(url, method, data, include_auth=True)

    # ============ ОБЩИЕ МЕТОДЫ ============

    def get_active_parser_status(self, on_success=None, on_failure=None):
        """Получить статус активного парсера"""
        url = f"{self._api.config.API_BASE_URL}/parsers/active"
        return self._request(url=url, method='GET', on_success=on_success, on_failure=on_failure)

    def get_active_parser_status_sync(self):
        """Получить статус активного парсера (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/active"
        try:
            response = self._api.session.get(url, headers=self._get_headers(), timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception:
            return {"success": True, "data": {"has_active_parser": False}}

    # ============ МЕТОДЫ ДЛЯ ПАРСЕРА AMDM ============

    def start_amdm_parser(self, start_page, end_page, subdomain, on_success=None, on_failure=None):
        """Запустить парсер AMDM"""
        url = f"{self._api.config.API_BASE_URL}/parsers/amdm/start"
        data = {"start_page": start_page, "end_page": end_page, "subdomain": subdomain}
        return self._request(url=url, method='POST', data=data, on_success=on_success, on_failure=on_failure)

    def start_amdm_parser_sync(self, start_page, end_page, subdomain):
        """Запустить парсер AMDM (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/amdm/start"
        data = {"start_page": start_page, "end_page": end_page, "subdomain": subdomain}
        try:
            response = self._api.session.post(url, json=data, headers=self._get_headers(), timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка запуска парсера AMDM: {e}")
            return None

    def pause_amdm_parser(self, on_success=None, on_failure=None):
        """Поставить на паузу парсер AMDM"""
        url = f"{self._api.config.API_BASE_URL}/parsers/amdm/pause"
        return self._request(url=url, method='POST', on_success=on_success, on_failure=on_failure)

    def pause_amdm_parser_sync(self):
        """Поставить на паузу парсер AMDM (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/amdm/pause"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка паузы парсера AMDM: {e}")
            return None

    def resume_amdm_parser(self, on_success=None, on_failure=None):
        """Возобновить парсер AMDM"""
        url = f"{self._api.config.API_BASE_URL}/parsers/amdm/resume"
        return self._request(url=url, method='POST', on_success=on_success, on_failure=on_failure)

    def resume_amdm_parser_sync(self):
        """Возобновить парсер AMDM (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/amdm/resume"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка возобновления парсера AMDM: {e}")
            return None

    def stop_amdm_parser(self, on_success=None, on_failure=None):
        """Остановить парсер AMDM"""
        url = f"{self._api.config.API_BASE_URL}/parsers/amdm/stop"
        return self._request(url=url, method='POST', on_success=on_success, on_failure=on_failure)

    def stop_amdm_parser_sync(self):
        """Остановить парсер AMDM (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/amdm/stop"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка остановки парсера AMDM: {e}")
            return None

    def test_amdm_parser(self, start_page=0, end_page=54, subdomain="amdm",
                         on_success=None, on_failure=None):
        """Тестовый парсинг одной случайной песни AMDM без сохранения (асинхронно)"""
        url = (
            f"{self._api.config.API_BASE_URL}/parsers/amdm/test"
            f"?start_page={start_page}&end_page={end_page}&subdomain={subdomain}"
        )
        return self._request(url=url, method='POST', on_success=on_success, on_failure=on_failure)

    def test_amdm_parser_sync(self, start_page=0, end_page=54, subdomain="amdm"):
        """Тестовый парсинг одной случайной песни AMDM без сохранения (синхронно)"""
        url = (
            f"{self._api.config.API_BASE_URL}/parsers/amdm/test"
            f"?start_page={start_page}&end_page={end_page}&subdomain={subdomain}"
        )
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=45)
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка тестового парсинга AMDM: {e}")
            return {
                "success": False,
                "error_type": "client_network_error",
                "error": f"Не удалось связаться с сервером API: {e}",
            }

    def reset_amdm_parser(self, on_success=None, on_failure=None):
        """Сброс состояния и статистики парсера AMDM"""
        url = f"{self._api.config.API_BASE_URL}/parsers/amdm/reset"
        return self._request(url=url, method='POST', on_success=on_success, on_failure=on_failure)

    def reset_amdm_parser_sync(self):
        """Сброс состояния и статистики парсера AMDM (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/amdm/reset"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=15)
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка сброса парсера AMDM: {e}")
            return None

    def get_amdm_parser_status(self, on_success=None, on_failure=None):
        """Получить статус парсера AMDM"""
        url = f"{self._api.config.API_BASE_URL}/parsers/amdm/status"
        return self._request(url=url, method='GET', on_success=on_success, on_failure=on_failure)

    def get_amdm_parser_status_sync(self):
        """Получить статус парсера AMDM (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/amdm/status"
        try:
            response = self._api.session.get(url, headers=self._get_headers(), timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка получения статуса парсера AMDM: {e}")
            return None

    def get_amdm_recent_songs(self, limit=10, on_success=None, on_failure=None):
        """Получить последние песни из AMDM"""
        url = f"{self._api.config.API_BASE_URL}/parsers/amdm/recent?limit={limit}"
        return self._request(url=url, method='GET', on_success=on_success, on_failure=on_failure)

    # ============ МЕТОДЫ ДЛЯ ПАРСЕРА MYTABS ============

    def test_mytabs_parser(self, start_page=0, end_page=57, subdomain="mytabs",
                           on_success=None, on_failure=None):
        """Тестовый парсинг одной случайной песни MyTabs без сохранения (асинхронно)"""
        url = (
            f"{self._api.config.API_BASE_URL}/parsers/mytabs/test"
            f"?start_page={start_page}&end_page={end_page}&subdomain={subdomain}"
        )
        return self._request(url=url, method='POST', on_success=on_success, on_failure=on_failure)

    def test_mytabs_parser_sync(self, start_page=0, end_page=57, subdomain="mytabs"):
        """Тестовый парсинг одной случайной песни MyTabs без сохранения (синхронно)"""
        url = (
            f"{self._api.config.API_BASE_URL}/parsers/mytabs/test"
            f"?start_page={start_page}&end_page={end_page}&subdomain={subdomain}"
        )
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=45)
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка тестового парсинга MyTabs: {e}")
            return {
                "success": False,
                "error_type": "client_network_error",
                "error": f"Не удалось связаться с сервером API: {e}",
            }

    def reset_mytabs_parser(self, on_success=None, on_failure=None):
        """Сброс состояния и статистики парсера MyTabs"""
        url = f"{self._api.config.API_BASE_URL}/parsers/mytabs/reset"
        return self._request(url=url, method='POST', on_success=on_success, on_failure=on_failure)

    def reset_mytabs_parser_sync(self):
        """Сброс состояния и статистики парсера MyTabs (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/mytabs/reset"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=15)
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка сброса парсера MyTabs: {e}")
            return None


    def start_mytabs_parser(self, start_page, end_page, subdomain, on_success=None, on_failure=None):
        """Запустить парсер MyTabs"""
        url = f"{self._api.config.API_BASE_URL}/parsers/mytabs/start"
        data = {"start_page": start_page, "end_page": end_page, "subdomain": subdomain}
        return self._request(url=url, method='POST', data=data, on_success=on_success, on_failure=on_failure)

    def start_mytabs_parser_sync(self, start_page, end_page, subdomain):
        """Запустить парсер MyTabs (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/mytabs/start"
        data = {"start_page": start_page, "end_page": end_page, "subdomain": subdomain}
        try:
            response = self._api.session.post(url, json=data, headers=self._get_headers(), timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка запуска парсера MyTabs: {e}")
            return None

    def pause_mytabs_parser(self, on_success=None, on_failure=None):
        """Поставить на паузу парсер MyTabs"""
        url = f"{self._api.config.API_BASE_URL}/parsers/mytabs/pause"
        return self._request(url=url, method='POST', on_success=on_success, on_failure=on_failure)

    def pause_mytabs_parser_sync(self):
        """Поставить на паузу парсер MyTabs (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/mytabs/pause"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка паузы парсера MyTabs: {e}")
            return None

    def resume_mytabs_parser(self, on_success=None, on_failure=None):
        """Возобновить парсер MyTabs"""
        url = f"{self._api.config.API_BASE_URL}/parsers/mytabs/resume"
        return self._request(url=url, method='POST', on_success=on_success, on_failure=on_failure)

    def resume_mytabs_parser_sync(self):
        """Возобновить парсер MyTabs (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/mytabs/resume"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка возобновления парсера MyTabs: {e}")
            return None

    def stop_mytabs_parser(self, on_success=None, on_failure=None):
        """Остановить парсер MyTabs"""
        url = f"{self._api.config.API_BASE_URL}/parsers/mytabs/stop"
        return self._request(url=url, method='POST', on_success=on_success, on_failure=on_failure)

    def stop_mytabs_parser_sync(self):
        """Остановить парсер MyTabs (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/mytabs/stop"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка остановки парсера MyTabs: {e}")
            return None

    def get_mytabs_parser_status(self, on_success=None, on_failure=None):
        """Получить статус парсера MyTabs"""
        url = f"{self._api.config.API_BASE_URL}/parsers/mytabs/status"
        return self._request(url=url, method='GET', on_success=on_success, on_failure=on_failure)

    def get_mytabs_parser_status_sync(self):
        """Получить статус парсера MyTabs (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/mytabs/status"
        try:
            response = self._api.session.get(url, headers=self._get_headers(), timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка получения статуса парсера MyTabs: {e}")
            return None

    def get_mytabs_recent_songs(self, limit=10, on_success=None, on_failure=None):
        """Получить последние песни из MyTabs"""
        url = f"{self._api.config.API_BASE_URL}/parsers/mytabs/recent?limit={limit}"
        return self._request(url=url, method='GET', on_success=on_success, on_failure=on_failure)

    # ============ МЕТОДЫ ДЛЯ ПАРСЕРА ACCORDPRO ============

    def start_accord_pro_parser(
            self,
            start_group: int = 0,
            end_group: int = 999999,
            retry_failed: bool = False,
            on_success=None,
            on_failure=None,
    ):
        """Запустить парсер AccordPro"""
        url = f"{self._api.config.API_BASE_URL}/parsers/accordpro/start"
        data = {
            "start_group": start_group,
            "end_group": end_group,
            "retry_failed": retry_failed,
        }
        return self._request(url=url, method='POST', data=data, on_success=on_success, on_failure=on_failure)

    def start_accord_pro_parser_sync(self, start_group: int = 0, end_group: int = 999999, retry_failed: bool = False):
        """Запустить парсер AccordPro (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/accordpro/start"
        data = {
            "start_group": start_group,
            "end_group": end_group,
            "retry_failed": retry_failed,
        }
        try:
            response = self._api.session.post(url, json=data, headers=self._get_headers(), timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка запуска парсера AccordPro: {e}")
            return None

    def stop_accord_pro_parser(self, on_success=None, on_failure=None):
        """Остановить парсер AccordPro"""
        url = f"{self._api.config.API_BASE_URL}/parsers/accordpro/stop"
        return self._request(url=url, method='POST', on_success=on_success, on_failure=on_failure)

    def stop_accord_pro_parser_sync(self):
        """Остановить парсер AccordPro (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/accordpro/stop"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка остановки парсера AccordPro: {e}")
            return None

    def test_accord_pro_parser(self, on_success=None, on_failure=None):
        """Тестовый парсинг одной песни AccordPro без сохранения (асинхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/accordpro/test"
        return self._request(url=url, method='POST', data={}, on_success=on_success, on_failure=on_failure)

    def test_accord_pro_parser_sync(self):
        """Тестовый парсинг одной песни AccordPro без сохранения (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/accordpro/test"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=45)
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка тестового парсинга AccordPro: {e}")
            return {
                "success": False,
                "error": "CLIENT_NETWORK_ERROR",
                "message": f"Не удалось связаться с сервером API: {e}",
            }

    def reset_accord_pro_parser(self, on_success=None, on_failure=None):
        """Сброс состояния и статистики парсера AccordPro"""
        url = f"{self._api.config.API_BASE_URL}/parsers/accordpro/reset"
        return self._request(url=url, method='POST', on_success=on_success, on_failure=on_failure)

    def reset_accord_pro_parser_sync(self):
        """Сброс состояния и статистики парсера AccordPro (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/accordpro/reset"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=15)
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка сброса парсера AccordPro: {e}")
            return None

    def get_accord_pro_status(self, tail: int = 30, on_success=None, on_failure=None):
        """Получить статус парсера AccordPro"""
        url = f"{self._api.config.API_BASE_URL}/parsers/accordpro/status?tail={tail}"
        return self._request(url=url, method='GET', on_success=on_success, on_failure=on_failure)

    def get_accord_pro_status_sync(self, tail: int = 30):
        """Получить статус парсера AccordPro (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/accordpro/status?tail={tail}"
        try:
            response = self._api.session.get(url, headers=self._get_headers(), timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка получения статуса парсера AccordPro: {e}")
            return None

    def get_accord_pro_recent(self, limit: int = 20, on_success=None, on_failure=None):
        """Получить последние песни из AccordPro"""
        url = f"{self._api.config.API_BASE_URL}/parsers/accordpro/recent?limit={limit}"
        return self._request(url=url, method='GET', on_success=on_success, on_failure=on_failure)

    # ============ МЕТОДЫ ДЛЯ ПАРСЕРА AKKORDUS ============

    def start_akkordus_parser(
            self,
            start_group: int = 0,
            end_group: int = 999999,
            retry_failed: bool = False,
            on_success=None,
            on_failure=None,
    ):
        """Запустить парсер Akkordus"""
        url = f"{self._api.config.API_BASE_URL}/parsers/akkordus/start"
        data = {
            "start_group": start_group,
            "end_group": end_group,
            "retry_failed": retry_failed,
        }
        return self._request(url=url, method='POST', data=data, on_success=on_success, on_failure=on_failure)

    def start_akkordus_parser_sync(self, start_group: int = 0, end_group: int = 999999, retry_failed: bool = False):
        """Запустить парсер Akkordus (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/akkordus/start"
        data = {
            "start_group": start_group,
            "end_group": end_group,
            "retry_failed": retry_failed,
        }
        try:
            response = self._api.session.post(url, json=data, headers=self._get_headers(), timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка запуска парсера Akkordus: {e}")
            return None

    def stop_akkordus_parser(self, on_success=None, on_failure=None):
        """Остановить парсер Akkordus"""
        url = f"{self._api.config.API_BASE_URL}/parsers/akkordus/stop"
        return self._request(url=url, method='POST', on_success=on_success, on_failure=on_failure)

    def stop_akkordus_parser_sync(self):
        """Остановить парсер Akkordus (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/akkordus/stop"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка остановки парсера Akkordus: {e}")
            return None

    def test_akkordus_parser(self, on_success=None, on_failure=None):
        """Тестовый парсинг одной песни Akkordus без сохранения (асинхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/akkordus/test"
        return self._request(url=url, method='POST', data={}, on_success=on_success, on_failure=on_failure)

    def test_akkordus_parser_sync(self):
        """Тестовый парсинг одной песни Akkordus без сохранения (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/akkordus/test"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=45)
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка тестового парсинга Akkordus: {e}")
            return {
                "success": False,
                "error": "CLIENT_NETWORK_ERROR",
                "message": f"Не удалось связаться с сервером API: {e}",
            }

    def reset_akkordus_parser(self, on_success=None, on_failure=None):
        """Сброс состояния и статистики парсера Akkordus"""
        url = f"{self._api.config.API_BASE_URL}/parsers/akkordus/reset"
        return self._request(url=url, method='POST', on_success=on_success, on_failure=on_failure)

    def reset_akkordus_parser_sync(self):
        """Сброс состояния и статистики парсера Akkordus (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/akkordus/reset"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=15)
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка сброса парсера Akkordus: {e}")
            return None

    def get_akkordus_parser_status(self, tail: int = 30, on_success=None, on_failure=None):
        """Получить статус парсера Akkordus"""
        url = f"{self._api.config.API_BASE_URL}/parsers/akkordus/status?tail={tail}"
        return self._request(url=url, method='GET', on_success=on_success, on_failure=on_failure)

    def get_akkordus_parser_status_sync(self, tail: int = 30):
        """Получить статус парсера Akkordus (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/akkordus/status?tail={tail}"
        try:
            response = self._api.session.get(url, headers=self._get_headers(), timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка получения статуса парсера Akkordus: {e}")
            return None

    def get_akkordus_recent_songs(self, limit: int = 20, on_success=None, on_failure=None):
        """Получить последние песни из Akkordus"""
        url = f"{self._api.config.API_BASE_URL}/parsers/akkordus/recent?limit={limit}"
        return self._request(url=url, method='GET', on_success=on_success, on_failure=on_failure)

    # ============ МЕТОДЫ ДЛЯ ПАРСЕРА MUZLAND ============

    def start_muzland_parser(
            self,
            start_group: int = 0,
            end_group: int = 999999,
            retry_failed: bool = False,
            on_success=None,
            on_failure=None,
    ):
        """Запустить парсер Muzland"""
        url = f"{self._api.config.API_BASE_URL}/parsers/muzland/start"
        data = {
            "start_group": start_group,
            "end_group": end_group,
            "retry_failed": retry_failed,
        }
        return self._request(url=url, method='POST', data=data, on_success=on_success, on_failure=on_failure)

    def start_muzland_parser_sync(self, start_group: int = 0, end_group: int = 999999, retry_failed: bool = False):
        """Запустить парсер Muzland (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/muzland/start"
        data = {
            "start_group": start_group,
            "end_group": end_group,
            "retry_failed": retry_failed,
        }
        try:
            response = self._api.session.post(url, json=data, headers=self._get_headers(), timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка запуска парсера Muzland: {e}")
            return None

    def stop_muzland_parser(self, on_success=None, on_failure=None):
        """Остановить парсер Muzland"""
        url = f"{self._api.config.API_BASE_URL}/parsers/muzland/stop"
        return self._request(url=url, method='POST', on_success=on_success, on_failure=on_failure)

    def stop_muzland_parser_sync(self):
        """Остановить парсер Muzland (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/muzland/stop"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка остановки парсера Muzland: {e}")
            return None

    def test_muzland_parser(self, on_success=None, on_failure=None):
        """Тестовый парсинг одной песни Muzland без сохранения (асинхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/muzland/test"
        return self._request(url=url, method='POST', data={}, on_success=on_success, on_failure=on_failure)

    def test_muzland_parser_sync(self):
        """Тестовый парсинг одной песни Muzland без сохранения (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/muzland/test"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=45)
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка тестового парсинга Muzland: {e}")
            return {
                "success": False,
                "error": "CLIENT_NETWORK_ERROR",
                "message": f"Не удалось связаться с сервером API: {e}",
            }

    def reset_muzland_parser(self, on_success=None, on_failure=None):
        """Сброс состояния и статистики парсера Muzland"""
        url = f"{self._api.config.API_BASE_URL}/parsers/muzland/reset"
        return self._request(url=url, method='POST', on_success=on_success, on_failure=on_failure)

    def reset_muzland_parser_sync(self):
        """Сброс состояния и статистики парсера Muzland (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/muzland/reset"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=15)
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка сброса парсера Muzland: {e}")
            return None

    def get_muzland_parser_status(self, tail: int = 30, on_success=None, on_failure=None):
        """Получить статус парсера Muzland"""
        url = f"{self._api.config.API_BASE_URL}/parsers/muzland/status?tail={tail}"
        return self._request(url=url, method='GET', on_success=on_success, on_failure=on_failure)

    def get_muzland_parser_status_sync(self, tail: int = 30):
        """Получить статус парсера Muzland (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/muzland/status?tail={tail}"
        try:
            response = self._api.session.get(url, headers=self._get_headers(), timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка получения статуса парсера Muzland: {e}")
            return None

    def get_muzland_recent_songs(self, limit: int = 20, on_success=None, on_failure=None):
        """Получить последние песни из Muzland"""
        url = f"{self._api.config.API_BASE_URL}/parsers/muzland/recent?limit={limit}"
        return self._request(url=url, method='GET', on_success=on_success, on_failure=on_failure)

    # ============ МЕТОДЫ ДЛЯ ПАРСЕРА CHORDIE ============

    def start_chordie_parser(self, start_letter, end_letter, on_success=None, on_failure=None):
        """Запустить парсер Chordie"""
        url = f"{self._api.config.API_BASE_URL}/parsers/chordie/start"
        data = {"start_letter": start_letter, "end_letter": end_letter}
        return self._request(url=url, method='POST', data=data, on_success=on_success, on_failure=on_failure)

    def start_chordie_parser_sync(self, start_letter, end_letter):
        """Запустить парсер Chordie (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/chordie/start"
        data = {"start_letter": start_letter, "end_letter": end_letter}
        try:
            response = self._api.session.post(url, json=data, headers=self._get_headers(), timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка запуска парсера Chordie: {e}")
            return None

    def stop_chordie_parser(self, on_success=None, on_failure=None):
        """Остановить парсер Chordie"""
        url = f"{self._api.config.API_BASE_URL}/parsers/chordie/stop"
        return self._request(url=url, method='POST', on_success=on_success, on_failure=on_failure)

    def stop_chordie_parser_sync(self):
        """Остановить парсер Chordie (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/chordie/stop"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка остановки парсера Chordie: {e}")
            return None

    def test_chordie_parser(self, start_page=0, end_page=35, on_success=None, on_failure=None):
        """Тестовый парсинг одной случайной песни Chordie без сохранения (асинхронно)"""
        url = (
            f"{self._api.config.API_BASE_URL}/parsers/chordie/test"
            f"?start_page={start_page}&end_page={end_page}"
        )
        return self._request(url=url, method='POST', data={}, on_success=on_success, on_failure=on_failure)

    def test_chordie_parser_sync(self, start_page=0, end_page=35):
        """Тестовый парсинг одной случайной песни Chordie без сохранения (синхронно)"""
        url = (
            f"{self._api.config.API_BASE_URL}/parsers/chordie/test"
            f"?start_page={start_page}&end_page={end_page}"
        )
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=45)
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка тестового парсинга Chordie: {e}")
            return {
                "success": False,
                "error_type": "client_network_error",
                "error": f"Не удалось связаться с сервером API: {e}",
            }

    def reset_chordie_parser(self, on_success=None, on_failure=None):
        """Сброс состояния и статистики парсера Chordie"""
        url = f"{self._api.config.API_BASE_URL}/parsers/chordie/reset"
        return self._request(url=url, method='POST', on_success=on_success, on_failure=on_failure)

    def reset_chordie_parser_sync(self):
        """Сброс состояния и статистики парсера Chordie (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/chordie/reset"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=15)
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка сброса парсера Chordie: {e}")
            return None

    def get_chordie_parser_status(self, on_success=None, on_failure=None):
        """Получить статус парсера Chordie"""
        url = f"{self._api.config.API_BASE_URL}/parsers/chordie/status"
        return self._request(url=url, method='GET', on_success=on_success, on_failure=on_failure)

    def get_chordie_parser_status_sync(self):
        """Получить статус парсера Chordie (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/chordie/status"
        try:
            response = self._api.session.get(url, headers=self._get_headers(), timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка получения статуса парсера Chordie: {e}")
            return None

    def get_chordie_recent_songs(self, limit=10, on_success=None, on_failure=None):
        """Получить последние песни из Chordie"""
        url = f"{self._api.config.API_BASE_URL}/parsers/chordie/recent?limit={limit}"
        return self._request(url=url, method='GET', on_success=on_success, on_failure=on_failure)

    # ============ МЕТОДЫ ДЛЯ ПАРСЕРА FIVELAD ============

    def start_fivelad_parser(
            self,
            start_group: int = 0,
            end_group: int = 999999,
            retry_failed: bool = False,
            on_success=None,
            on_failure=None,
    ):
        """Запустить парсер 5Lad"""
        url = f"{self._api.config.API_BASE_URL}/parsers/fivelad/start"
        data = {
            "start_group": start_group,
            "end_group": end_group,
            "retry_failed": retry_failed,
        }
        return self._request(url=url, method='POST', data=data, on_success=on_success, on_failure=on_failure)

    def start_fivelad_parser_sync(self, start_group: int = 0, end_group: int = 999999, retry_failed: bool = False):
        """Запустить парсер 5Lad (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/fivelad/start"
        data = {
            "start_group": start_group,
            "end_group": end_group,
            "retry_failed": retry_failed,
        }
        try:
            response = self._api.session.post(url, json=data, headers=self._get_headers(), timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка запуска парсера 5Lad: {e}")
            return None

    def stop_fivelad_parser(self, on_success=None, on_failure=None):
        """Остановить парсер 5Lad"""
        url = f"{self._api.config.API_BASE_URL}/parsers/fivelad/stop"
        return self._request(url=url, method='POST', on_success=on_success, on_failure=on_failure)

    def stop_fivelad_parser_sync(self):
        """Остановить парсер 5Lad (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/fivelad/stop"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка остановки парсера 5Lad: {e}")
            return None

    def test_fivelad_parser(self, on_success=None, on_failure=None):
        """Тестовый парсинг одной песни 5Lad без сохранения (асинхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/fivelad/test"
        return self._request(url=url, method='POST', data={}, on_success=on_success, on_failure=on_failure)

    def test_fivelad_parser_sync(self):
        """Тестовый парсинг одной песни 5Lad без сохранения (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/fivelad/test"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=45)
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка тестового парсинга 5Lad: {e}")
            return {
                "success": False,
                "error": "CLIENT_NETWORK_ERROR",
                "message": f"Не удалось связаться с сервером API: {e}",
            }

    def reset_fivelad_parser(self, on_success=None, on_failure=None):
        """Сброс состояния и статистики парсера 5Lad"""
        url = f"{self._api.config.API_BASE_URL}/parsers/fivelad/reset"
        return self._request(url=url, method='POST', on_success=on_success, on_failure=on_failure)

    def reset_fivelad_parser_sync(self):
        """Сброс состояния и статистики парсера 5Lad (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/fivelad/reset"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=15)
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка сброса парсера 5Lad: {e}")
            return None

    def get_fivelad_parser_status(self, tail: int = 30, on_success=None, on_failure=None):
        """Получить статус парсера 5Lad"""
        url = f"{self._api.config.API_BASE_URL}/parsers/fivelad/status?tail={tail}"
        return self._request(url=url, method='GET', on_success=on_success, on_failure=on_failure)

    def get_fivelad_parser_status_sync(self, tail: int = 30):
        """Получить статус парсера 5Lad (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/fivelad/status?tail={tail}"
        try:
            response = self._api.session.get(url, headers=self._get_headers(), timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка получения статуса парсера 5Lad: {e}")
            return None

    def get_fivelad_recent_songs(self, limit: int = 20, on_success=None, on_failure=None):
        """Получить последние песни из 5Lad"""
        url = f"{self._api.config.API_BASE_URL}/parsers/fivelad/recent?limit={limit}"
        return self._request(url=url, method='GET', on_success=on_success, on_failure=on_failure)

    # ============ МЕТОДЫ ДЛЯ ПАРСЕРА AKKORDOV (AKKORDOV.NET) ============

    def start_akkordov_parser(self, start_letter, end_letter, on_success=None, on_failure=None):
        """Запустить парсер Akkordov.Net"""
        url = f"{self._api.config.API_BASE_URL}/parsers/akkordov/start"
        data = {"start_letter": start_letter, "end_letter": end_letter}
        return self._request(url=url, method='POST', data=data, on_success=on_success, on_failure=on_failure)

    def start_akkordov_parser_sync(self, start_letter, end_letter):
        """Запустить парсер Akkordov.Net (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/akkordov/start"
        data = {"start_letter": start_letter, "end_letter": end_letter}
        try:
            response = self._api.session.post(url, json=data, headers=self._get_headers(), timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка запуска парсера Akkordov: {e}")
            return None

    def stop_akkordov_parser(self, on_success=None, on_failure=None):
        """Остановить парсер Akkordov.Net"""
        url = f"{self._api.config.API_BASE_URL}/parsers/akkordov/stop"
        return self._request(url=url, method='POST', on_success=on_success, on_failure=on_failure)

    def stop_akkordov_parser_sync(self):
        """Остановить парсер Akkordov.Net (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/akkordov/stop"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка остановки парсера Akkordov: {e}")
            return None

    def test_akkordov_parser(self, start_page=0, end_page=55, on_success=None, on_failure=None):
        """Тестовый парсинг одной случайной песни Akkordov.Net без сохранения (асинхронно)"""
        url = (
            f"{self._api.config.API_BASE_URL}/parsers/akkordov/test"
            f"?start_page={start_page}&end_page={end_page}"
        )
        return self._request(url=url, method='POST', data={}, on_success=on_success, on_failure=on_failure)

    def test_akkordov_parser_sync(self, start_page=0, end_page=55):
        """Тестовый парсинг одной случайной песни Akkordov.Net без сохранения (синхронно)"""
        url = (
            f"{self._api.config.API_BASE_URL}/parsers/akkordov/test"
            f"?start_page={start_page}&end_page={end_page}"
        )
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=45)
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка тестового парсинга Akkordov: {e}")
            return {
                "success": False,
                "error_type": "client_network_error",
                "error": f"Не удалось связаться с сервером API: {e}",
            }

    def reset_akkordov_parser(self, on_success=None, on_failure=None):
        """Сброс состояния и статистики парсера Akkordov.Net"""
        url = f"{self._api.config.API_BASE_URL}/parsers/akkordov/reset"
        return self._request(url=url, method='POST', on_success=on_success, on_failure=on_failure)

    def reset_akkordov_parser_sync(self):
        """Сброс состояния и статистики парсера Akkordov.Net (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/akkordov/reset"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=15)
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка сброса парсера Akkordov: {e}")
            return None

    def get_akkordov_parser_status(self, on_success=None, on_failure=None):
        """Получить статус парсера Akkordov.Net"""
        url = f"{self._api.config.API_BASE_URL}/parsers/akkordov/status"
        return self._request(url=url, method='GET', on_success=on_success, on_failure=on_failure)

    def get_akkordov_parser_status_sync(self):
        """Получить статус парсера Akkordov.Net (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/akkordov/status"
        try:
            response = self._api.session.get(url, headers=self._get_headers(), timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка получения статуса парсера Akkordov: {e}")
            return None

    def get_akkordov_recent_songs(self, limit=10, on_success=None, on_failure=None):
        """Получить последние песни из Akkordov.Net"""
        url = f"{self._api.config.API_BASE_URL}/parsers/akkordov/recent?limit={limit}"
        return self._request(url=url, method='GET', on_success=on_success, on_failure=on_failure)


    # ============ МЕТОДЫ ДЛЯ ПАРСЕРА DOMHVE ============

    def start_domhve_parser(
            self,
            start_group: int = 0,
            end_group: int = 999999,
            retry_failed: bool = False,
            on_success=None,
            on_failure=None,
    ):
        """Запустить парсер Domhve"""
        url = f"{self._api.config.API_BASE_URL}/parsers/domhve/start"
        data = {
            "start_group": start_group,
            "end_group": end_group,
            "retry_failed": retry_failed,
        }
        return self._request(url=url, method='POST', data=data, on_success=on_success, on_failure=on_failure)

    def start_domhve_parser_sync(self, start_group: int = 0, end_group: int = 999999, retry_failed: bool = False):
        """Запустить парсер Domhve (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/domhve/start"
        data = {
            "start_group": start_group,
            "end_group": end_group,
            "retry_failed": retry_failed,
        }
        try:
            response = self._api.session.post(url, json=data, headers=self._get_headers(), timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка запуска парсера Domhve: {e}")
            return None

    def stop_domhve_parser(self, on_success=None, on_failure=None):
        """Остановить парсер Domhve"""
        url = f"{self._api.config.API_BASE_URL}/parsers/domhve/stop"
        return self._request(url=url, method='POST', on_success=on_success, on_failure=on_failure)

    def stop_domhve_parser_sync(self):
        """Остановить парсер Domhve (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/domhve/stop"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка остановки парсера Domhve: {e}")
            return None

    def test_domhve_parser(self, on_success=None, on_failure=None):
        """Тестовый парсинг одной песни Domhve без сохранения (асинхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/domhve/test"
        return self._request(url=url, method='POST', data={}, on_success=on_success, on_failure=on_failure)

    def test_domhve_parser_sync(self):
        """Тестовый парсинг одной песни Domhve без сохранения (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/domhve/test"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=45)
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка тестового парсинга Domhve: {e}")
            return {
                "success": False,
                "error": "CLIENT_NETWORK_ERROR",
                "message": f"Не удалось связаться с сервером API: {e}",
            }

    def reset_domhve_parser(self, on_success=None, on_failure=None):
        """Сброс состояния и статистики парсера Domhve"""
        url = f"{self._api.config.API_BASE_URL}/parsers/domhve/reset"
        return self._request(url=url, method='POST', on_success=on_success, on_failure=on_failure)

    def reset_domhve_parser_sync(self):
        """Сброс состояния и статистики парсера Domhve (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/domhve/reset"
        try:
            response = self._api.session.post(url, headers=self._get_headers(), timeout=15)
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка сброса парсера Domhve: {e}")
            return None

    def get_domhve_parser_status(self, tail: int = 30, on_success=None, on_failure=None):
        """Получить статус парсера Domhve"""
        url = f"{self._api.config.API_BASE_URL}/parsers/domhve/status?tail={tail}"
        return self._request(url=url, method='GET', on_success=on_success, on_failure=on_failure)

    def get_domhve_parser_status_sync(self, tail: int = 30):
        """Получить статус парсера Domhve (синхронно)"""
        url = f"{self._api.config.API_BASE_URL}/parsers/domhve/status?tail={tail}"
        try:
            response = self._api.session.get(url, headers=self._get_headers(), timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            Logger.error(f"Ошибка получения статуса парсера Domhve: {e}")
            return None

    def get_domhve_recent_songs(self, limit: int = 20, on_success=None, on_failure=None):
        """Получить последние песни из Domhve"""
        url = f"{self._api.config.API_BASE_URL}/parsers/domhve/recent?limit={limit}"
        return self._request(url=url, method='GET', on_success=on_success, on_failure=on_failure)




# Создаем экземпляр клиента парсеров
parser_client = ParserClient()