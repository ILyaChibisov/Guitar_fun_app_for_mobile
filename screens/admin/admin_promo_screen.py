# screens/admin/admin_promo_screen.py
"""
Экран управления промокодами (только админ) в едином студийном рэковом стиле GuitarFans.
Без вертикальной прокрутки: счётчик сверху, консоль создания по центру, список промокодов снизу.
"""
import threading
from io import BytesIO

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.widget import Widget
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel

from admin_promo_utils.admin_promo_widget import (
    StudioAdminPromoCreateRack,
    StudioAdminPromoHeaderRack,
    StudioAdminPromoListSection,
    StudioAdminPromoModal,
    get_admin_promo_palette,
)
from api.client import api
from config.logger_config import screen_logger
from screens.base_screen import BaseScreen
from state.settings_state import settings_state
from utils.notifications import notify

logger = screen_logger("AdminPromo")

try:
    from data import load_asset_as_bytes
    HAS_ASSETS = True
except ImportError:
    HAS_ASSETS = False

    def load_asset_as_bytes(name):
        return None


class AdminPromoScreen(BaseScreen):
    """Экран управления промокодами без прокрутки с формой создания прямо на экране."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = "admin_promo"
        self._promos = []
        self._loading = False
        self._active_modal = None
        self.bg_color_inst = None
        self.bg_rect = None
        self.bg_texture = None

        self.load_background()
        self.init_ui()
        settings_state.add_theme_listener(self._on_theme_changed)

        logger.info("AdminPromoScreen создан")

    # ============ ФОН И ТЕМЫ ============

    def load_background(self):
        with self.canvas.before:
            self.bg_color_inst = Color(0, 0, 0, 0)
            self.bg_rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_bg, size=self._update_bg)

        try:
            if HAS_ASSETS:
                for name in ("background_jpg", "background", "bg", "BACKGROUND_JPG"):
                    data = load_asset_as_bytes(name)
                    if data:
                        self.bg_texture = CoreImage(BytesIO(data), ext="jpg").texture
                        break
        except Exception as e:
            logger.error(f"Ошибка загрузки фона: {e}")

        self.update_screen_background()

    def _update_bg(self, *args):
        if self.bg_rect:
            self.bg_rect.pos = self.pos
            self.bg_rect.size = self.size

    def update_screen_background(self):
        if not self.bg_color_inst or not self.bg_rect:
            return
        theme_id = settings_state.theme
        if theme_id == "green":
            if self.bg_texture:
                self.bg_rect.texture = self.bg_texture
                self.bg_color_inst.rgba = (1, 1, 1, 1)
            else:
                self.bg_rect.texture = None
                self.bg_color_inst.rgba = (0.10, 0.30, 0.20, 1)
        elif theme_id == "dark":
            self.bg_rect.texture = None
            self.bg_color_inst.rgba = (0.07, 0.07, 0.07, 1)
        else:
            self.bg_rect.texture = None
            self.bg_color_inst.rgba = (0.969, 0.976, 0.969, 1)

    def _on_theme_changed(self, theme_id):
        self.update_screen_background()
        if hasattr(self, "header_bar"):
            self.header_bar.update_theme_colors()
        if hasattr(self, "create_rack"):
            self.create_rack.update_theme_colors()
        if hasattr(self, "list_section"):
            self.list_section.update_theme_colors()

    # ============ UI (БЕЗ ПРОКРУТКИ) ============

    def init_ui(self):
        content = MDBoxLayout(
            orientation="vertical",
            spacing=dp(8),
            size_hint=(1, 1),
        )

        # 1. Верхняя рэковая панель сводной статистики
        self.header_bar = StudioAdminPromoHeaderRack(on_refresh=self.load_promocodes)
        content.add_widget(self.header_bar)

        # 2. Рэковая панель создания нового промокода прямо на экране
        self.create_rack = StudioAdminPromoCreateRack(on_create=self._on_create_submit)
        content.add_widget(self.create_rack)

        content.add_widget(Widget(size_hint_y=None, height=dp(4)))

        # 3. Блок действующих промокодов сразу под формой создания
        self.list_section = StudioAdminPromoListSection(
            on_delete=self._confirm_delete,
            on_toggle_block=self._toggle_block_promo,
            on_extend=self._open_extend_modal,
        )
        content.add_widget(self.list_section)

        # Распорный блок снизу, чтобы всё содержимое группировалось сверху
        content.add_widget(Widget(size_hint_y=1))

        self.build_ui(content_widget=content, use_scroll=False)

    def _on_loaded(self, result: dict):
        self._loading = False

        if not isinstance(result, dict):
            self.header_bar.set_text("Ошибка загрузки")
            self.list_section.set_placeholder("Не удалось загрузить промокоды")
            return

        items = result.get("promocodes", []) or []
        stats = result.get("stats") or {}
        active_cnt = stats.get("active_codes",
                               sum(1 for p in items if p.get("is_active", True) and not p.get("expired")))
        total_act = stats.get("total_activations", sum(int(p.get("used_count", 0) or 0) for p in items))
        blocked_cnt = stats.get("blocked_codes", sum(1 for p in items if not p.get("is_active", True)))

        self._promos = items
        self.header_bar.set_text(f"Активно: {active_cnt}  •  Активаций: {total_act}  •  Блок: {blocked_cnt}")
        self.list_section.set_promos(items)

    def _toggle_block_promo(self, promo: dict):
        pid = promo.get("id")
        code = promo.get("code", "—")
        if not pid:
            return

        def _on_success(res):
            msg = res.get("message") if isinstance(res, dict) else f"Статус {code} обновлён"
            notify.success(msg)
            self.load_promocodes()

        def _on_failure(req, err):
            notify.error(str(err))

        api.toggle_block_promo(pid, on_success=_on_success, on_failure=_on_failure)

    def _open_extend_modal(self, promo: dict):
        self._close_modal()
        code = promo.get("code", "—")
        pid = promo.get("id")
        pal = get_admin_promo_palette(settings_state.theme)

        from admin_promo_utils.admin_promo_widget import _PromoInputWell

        days_input = _PromoInputWell(
            icon_name="clock-plus-outline",
            hint_text="На сколько дней продлить (напр. 30)",
            input_filter="int",
        )
        days_input.text = "30"

        hint_lbl = MDLabel(
            text=f"Продлить срок действия «{code}»:",
            font_size=sp(13),
            halign="center",
            valign="middle",
            size_hint=(1, None),
            height=dp(26),
            theme_text_color="Custom",
            text_color=pal["text_secondary"],
        )

        def _do_extend(modal):
            raw = (days_input.text or "").strip()
            if not raw.isdigit() or int(raw) <= 0:
                modal.show_status("Введите корректное число дней (> 0)", is_error=True)
                return
            extra = int(raw)
            modal.confirm_btn.disabled = True
            modal.confirm_btn.text = "Продление…"

            def _on_success(res):
                modal.dismiss()
                self._active_modal = None
                msg = res.get("message") if isinstance(res, dict) else f"Срок {code} продлён на +{extra} дн."
                notify.success(msg)
                self.load_promocodes()

            def _on_failure(req, err):
                modal.confirm_btn.disabled = False
                modal.confirm_btn.text = "Продлить"
                modal.show_status(str(err), is_error=True)

            api.extend_promo(pid, extra_days=extra, on_success=_on_success, on_failure=_on_failure)

        self._active_modal = StudioAdminPromoModal(
            title_text="Продлить промокод",
            icon_name="clock-plus-outline",
            body_widgets=[hint_lbl, days_input],
            confirm_text="Продлить",
            is_danger=False,
            on_confirm=_do_extend,
        )
        self._active_modal.open()

    # ============ ЗАГРУЗКА ============

    def load_promocodes(self):
        if self._loading:
            return
        self._loading = True
        self.header_bar.set_text("Загрузка…")
        self.list_section.set_placeholder("Загрузка…")

        def worker():
            result = api.list_promocodes_sync(limit=200, offset=0)
            Clock.schedule_once(lambda dt: self._on_loaded(result), 0)

        threading.Thread(target=worker, daemon=True).start()


    # ============ СОЗДАНИЕ ПРОМОКОДА ============

    def _on_create_submit(self, rack, code, days, maxu, vdays):
        rack.create_btn.disabled = True
        rack.create_btn.text = "Создание…"

        def _on_success(res):
            rack.create_btn.disabled = False
            rack.create_btn.text = "Создать промокод"
            rack.clear_fields()
            rack.show_status(res.get("message", "Промокод создан"), is_error=False, auto_clear_after=2.5)
            self.load_promocodes()

        def _on_failure(req, err):
            rack.create_btn.disabled = False
            rack.create_btn.text = "Создать промокод"
            rack.show_status(str(err), is_error=True, auto_clear_after=3.5)

        api.create_promo(
            code=code,
            days_to_add=days,
            max_uses=maxu,
            valid_days=vdays,
            on_success=_on_success,
            on_failure=_on_failure,
        )

    # ============ МОДАЛКА УДАЛЕНИЯ ============

    def _close_modal(self):
        if self._active_modal:
            self._active_modal.dismiss()
            self._active_modal = None

    def _confirm_delete(self, promo: dict):
        self._close_modal()
        code = promo.get("code", "—")
        pid = promo.get("id")
        pal = get_admin_promo_palette(settings_state.theme)

        desc = MDLabel(
            text=f"Удалить промокод «{code}»?\nЭто действие нельзя отменить.",
            font_size=sp(13.5),
            halign="center",
            valign="middle",
            size_hint=(1, None),
            height=dp(48),
            theme_text_color="Custom",
            text_color=pal["text_secondary"],
        )

        def _do_delete(modal):
            modal.confirm_btn.disabled = True
            modal.confirm_btn.text = "Удаление…"

            def _on_success(res):
                modal.dismiss()
                self._active_modal = None
                notify.success(f"Промокод {code} удалён")
                self.load_promocodes()

            def _on_failure(req, err):
                modal.confirm_btn.disabled = False
                modal.confirm_btn.text = "Удалить"
                modal.show_status(str(err), is_error=True)

            api.delete_promo(pid, on_success=_on_success, on_failure=_on_failure)

        self._active_modal = StudioAdminPromoModal(
            title_text="Удалить промокод?",
            icon_name="trash-can-outline",
            body_widgets=[desc],
            confirm_text="Удалить",
            is_danger=True,
            on_confirm=_do_delete,
        )
        self._active_modal.open()

    # ============ ЖИЗНЕННЫЙ ЦИКЛ ============

    def on_enter(self):
        super().on_enter()
        self.update_screen_background()
        if not api.is_admin():
            notify.error("Доступ только для администратора")
            if self.manager and self.manager.has_screen("home"):
                self.manager.current = "home"
            return
        self.load_promocodes()

    def on_leave(self):
        self._close_modal()
        super().on_leave()

    def go_back(self, instance=None):
        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.clear_custom_back_callback()
        if self.manager and self.manager.has_screen("admin"):
            self.manager.current = "admin"
