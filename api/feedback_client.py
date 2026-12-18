# api/feedback_client.py
"""
Асинхронный клиент чата поддержки (пользователь <-> администратор).
Работает в фоновых потоках с безопасным возвратом в главный поток Kivy через Clock.
"""
import threading
import requests
from kivy.clock import Clock

from api.client import api
from config.logger_config import app_logger

logger = app_logger



class FeedbackClient:
    def _base_url(self) -> str:
        return f"{api.config.API_BASE_URL}/feedback"

    def _timeout(self) -> float:
        return getattr(api.config, "CONNECTION_TIMEOUT", 10.0)

    def _headers(self) -> dict:
        return api._get_headers(include_auth=True)

    # ============ ПОЛЬЗОВАТЕЛЬ ============

    def get_messages(self, mark_read: bool = True, on_success=None, on_failure=None):
        def worker():
            try:
                resp = api.session.get(
                    f"{self._base_url()}/messages",
                    params={"mark_read": str(mark_read).lower()},
                    headers=self._headers(),
                    timeout=self._timeout(),
                )
                resp.raise_for_status()
                data = resp.json()
                if on_success:
                    Clock.schedule_once(lambda dt, d=data: on_success(d), 0)
            except Exception as e:
                if on_failure:
                    Clock.schedule_once(lambda dt, err=str(e): on_failure(err), 0)

        threading.Thread(target=worker, daemon=True).start()

    def send_message(self, text: str, on_success=None, on_failure=None):
        def worker():
            try:
                resp = api.session.post(
                    f"{self._base_url()}/send",
                    json={"text": text},
                    headers=self._headers(),
                    timeout=self._timeout(),
                )
                resp.raise_for_status()
                data = resp.json()
                if on_success:
                    Clock.schedule_once(lambda dt, d=data: on_success(d), 0)
            except requests.exceptions.HTTPError as e:
                err = "Ошибка отправки сообщения"
                try:
                    err = e.response.json().get("detail", err)
                except Exception:
                    pass
                if on_failure:
                    Clock.schedule_once(lambda dt, m=err: on_failure(m), 0)
            except Exception as e:
                if on_failure:
                    Clock.schedule_once(lambda dt, err=str(e): on_failure(err), 0)

        threading.Thread(target=worker, daemon=True).start()

    # ============ АДМИНИСТРАТОР ============

    def get_admin_dialogs(self, on_success=None, on_failure=None):
        def worker():
            try:
                resp = api.session.get(
                    f"{self._base_url()}/admin/dialogs",
                    headers=self._headers(),
                    timeout=self._timeout(),
                )
                resp.raise_for_status()
                data = resp.json()
                if on_success:
                    Clock.schedule_once(lambda dt, d=data: on_success(d), 0)
            except Exception as e:
                if on_failure:
                    Clock.schedule_once(lambda dt, err=str(e): on_failure(err), 0)

        threading.Thread(target=worker, daemon=True).start()

    def reply_to_user(self, user_id: int, text: str, on_success=None, on_failure=None):
        def worker():
            try:
                resp = api.session.post(
                    f"{self._base_url()}/admin/reply",
                    json={"user_id": int(user_id), "text": text},
                    headers=self._headers(),
                    timeout=self._timeout(),
                )
                resp.raise_for_status()
                data = resp.json()
                if on_success:
                    Clock.schedule_once(lambda dt, d=data: on_success(d), 0)
            except requests.exceptions.HTTPError as e:
                err = "Ошибка отправки ответа"
                try:
                    err = e.response.json().get("detail", err)
                except Exception:
                    pass
                if on_failure:
                    Clock.schedule_once(lambda dt, m=err: on_failure(m), 0)
            except Exception as e:
                if on_failure:
                    Clock.schedule_once(lambda dt, err=str(e): on_failure(err), 0)

        threading.Thread(target=worker, daemon=True).start()

    def mark_dialog_read(self, user_id: int, on_success=None):
        def worker():
            try:
                resp = api.session.post(
                    f"{self._base_url()}/admin/read/{int(user_id)}",
                    headers=self._headers(),
                    timeout=self._timeout(),
                )
                resp.raise_for_status()
                if on_success:
                    Clock.schedule_once(lambda dt: on_success(), 0)
            except Exception:
                pass

        threading.Thread(target=worker, daemon=True).start()


feedback_client = FeedbackClient()
