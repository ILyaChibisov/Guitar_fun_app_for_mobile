# screens/profile_screen.py
"""
Экран профиля пользователя в единой студийной рэковой консоли GuitarFans.
Адаптирован под Windows и Android (размер рамки как в HelpScreen).
"""

import logging
from datetime import datetime
from io import BytesIO

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.widget import Widget
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDIcon, MDLabel

from api.client import api
from config.layout_config import layout_config
from profile_utils.profile_widget import (
    StudioProfileHardwareButton,
    StudioProfileInfoRow,
    StudioProfileInputWell,
    StudioProfileModal,
    StudioProfileRackBox,
    get_profile_palette,
)
from screens.base_screen import BaseScreen
from state.settings_state import settings_state
from state.subscription_state import subscription_state

try:
    from data import load_asset_as_bytes
    HAS_BG_ASSETS = True
except ImportError:
    HAS_BG_ASSETS = False

    def load_asset_as_bytes(name):
        return None


logger = logging.getLogger(__name__)


def _fmt_date(iso_str, with_time=False, default="—"):
    if not iso_str:
        return default
    try:
        clean = str(iso_str).replace("Z", "+00:00")
        dt = datetime.fromisoformat(clean)
        return dt.strftime("%d.%m.%Y %H:%M" if with_time else "%d.%m.%Y")
    except Exception:
        s = str(iso_str)
        return s[:10] if len(s) >= 10 else s


