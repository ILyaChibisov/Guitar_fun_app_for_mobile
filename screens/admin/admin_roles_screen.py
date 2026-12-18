# screens/admin/admin_roles_screen.py
"""
Экран управления правами администраторов (только админ).
Заготовка UI с локальным списком для последующей синхронизации с сервером.
"""
from datetime import datetime
from io import BytesIO

from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.widget import Widget
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel

from admin_promo_utils.admin_promo_widget import get_admin_promo_palette
from admin_roles_utils.admin_roles_widget import (
    StudioAdminAssignRoleRack,
    StudioAdminRoleModal,
    StudioAdminRolesHeaderRack,
    StudioAdminUsersListSection,
)
from api.client import api
from config.logger_config import screen_logger
from screens.base_screen import BaseScreen
from state.settings_state import settings_state
from utils.notifications import notify

logger = screen_logger("AdminRoles")

try:
    from data import load_asset_as_bytes
    HAS_ASSETS = True
except ImportError:
    HAS_ASSETS = False

    def load_asset_as_bytes(name):
        return None


class AdminRolesScreen(BaseScreen):
    """Экран назначения и снятия прав администратора по Email."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = "admin_roles"
        self._admins = []
        self._active_modal = None
        self.bg_color_inst = None
        self.bg_rect = None
        self.bg_texture = None

        self.load_background()
        self.init_ui()
        settings_state.add_theme_listener(self._on_theme_changed)

        logger.info("AdminRolesScreen создан")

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
        if hasattr(self, "assign_rack"):
            self.assign_rack.update_theme_colors()
        if hasattr(self, "list_section"):
            self.list_section.update_theme_colors()

    # ============ UI ============

    def init_ui(self):
        content = MDBoxLayout(
            orientation="vertical",
            spacing=dp(8),
            size_hint=(1, 1),
        )

        # 1. Верхняя рэковая панель сводки
        self.header_bar = StudioAdminRolesHeaderRack(on_refresh=self.load_admins)
        content.add_widget(self.header_bar)

        # 2. Консоль назначения администратора по Email
        self.assign_rack = StudioAdminAssignRoleRack(on_assign=self._on_assign_submit)
        content.add_widget(self.assign_rack)

        content.add_widget(Widget(size_hint_y=None, height=dp(4)))

        # 3. Блок действующих администраторов с каруселью и пагинацией
        self.list_section = StudioAdminUsersListSection(on_revoke=self._confirm_revoke)
        content.add_widget(self.list_section)

        content.add_widget(Widget(size_hint_y=1))
        self.build_ui(content_widget=content, use_scroll=False)

    # ============ ЗАГРУЗКА (ЗАГОТОВКА ДО ПОДКЛЮЧЕНИЯ СЕРВЕРА) ============

    def load_admins(self):
        if not self._admins:
            cur_user = getattr(api, "user", None) or {}
            if cur_user.get("email"):
                self._admins = [
                    {
                        "id": cur_user.get("id", 1),
                        "username": cur_user.get("username", "admin"),
                        "email": cur_user.get("email"),
                        "last_login": datetime.utcnow().isoformat(),
                    }
                ]
        self._refresh_list_ui()

    def _refresh_list_ui(self):
        self.header_bar.set_text(f"Действующих администраторов: {len(self._admins)}")
        self.list_section.set_admins(self._admins)

    # ============ НАЗНАЧЕНИЕ / СНЯТИЕ ПРАВ (ЗАГОТОВКА) ============

    def _on_assign_submit(self, rack, email: str):
        if any((a.get("email") or "").lower() == email for a in self._admins):
            rack.show_status("Пользователь уже является администратором", is_error=True)
            return

        new_admin = {
            "id": len(self._admins) + 100,
            "username": email.split("@")[0],
            "email": email,
            "last_login": datetime.utcnow().isoformat(),
        }
        self._admins.append(new_admin)
        rack.clear_fields()
        rack.show_status(f"Права выданы: {email}", is_error=False, auto_clear_after=2.5)
        self._refresh_list_ui()

    def _close_modal(self):
        if self._active_modal:
            self._active_modal.dismiss()
            self._active_modal = None

    def _confirm_revoke(self, admin_user: dict):
        self._close_modal()
        email = admin_user.get("email", "—")
        cur_user = getattr(api, "user", None) or {}
        if cur_user.get("email") and cur_user.get("email").lower() == email.lower():
            notify.error("Нельзя снять права администратора с самого себя")
            return

        pal = get_admin_promo_palette(settings_state.theme)
        desc = MDLabel(
            text=f"Снять права администратора с\n«{email}»?",
            font_size=sp(13.5),
            halign="center",
            valign="middle",
            size_hint=(1, None),
            height=dp(48),
            theme_text_color="Custom",
            text_color=pal["text_secondary"],
        )

        def _do_revoke(modal):
            self._admins = [a for a in self._admins if (a.get("email") or "").lower() != email.lower()]
            modal.dismiss()
            self._active_modal = None
            notify.success(f"Права администратора сняты: {email}")
            self._refresh_list_ui()

        self._active_modal = StudioAdminRoleModal(
            title_text="Снять права админа?",
            icon_name="account-remove-outline",
            body_widgets=[desc],
            confirm_text="Снять права",
            is_danger=True,
            on_confirm=_do_revoke,
        )
        self._active_modal.open()

    # ============ ЖИЗНЕННЫЙ ЦИКЛ И НАВИГАЦИЯ ============

    def on_enter(self):
        super().on_enter()
        self.update_screen_background()
        if not api.is_admin():
            notify.error("Доступ только для администратора")
            if self.manager and self.manager.has_screen("home"):
                self.manager.current = "home"
            return
        self.load_admins()

    def on_leave(self):
        self._close_modal()
        super().on_leave()

    def go_back(self, instance=None):
        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.clear_custom_back_callback()
        if self.manager and self.manager.has_screen("admin"):
            self.manager.current = "admin"