class ProfileScreen(BaseScreen):
    """Единая студийная панель профиля пользователя на всю рабочую область."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.summary = None
        self._is_loading_profile = False
        self._active_modal = None
        self.bg_color_inst = None
        self.bg_rect = None
        self.bg_texture = None

        self._load_background()
        self._build_screen()

        settings_state.add_avatar_listener(self._on_settings_avatar_changed)
        settings_state.add_theme_listener(self._on_settings_theme_changed)

    # ==========================================================
    # ФОН И ТЕМЫ
    # ==========================================================
    def _load_background(self):
        with self.canvas.before:
            self.bg_color_inst = Color(0, 0, 0, 0)
            self.bg_rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_bg, size=self._update_bg)

        try:
            if HAS_BG_ASSETS:
                for name in ("background_jpg", "background", "bg", "BACKGROUND_JPG"):
                    bg_data = load_asset_as_bytes(name)
                    if bg_data:
                        self.bg_texture = CoreImage(BytesIO(bg_data), ext="jpg").texture
                        break
        except Exception as e:
            logger.error(f"Ошибка загрузки фона ProfileScreen: {e}")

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

    def _on_settings_avatar_changed(self, avatar_name):
        self._refresh_avatar_texture()

    def _on_settings_theme_changed(self, theme_id):
        self._apply_theme_colors()
        self._refresh_avatar_texture()

    def _refresh_avatar_texture(self):
        from screens.settings_screen import get_available_avatars, load_avatar_texture

        avatar_id = settings_state.avatar
        if not avatar_id:
            avail = get_available_avatars()
            avatar_id = avail[0] if avail else None

        tex = load_avatar_texture(avatar_id, theme_id=settings_state.theme)
        if tex:
            self.avatar_img.texture = tex

    # ==========================================================
    # СБОРКА ИНТЕРФЕЙСА (НА ВСЮ ВЫСОТУ КАК HELPSCREEN)
    # ==========================================================
    def _build_screen(self):
        top_offset = layout_config.get_top_padding()
        bot_offset = layout_config.get_bottom_nav_total_height()
        raw_pad = layout_config.get_content_padding()
        side_pad = raw_pad[0] if isinstance(raw_pad, (list, tuple)) else raw_pad

        root_box = MDBoxLayout(
            orientation="vertical",
            size_hint=(1, 1),
            spacing=0,
            padding=[side_pad, top_offset + dp(8), side_pad, bot_offset + dp(10)],
        )

        self.console = StudioProfileRackBox(preset="FULL", size_hint=(1, 1))
        self.console.spacing = dp(8)

        # --- СЕКЦИЯ 1: АВАТАР ПО ЦЕНТРУ + КОРОНА В ПРАВОМ ВЕРХНЕМ УГЛУ + НИК ---
        self.avatar_block = MDBoxLayout(
            orientation="vertical",
            size_hint=(1, None),
            adaptive_height=True,
            spacing=dp(6),
            padding=[dp(4), dp(4), dp(4), 0],
        )

        self.header_area = FloatLayout(size_hint=(1, None), height=dp(76))

        self.avatar_frame = AnchorLayout(
            anchor_x="center",
            anchor_y="center",
            size_hint=(1, 1),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
        )
        self.avatar_img = Image(
            size_hint=(None, None),
            size=(dp(74), dp(74)),
            allow_stretch=True,
            keep_ratio=True,
        )
        self.avatar_frame.add_widget(self.avatar_img)
        self.header_area.add_widget(self.avatar_frame)

        # Иконка статуса в правом верхнем углу с аккуратным отступом от рамки
        self.status_icon = MDIcon(
            icon="account-outline",
            font_size=sp(18),
            adaptive_size=True,
            pos_hint={"right": 0.98, "top": 0.96},
            theme_text_color="Custom",
        )
        self.header_area.add_widget(self.status_icon)

        self.avatar_block.add_widget(self.header_area)

        self.username_lbl = MDLabel(
            text="Загрузка...",
            font_size=sp(17.5),
            bold=True,
            max_lines=1,
            halign="center",
            valign="middle",
            size_hint=(1, None),
            height=dp(24),
            shorten=True,
            shorten_from="right",
            theme_text_color="Custom",
        )
        self.avatar_block.add_widget(self.username_lbl)
        self.console.add_widget(self.avatar_block)

        # Небольшой отступ перед строками данных
        self.console.add_widget(Widget(size_hint_y=None, height=dp(6)))

        # --- СЕКЦИЯ 2: 3 ЧИСТЫЕ СТРОКИ ДАННЫХ ---
        self.info_rows_box = MDBoxLayout(
            orientation="vertical",
            size_hint=(1, None),
            adaptive_height=True,
            spacing=dp(4),
            padding=[dp(4), 0, dp(4), 0],
        )
        self.email_row = StudioProfileInfoRow(
            icon_name="email-outline",
            text="—",
            height=dp(26),
        )
        self.reg_row = StudioProfileInfoRow(
            icon_name="calendar-check-outline",
            text="Зарегистрирован(а): —",
            height=dp(26),
        )
        self.exp_row = StudioProfileInfoRow(
            icon_name="crown-outline",
            text="Статус: —",
            bold=True,
            is_accent=True,
            height=dp(26),
        )

        for item in (self.email_row, self.reg_row, self.exp_row):
            self.info_rows_box.add_widget(item)

        self.console.add_widget(self.info_rows_box)

        # Гибкая распорка: прижимает блок кнопок к низу рамки на любом экране
        self.console.add_widget(Widget(size_hint_y=1))

        # --- СЕКЦИЯ 3: КНОПКА ПРОДЛЕНИЯ ПОДПИСКИ ---
        self.sub_action_btn = StudioProfileHardwareButton(
            text="Продлить подписку",
            icon_name="crown-outline",
            variant="accent",
            align="left",
            show_arrow=True,
            height=dp(46),
            on_release=self._open_subscription_screen,
        )
        self.console.add_widget(self.sub_action_btn)

        # --- СЕКЦИЯ 4: КНОПКИ УПРАВЛЕНИЯ АККАУНТОМ ---
        self.menu_box = MDBoxLayout(
            orientation="vertical",
            size_hint=(1, None),
            adaptive_height=True,
            spacing=dp(7),
        )
        menu_items = [
            ("Сменить логин", "account-edit-outline", "neutral", self._open_change_login_modal),
            ("Сменить почту", "email-edit-outline", "neutral", self._open_change_email_modal),
            ("Сменить пароль", "lock-reset", "neutral", self._open_change_password_modal),
            ("Выйти из аккаунта", "logout", "neutral", self._open_logout_modal),
            ("Удалить аккаунт", "delete-forever-outline", "danger", self._open_delete_account_modal),
        ]
        for title, icon_name, variant, cb in menu_items:
            btn = StudioProfileHardwareButton(
                text=title,
                icon_name=icon_name,
                variant=variant,
                align="left",
                show_arrow=True,
                height=dp(44),
                on_release=cb,
            )
            self.menu_box.add_widget(btn)

        self.console.add_widget(self.menu_box)

        root_box.add_widget(self.console)
        self.add_widget(root_box)

        self._apply_theme_colors()

    def _open_subscription_screen(self, *args):
        if self.manager and self.manager.has_screen("paywall"):
            paywall = self.manager.get_screen("paywall")
            paywall._return_screen = self.name
            self.manager.current = "paywall"
            return
        app = MDApp.get_running_app()
        if app and hasattr(app, "open_paywall"):
            app.open_paywall()

    # ==========================================================
    # ПРИМЕНЕНИЕ ЦВЕТОВ ТЕМЫ
    # ==========================================================
    def _apply_theme_colors(self):
        self.update_screen_background()
        pal = get_profile_palette(settings_state.theme)

        self.console.update_theme_colors()
        self.username_lbl.text_color = pal["text_primary"]
        self.sub_action_btn.update_theme_colors()

        for row in (self.email_row, self.reg_row, self.exp_row):
            row.update_theme_colors()

        for child in self.menu_box.children:
            if hasattr(child, "update_theme_colors"):
                child.update_theme_colors()

        self._render_subscription_state()

    # ==========================================================
    # ЖИЗНЕННЫЙ ЦИКЛ ЭКРАНА
    # ==========================================================
    def on_enter(self):
        super().on_enter()
        self._apply_theme_colors()
        self._refresh_avatar_texture()

        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.set_custom_title("Профиль")
            app.top_nav.set_custom_back_callback(self.go_back)

        if not api.is_authenticated():
            self._go_home()
            return

        if isinstance(getattr(api, "user_data", None), dict):
            self._apply_user_dict(api.user_data)
            self._render_subscription_state()

        self.load_profile_data()

    def on_leave(self):
        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            if hasattr(app.top_nav, "clear_custom_back_callback"):
                app.top_nav.clear_custom_back_callback()
            if self.manager:
                app.top_nav.set_screen(self.manager.current)

        if self._active_modal:
            self._active_modal.dismiss()
            self._active_modal = None

        super().on_leave()

    def _go_home(self, *args):
        self.go_back()

    def go_back(self, *args):
        app = MDApp.get_running_app()
        if app and hasattr(app, "top_nav") and app.top_nav:
            app.top_nav.clear_custom_back_callback()

        if self.manager:
            from state.previous_screen import previous_screen_state
            target = previous_screen_state.get_previous() or "home"
            if target == self.name or not self.manager.has_screen(target):
                target = "home"
            self.manager.current = target

    def _reset_profile_fields(self):
        self.summary = None
        self.username_lbl.text = "Загрузка..."
        self.status_icon.icon = "account-outline"
        self.email_row.title_lbl.text = "—"
        self.reg_row.title_lbl.text = "Зарегистрирован(а): —"
        self.exp_row.title_lbl.text = "Статус: —"

    # ==========================================================
    # ЗАГРУЗКА СВОДКИ ПРОФИЛЯ
    # ==========================================================
    def load_profile_data(self):
        if self._is_loading_profile:
            return
        self._is_loading_profile = True
        api.get_profile_summary(
            on_success=self._on_summary_loaded,
            on_failure=self._on_summary_failed,
        )

    def _on_summary_loaded(self, data):
        self._is_loading_profile = False
        if not isinstance(data, dict):
            return

        self.summary = data
        user_dict = data.get("user") or {}
        if user_dict:
            api.user_data = {**(api.user_data or {}), **user_dict}
            self._apply_user_dict(user_dict)

        reg_raw = data.get("created_at") or user_dict.get("created_at")
        reg_str = _fmt_date(reg_raw, with_time=False, default="—")
        self.reg_row.title_lbl.text = f"Зарегистрирован(а): {reg_str}"

        sub = data.get("subscription") or {}
        self._render_subscription_state(sub_override=sub)

    def _on_summary_failed(self, req, err):
        self._is_loading_profile = False
        logger.warning(f"Не удалось загрузить profile-summary: {err}")
        api.get_current_user(on_success=self._on_me_fallback)
        api.check_subscription(on_success=lambda s: self._render_subscription_state(sub_override=s))

    def _on_me_fallback(self, data):
        if isinstance(data, dict):
            self._apply_user_dict(data)
            reg_str = _fmt_date(data.get("created_at"), default="—")
            self.reg_row.title_lbl.text = f"Зарегистрирован(а): {reg_str}"

    def _apply_user_dict(self, user_data):
        username = user_data.get("username") or "Музыкант"
        email = user_data.get("email") or "Почта не указана"

        self.username_lbl.text = username
        self.email_row.title_lbl.text = email

        self._render_subscription_state()

    def _render_subscription_state(self, sub_override=None):
        pal = get_profile_palette(settings_state.theme)

        sub_dict = sub_override if isinstance(sub_override, dict) else {}
        has_access = bool(
            sub_dict.get("is_active")
            if "is_active" in sub_dict
            else getattr(subscription_state, "has_access", False)
        )
        sub_end = sub_dict.get("subscription_end_date") or getattr(subscription_state, "subscription_end_date", None)
        trial_end = sub_dict.get("trial_end_date") or getattr(subscription_state, "trial_ends_at", None)
        expires_at = sub_end or trial_end or getattr(subscription_state, "expires_at", None)

        is_admin = bool(sub_dict.get("is_admin")) or (
            isinstance(getattr(api, "user_data", None), dict)
            and api.user_data.get("role") == "admin"
        )

        self.sub_action_btn.text = "Продлить подписку"

        if is_admin:
            self.status_icon.icon = "crown"
            self.status_icon.text_color = pal["accent"]
            self.status_icon.icon_color = pal["accent"]
            self.exp_row.icon_w.icon = "infinity"
            self.exp_row.title_lbl.text = "Безлимитный доступ"
            self.exp_row.set_accent(True)
        elif has_access:
            self.status_icon.icon = "star-circle"
            self.status_icon.text_color = pal["accent"]
            self.status_icon.icon_color = pal["accent"]
            exp_str = _fmt_date(expires_at, with_time=False, default="Активна")
            is_trial = not sub_end and bool(trial_end)
            if is_trial:
                self.exp_row.icon_w.icon = "timer-sand"
                self.exp_row.title_lbl.text = f"Пробный период до: {exp_str}"
            else:
                self.exp_row.icon_w.icon = "star-check-outline"
                self.exp_row.title_lbl.text = f"Подписан до: {exp_str}"
            self.exp_row.set_accent(True)
        else:
            self.status_icon.icon = "account-outline"
            self.status_icon.text_color = pal["text_secondary"]
            self.status_icon.icon_color = pal["text_secondary"]
            self.exp_row.icon_w.icon = "lock-outline"
            self.exp_row.title_lbl.text = "Подписка не активна"
            self.exp_row.set_accent(False)

    # ==========================================================
    # МОДАЛЬНЫЕ ОКНА ПОД ТЕКУЩУЮ ТЕМУ (С ВСТРОЕННЫМ СТАТУСОМ)
    # ==========================================================
    def _close_modal(self):
        if self._active_modal:
            self._active_modal.dismiss()
            self._active_modal = None

    # 1. СМЕНИТЬ ЛОГИН
    def _open_change_login_modal(self):
        self._close_modal()
        login_well = StudioProfileInputWell(
            icon_name="account-edit-outline",
            hint_text="Введите новый логин",
            on_validate=lambda inst: _submit(self._active_modal) if self._active_modal else None,
        )

        def _submit(modal):
            modal.clear_status()
            new_username = login_well.text.strip()
            if len(new_username) < 3:
                modal.show_status("Логин должен содержать минимум 3 символа", is_error=True)
                return
            if len(new_username) > 20:
                modal.show_status("Логин должен быть не длиннее 20 символов", is_error=True)
                return

            current_name = (api.user_data or {}).get("username")
            if current_name and new_username == current_name:
                modal.show_status("Этот логин уже установлен", is_error=True)
                return

            modal.confirm_btn.disabled = True
            api.change_username(
                new_username=new_username,
                on_success=lambda data: self._on_login_updated(modal, data, new_username),
                on_failure=lambda req, err: self._on_modal_error(modal, err, "Не удалось сменить логин"),
            )

        self._active_modal = StudioProfileModal(
            title_text="Сменить логин",
            icon_name="account-edit-outline",
            body_widgets=[login_well],
            confirm_text="Сохранить",
            on_confirm=_submit,
        )
        self._active_modal.open()

    def _on_login_updated(self, modal, data, fallback_name):
        updated = data if isinstance(data, dict) else {"username": fallback_name}
        if "username" not in updated:
            updated["username"] = fallback_name

        api.user_data = {**(api.user_data or {}), **updated}
        self._apply_user_dict(api.user_data)

        app = MDApp.get_running_app()
        if app and getattr(app, "sidebar", None):
            try:
                app.sidebar.update_user_info()
            except Exception as e:
                logger.debug(f"Не удалось обновить сайдбар: {e}")

        modal.cancel_btn.disabled = True
        modal.show_status("Логин успешно изменён", is_error=False, auto_close_after=1.0)
        self._active_modal = None

    # 2. СМЕНИТЬ ПОЧТУ
    def _open_change_email_modal(self):
        self._close_modal()
        email_well = StudioProfileInputWell(
            icon_name="email-edit-outline",
            hint_text="Введите новый email",
            on_validate=lambda inst: _submit(self._active_modal) if self._active_modal else None,
        )

        def _submit(modal):
            modal.clear_status()
            new_email = email_well.text.strip().lower()
            if "@" not in new_email or "." not in new_email.split("@")[-1]:
                modal.show_status("Введите корректный адрес электронной почты", is_error=True)
                return

            current_email = (api.user_data or {}).get("email", "").lower()
            if current_email and new_email == current_email:
                modal.show_status("Эта почта уже привязана к аккаунту", is_error=True)
                return

            modal.confirm_btn.disabled = True
            api.change_email(
                new_email=new_email,
                on_success=lambda data: self._on_email_updated(modal, data, new_email),
                on_failure=lambda req, err: self._on_modal_error(modal, err, "Не удалось сменить почту"),
            )

        self._active_modal = StudioProfileModal(
            title_text="Сменить почту",
            icon_name="email-edit-outline",
            body_widgets=[email_well],
            confirm_text="Сохранить",
            on_confirm=_submit,
        )
        self._active_modal.open()

    def _on_email_updated(self, modal, data, fallback_email):
        updated = data if isinstance(data, dict) else {"email": fallback_email}
        if "email" not in updated:
            updated["email"] = fallback_email

        api.user_data = {**(api.user_data or {}), **updated}
        self._apply_user_dict(api.user_data)

        modal.cancel_btn.disabled = True
        modal.show_status("Почта успешно обновлена", is_error=False, auto_close_after=1.0)
        self._active_modal = None

    # 3. СМЕНИТЬ ПАРОЛЬ (С ПОВТОРОМ НОВОГО ПАРОЛЯ)
    def _open_change_password_modal(self):
        self._close_modal()
        old_well = StudioProfileInputWell(
            icon_name="lock-outline",
            hint_text="Старый пароль",
            password=True,
        )
        new_well = StudioProfileInputWell(
            icon_name="lock-reset",
            hint_text="Новый пароль",
            password=True,
        )
        confirm_well = StudioProfileInputWell(
            icon_name="lock-check-outline",
            hint_text="Повторите новый пароль",
            password=True,
            on_validate=lambda inst: _submit(self._active_modal) if self._active_modal else None,
        )

        def _submit(modal):
            modal.clear_status()
            old_p = old_well.text.strip()
            new_p = new_well.text.strip()
            confirm_p = confirm_well.text.strip()

            if not old_p or not new_p or not confirm_p:
                modal.show_status("Заполните все поля пароля", is_error=True)
                return
            if len(new_p) < 6:
                modal.show_status("Новый пароль должен быть не короче 6 символов", is_error=True)
                return
            if old_p == new_p:
                modal.show_status("Новый пароль должен отличаться от старого", is_error=True)
                return
            if new_p != confirm_p:
                modal.show_status("Новые пароли не совпадают", is_error=True)
                return

            modal.confirm_btn.disabled = True
            api.change_password(
                old_password=old_p,
                new_password=new_p,
                on_success=lambda data: self._on_password_changed(modal),
                on_failure=lambda req, err: self._on_modal_error(modal, err, "Не удалось сменить пароль"),
            )

        self._active_modal = StudioProfileModal(
            title_text="Сменить пароль",
            icon_name="lock-reset",
            body_widgets=[old_well, new_well, confirm_well],
            confirm_text="Изменить",
            on_confirm=_submit,
        )
        self._active_modal.open()

    def _on_password_changed(self, modal):
        modal.cancel_btn.disabled = True
        modal.show_status("Пароль успешно изменён", is_error=False, auto_close_after=1.0)
        self._active_modal = None

    def _translate_modal_error(self, raw_msg: str, default_msg: str) -> str:
        low = raw_msg.lower()
        if "invalid old password" in low or "wrong password" in low:
            return "Неверный старый пароль"
        if "already exists" in low or "already taken" in low or ("username" in low and "taken" in low):
            return "Этот логин уже занят"
        if "email" in low and ("exists" in low or "taken" in low or "registered" in low):
            return "Эта почта уже используется"
        if "connection" in low or "timeout" in low or "network" in low:
            return "Ошибка подключения к серверу"
        return raw_msg or default_msg

    def _on_modal_error(self, modal, err, default_msg):
        modal.confirm_btn.disabled = False
        raw = ""
        if isinstance(err, dict):
            raw = str(err.get("detail") or "")
        elif isinstance(err, str):
            raw = err

        msg = self._translate_modal_error(raw, default_msg)
        modal.show_status(msg, is_error=True)

    # 4. ВЫЙТИ ИЗ АККАУНТА
    def _open_logout_modal(self):
        self._close_modal()
        pal = get_profile_palette(settings_state.theme)
        desc = MDLabel(
            text="Вы уверены, что хотите выйти из текущего аккаунта?",
            font_size=sp(13.5),
            halign="center",
            valign="middle",
            size_hint=(1, None),
            height=dp(46),
            theme_text_color="Custom",
            text_color=pal["text_secondary"],
        )

        def _confirm(modal):
            modal.dismiss()
            self._active_modal = None
            self._execute_logout()

        self._active_modal = StudioProfileModal(
            title_text="Выход из аккаунта",
            icon_name="logout",
            body_widgets=[desc],
            confirm_text="Выйти",
            is_danger=False,
            on_confirm=_confirm,
        )
        self._active_modal.open()

    def _execute_logout(self):
        api.logout()
        self._reset_profile_fields()

        try:
            subscription_state.clear()
        except Exception:
            pass

        try:
            settings_state.set_authenticated(False)
        except Exception:
            pass

        app = MDApp.get_running_app()
        if app:
            if getattr(app, "sidebar", None):
                try:
                    app.sidebar.update_user_info()
                except Exception as e:
                    logger.debug(f"Не удалось обновить сайдбар: {e}")

            if app.screen_manager and app.screen_manager.has_screen("home"):
                home = app.screen_manager.get_screen("home")
                if hasattr(home, "_update_user_info"):
                    Clock.schedule_once(lambda dt: home._update_user_info(), 0)
                if hasattr(home, "hide_subscription_status"):
                    Clock.schedule_once(lambda dt: home.hide_subscription_status(), 0)
                app.screen_manager.current = "home"

            # Сразу открываем модальное окно авторизации с блокировкой приложения
            if hasattr(app, "open_profile"):
                Clock.schedule_once(lambda dt: app.open_profile(), 0.15)
            return

        self._go_home()

    # 5. УДАЛИТЬ АККАУНТ
    def _open_delete_account_modal(self):
        self._close_modal()
        pal = get_profile_palette(settings_state.theme)
        desc = MDLabel(
            text=(
                "Ваш профиль, избранные песни и история будут удалены навсегда. "
                "Восстановить аккаунт будет невозможно."
            ),
            font_size=sp(13),
            halign="center",
            valign="middle",
            size_hint=(1, None),
            height=dp(62),
            theme_text_color="Custom",
            text_color=pal["text_secondary"],
        )

        def _confirm(modal):
            modal.clear_status()
            modal.confirm_btn.disabled = True
            api.delete_account(
                on_success=lambda data: self._on_account_deleted(modal),
                on_failure=lambda req, err: self._on_modal_error(modal, err, "Не удалось удалить аккаунт"),
            )

        self._active_modal = StudioProfileModal(
            title_text="Удаление аккаунта",
            icon_name="delete-forever-outline",
            body_widgets=[desc],
            confirm_text="Удалить навсегда",
            is_danger=True,
            on_confirm=_confirm,
        )
        self._active_modal.open()

    def _on_account_deleted(self, modal):
        modal.cancel_btn.disabled = True
        modal.show_status("Аккаунт успешно удалён", is_error=False, auto_close_after=0.9)
        self._active_modal = None
        Clock.schedule_once(lambda dt: self._finish_account_deletion(), 0.9)

    def _finish_account_deletion(self):
        self._reset_profile_fields()

        try:
            subscription_state.clear()
        except Exception:
            pass

        try:
            settings_state.set_authenticated(False)
        except Exception:
            pass

        app = MDApp.get_running_app()
        if app:
            if getattr(app, "sidebar", None):
                try:
                    app.sidebar.update_user_info()
                except Exception as e:
                    logger.debug(f"Не удалось обновить сайдбар: {e}")

            if app.screen_manager and app.screen_manager.has_screen("home"):
                home = app.screen_manager.get_screen("home")
                if hasattr(home, "_update_user_info"):
                    Clock.schedule_once(lambda dt: home._update_user_info(), 0)
                if hasattr(home, "hide_subscription_status"):
                    Clock.schedule_once(lambda dt: home.hide_subscription_status(), 0)
                app.screen_manager.current = "home"

            if hasattr(app, "open_profile"):
                Clock.schedule_once(lambda dt: app.open_profile(), 0.15)
            return

        self._go_home()
