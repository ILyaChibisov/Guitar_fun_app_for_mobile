# screens/profile_screen.py
"""
Экран профиля пользователя в студийном рэковом стиле.
"""

import base64
import io
import logging
from datetime import datetime
from io import BytesIO

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.widget import Widget
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.dialog import MDDialog
from kivymd.uix.label import MDIcon, MDLabel

from api.client import api
from config.layout_config import layout_config
from profile_utils.profile_widget import (
    StudioProfileDivider,
    StudioProfileHardwareButton,
    StudioProfileInputWell,
    StudioProfileMetaCell,
    StudioProfileRackBox,
    get_profile_palette,
)

from screens.base_screen import BaseScreen
from state.settings_state import settings_state
from state.subscription_state import subscription_state
from utils.notifications import notify

try:
    from data.settings import settings_assets
    HAS_AVATAR_ASSETS = True
except ImportError:
    HAS_AVATAR_ASSETS = False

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
    """Экран профиля пользователя из 3 компактных студийных стоек без скролла."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.summary = None
        self._is_loading_profile = False
        self._confirm_dialog = None
        self.bg_image = None

        self._load_background()
        self._build_screen()

        settings_state.add_avatar_listener(self._on_settings_avatar_changed)
        settings_state.add_theme_listener(self._on_settings_theme_changed)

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

    def _load_background(self):
        try:
            if HAS_BG_ASSETS:
                for name in ("background_jpg", "background", "bg", "BACKGROUND_JPG"):
                    bg_data = load_asset_as_bytes(name)
                    if bg_data:
                        img = CoreImage(BytesIO(bg_data), ext="jpg")
                        with self.canvas.before:
                            Color(1, 1, 1, 1)
                            self.bg_image = Rectangle(texture=img.texture, pos=self.pos, size=self.size)
                        self.bind(pos=self._update_bg, size=self._update_bg)
                        return
        except Exception as e:
            logger.error(f"Ошибка загрузки фона ProfileScreen: {e}")

    def _update_bg(self, *args):
        if self.bg_image:
            self.bg_image.pos = self.pos
            self.bg_image.size = self.size

    def _build_screen(self):
        top_offset = layout_config.get_top_nav_height()
        bot_offset = layout_config.get_bottom_nav_height()

        root_box = MDBoxLayout(
            orientation='vertical',
            size_hint=(1, 1),
            padding=[dp(8), top_offset + dp(6), dp(8), bot_offset + dp(6)],
            spacing=dp(6),
        )

        # ==========================================================
        # БЛОК 1 (ВЕРХНИЙ): ПРОФИЛЬ ПОЛЬЗОВАТЕЛЯ (4 СТРОКИ + ИКОНКА СТАТУСА)
        # ==========================================================
        self.top_rack = StudioProfileRackBox(preset="TOP", size_hint=(1, 0.25))

        header_box = MDBoxLayout(
            orientation='horizontal',
            size_hint=(1, 1),
            spacing=dp(12),
        )

        self.avatar_frame = AnchorLayout(
            anchor_x='center',
            anchor_y='center',
            size_hint=(None, None),
            size=(dp(72), dp(72)),
            pos_hint={'center_y': 0.5},
        )
        self.avatar_img = Image(
            size_hint=(None, None),
            size=(dp(72), dp(72)),
            allow_stretch=True,
            keep_ratio=True,
        )
        self.avatar_frame.add_widget(self.avatar_img)
        header_box.add_widget(self.avatar_frame)

        info_col = MDBoxLayout(orientation='vertical', size_hint=(1, 1), spacing=dp(2))
        info_col.add_widget(Widget(size_hint_y=1))

        # 1-я строка: Никнейм + иконка статуса сразу справа
        name_row = MDBoxLayout(orientation='horizontal', size_hint=(1, None), height=dp(22), spacing=dp(5))
        self.username_lbl = MDLabel(
            text="Загрузка...",
            font_size=sp(15.5),
            bold=True,
            valign='middle',
            size_hint=(None, 1),
            adaptive_width=True,
            shorten=True,
            shorten_from='right',
            theme_text_color='Custom',
        )
        self.status_icon = MDIcon(
            icon="account-outline",
            font_size=sp(18),
            size_hint=(None, 1),
            width=dp(20),
            halign='left',
            valign='middle',
            theme_text_color='Custom',
        )
        name_row.add_widget(self.username_lbl)
        name_row.add_widget(self.status_icon)
        name_row.add_widget(Widget(size_hint_x=1))

        # 2-я строка: Почта
        self.email_lbl = MDLabel(
            text="—",
            font_size=sp(11.5),
            valign='middle',
            size_hint=(1, None),
            height=dp(17),
            shorten=True,
            shorten_from='center',
            theme_text_color='Custom',
        )

        # 3-я строка: Дата регистрации
        self.reg_date_lbl = MDLabel(
            text="Дата регистрации: —",
            font_size=sp(11),
            valign='middle',
            size_hint=(1, None),
            height=dp(16),
            shorten=True,
            shorten_from='right',
            theme_text_color='Custom',
        )

        # 4-я строка: Действует до
        self.expires_lbl = MDLabel(
            text="Действует до: —",
            font_size=sp(11),
            valign='middle',
            size_hint=(1, None),
            height=dp(16),
            shorten=True,
            shorten_from='right',
            theme_text_color='Custom',
        )

        info_col.add_widget(name_row)
        info_col.add_widget(self.email_lbl)
        info_col.add_widget(self.reg_date_lbl)
        info_col.add_widget(self.expires_lbl)
        info_col.add_widget(Widget(size_hint_y=1))
        header_box.add_widget(info_col)

        self.top_rack.add_widget(header_box)
        root_box.add_widget(self.top_rack)

        # ==========================================================
        # БЛОК 2 (СРЕДНИЙ): ПОДПИСКА (ПОСЛЕДНЯЯ ОПЛАТА, СРОК И КНОПКА ТАРИФОВ)
        # ==========================================================
        self.mid_rack = StudioProfileRackBox(preset="MID", size_hint=(1, 0.22))

        sub_row = MDBoxLayout(
            orientation='horizontal',
            size_hint=(1, 1),
            spacing=dp(10),
        )

        sub_info_col = MDBoxLayout(orientation='vertical', size_hint=(0.64, 1), spacing=dp(3))
        sub_info_col.add_widget(Widget(size_hint_y=1))

        sub_title_row = MDBoxLayout(orientation='horizontal', size_hint=(1, None), height=dp(20), spacing=dp(5))
        self.sub_title_icon = MDIcon(
            icon="credit-card-check-outline",
            font_size=sp(16),
            size_hint=(None, 1),
            width=dp(18),
            valign='middle',
            theme_text_color='Custom',
        )
        self.sub_title_lbl = MDLabel(
            text="Подписка",
            font_size=sp(13.5),
            bold=True,
            valign='middle',
            size_hint=(1, 1),
            theme_text_color='Custom',
        )
        sub_title_row.add_widget(self.sub_title_icon)
        sub_title_row.add_widget(self.sub_title_lbl)

        self.last_pay_date_lbl = MDLabel(
            text="Последняя оплата: —",
            font_size=sp(11.5),
            valign='middle',
            size_hint=(1, None),
            height=dp(17),
            shorten=True,
            shorten_from='right',
            theme_text_color='Custom',
        )

        self.last_pay_days_lbl = MDLabel(
            text="Продлено на: —",
            font_size=sp(11.5),
            valign='middle',
            size_hint=(1, None),
            height=dp(17),
            shorten=True,
            shorten_from='right',
            theme_text_color='Custom',
        )

        sub_info_col.add_widget(sub_title_row)
        sub_info_col.add_widget(self.last_pay_date_lbl)
        sub_info_col.add_widget(self.last_pay_days_lbl)
        sub_info_col.add_widget(Widget(size_hint_y=1))

        sub_btn_box = AnchorLayout(
            anchor_x='right',
            anchor_y='center',
            size_hint=(0.36, 1),
        )
        self.sub_action_btn = StudioProfileHardwareButton(
            text="Оформить",
            variant="accent",
            size_hint=(1, None),
            height=dp(42),
            on_release=self._open_subscription_screen,
        )
        sub_btn_box.add_widget(self.sub_action_btn)

        sub_row.add_widget(sub_info_col)
        sub_row.add_widget(sub_btn_box)
        self.mid_rack.add_widget(sub_row)
        root_box.add_widget(self.mid_rack)

        # ==========================================================
        # БЛОК 3 (НИЖНИЙ): БЕЗОПАСНОСТЬ И УПРАВЛЕНИЕ АККАУНТОМ
        # ==========================================================
        self.bot_rack = StudioProfileRackBox(preset="BOT", size_hint=(1, 0.45))

        # 3.1 Смена логина
        login_row = MDBoxLayout(orientation='horizontal', size_hint=(1, 1), spacing=dp(6))
        self.login_input = StudioProfileInputWell(
            icon_name="account-edit-outline",
            hint_text="Новый логин",
            size_hint=(0.68, 1),
        )
        self.save_login_btn = StudioProfileHardwareButton(
            text="Сохранить",
            variant="accent",
            size_hint=(0.32, 1),
            on_release=self._on_save_login_pressed,
        )
        login_row.add_widget(self.login_input)
        login_row.add_widget(self.save_login_btn)
        self.bot_rack.add_widget(login_row)

        # 3.2 Смена пароля
        pass_row = MDBoxLayout(orientation='horizontal', size_hint=(1, 1), spacing=dp(6))
        self.old_pass_input = StudioProfileInputWell(
            icon_name="lock-outline",
            hint_text="Старый пароль",
            password=True,
            size_hint=(0.35, 1),
        )
        self.new_pass_input = StudioProfileInputWell(
            icon_name="lock-reset",
            hint_text="Новый пароль",
            password=True,
            size_hint=(0.35, 1),
        )
        self.save_pass_btn = StudioProfileHardwareButton(
            text="Изменить",
            variant="accent",
            size_hint=(0.30, 1),
            on_release=self._on_change_password_pressed,
        )
        pass_row.add_widget(self.old_pass_input)
        pass_row.add_widget(self.new_pass_input)
        pass_row.add_widget(self.save_pass_btn)
        self.bot_rack.add_widget(pass_row)

        self.bot_divider = StudioProfileDivider()
        self.bot_rack.add_widget(self.bot_divider)

        # 3.3 Выход и Удаление аккаунта
        danger_row = MDBoxLayout(orientation='horizontal', size_hint=(1, 1), spacing=dp(6))
        self.logout_btn = StudioProfileHardwareButton(
            text="Выйти из аккаунта",
            variant="neutral",
            icon_name="logout",
            size_hint=(0.50, 1),
            on_release=self._on_logout_pressed,
        )
        self.delete_btn = StudioProfileHardwareButton(
            text="Удалить аккаунт",
            variant="danger",
            icon_name="delete-forever-outline",
            size_hint=(0.50, 1),
            on_release=self._on_delete_account_pressed,
        )
        danger_row.add_widget(self.logout_btn)
        danger_row.add_widget(self.delete_btn)
        self.bot_rack.add_widget(danger_row)

        root_box.add_widget(self.bot_rack)
        self.add_widget(root_box)

        self._apply_theme_colors()

    def _open_subscription_screen(self, *args):
        app = MDApp.get_running_app()
        if app and hasattr(app, 'open_paywall'):
            app.open_paywall()
            return
        if self.manager and self.manager.has_screen('paywall'):
            self.manager.current = 'paywall'

    # ==========================================================
    # ТЕМА И АВАТАР
    # ==========================================================
    def _apply_theme_colors(self):
        pal = get_profile_palette(settings_state.theme)

        for rack in (self.top_rack, self.mid_rack, self.bot_rack):
            rack.update_theme_colors()
        self.bot_divider._redraw()
        for inp in (self.login_input, self.old_pass_input, self.new_pass_input):
            inp.update_theme_colors()
        for btn in (self.save_login_btn, self.save_pass_btn, self.logout_btn, self.delete_btn, self.sub_action_btn):
            btn.update_theme_colors()

        self.username_lbl.color = pal["text_primary"]
        self.email_lbl.color = pal["text_secondary"]
        self.reg_date_lbl.color = pal["text_secondary"]
        self.expires_lbl.color = pal["text_secondary"]

        self.sub_title_icon.text_color = pal["accent"]
        self.sub_title_icon.icon_color = pal["accent"]
        self.sub_title_lbl.color = pal["text_primary"]
        self.last_pay_date_lbl.color = pal["text_secondary"]
        self.last_pay_days_lbl.color = pal["text_secondary"]

        self._render_subscription_state()


    # ==========================================================
    # ЖИЗНЕННЫЙ ЦИКЛ ЭКРАНА
    # ==========================================================
    def on_enter(self):
        super().on_enter()
        self._apply_theme_colors()
        self._refresh_avatar_texture()

        app = MDApp.get_running_app()
        if app and hasattr(app, 'top_nav') and app.top_nav:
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
        if app and hasattr(app, 'top_nav') and app.top_nav:
            if hasattr(app.top_nav, 'clear_custom_back_callback'):
                app.top_nav.clear_custom_back_callback()
            if self.manager:
                app.top_nav.set_screen(self.manager.current)
        if self._confirm_dialog:
            self._confirm_dialog.dismiss()
            self._confirm_dialog = None
        super().on_leave()

    def _go_home(self, *args):
        self.go_back()

    def go_back(self, *args):
        app = MDApp.get_running_app()
        if app and hasattr(app, 'top_nav') and app.top_nav:
            app.top_nav.clear_custom_back_callback()
        if self.manager:
            from state.previous_screen import previous_screen_state
            target = previous_screen_state.get_previous() or 'home'
            if target == self.name or not self.manager.has_screen(target):
                target = 'home'
            self.manager.current = target

    def _reset_profile_fields(self):
        """Очищает отображаемые данные профиля при выходе или удалении аккаунта."""
        self.summary = None
        self.username_lbl.text = "Загрузка..."
        self.username_lbl.texture_update()
        self.email_lbl.text = "—"
        self.reg_date_lbl.text = "Дата регистрации: —"
        self.expires_lbl.text = "Действует до: —"
        self.status_icon.icon = "account-outline"

        self.last_pay_date_lbl.text = "Последняя оплата: —"
        self.last_pay_days_lbl.text = "Продлено на: —"
        self.sub_action_btn.text = "Оформить"

        self.login_input.text = ""
        self.old_pass_input.text = ""
        self.new_pass_input.text = ""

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

        reg_str = _fmt_date(data.get("created_at"), with_time=False, default="—")
        self.reg_date_lbl.text = f"Дата регистрации: {reg_str}"

        sub = data.get("subscription") or {}
        pay = data.get("last_payment")
        promo = data.get("last_promo")

        if isinstance(pay, dict) and (pay.get("paid_at") or pay.get("created_at") or pay.get("amount")):
            dt_p = _fmt_date(pay.get("paid_at") or pay.get("created_at"), with_time=False, default="—")
            self.last_pay_date_lbl.text = f"Последняя оплата: {dt_p}"
            days_val = pay.get("days") or pay.get("days_added") or pay.get("duration_days") or pay.get("period_days")
            self.last_pay_days_lbl.text = f"Продлено на: {days_val} дн." if days_val else "Продлено на: Оплачено"
        elif isinstance(promo, dict) and promo.get("days_added"):
            dt_pr = _fmt_date(promo.get("activated_at") or promo.get("created_at"), with_time=False,
                              default="По промокоду")
            self.last_pay_date_lbl.text = f"Последняя оплата: {dt_pr}"
            self.last_pay_days_lbl.text = f"Продлено на: {promo['days_added']} дн."
        else:
            self.last_pay_date_lbl.text = "Последняя оплата: Нет платежей"
            self.last_pay_days_lbl.text = "Продлено на: —"

        self._render_subscription_state(sub_override=sub)

    def _on_summary_failed(self, req, err):
        self._is_loading_profile = False
        logger.warning(f"Не удалось загрузить /auth/profile/summary: {err}")
        api.get_current_user(on_success=self._on_me_fallback)
        api.check_subscription(on_success=lambda s: self._render_subscription_state(sub_override=s))

    def _on_me_fallback(self, data):
        if isinstance(data, dict):
            self._apply_user_dict(data)
            reg_str = _fmt_date(data.get("created_at"), default="—")
            self.reg_date_lbl.text = f"Дата регистрации: {reg_str}"
            self.cell_reg.set_value(reg_str)

    def _apply_user_dict(self, user_data):
        username = user_data.get("username") or "Музыкант"
        email = user_data.get("email") or "Почта не указана"
        self.username_lbl.text = username
        self.username_lbl.texture_update()
        self.email_lbl.text = email
        self._render_subscription_state()

    def _render_subscription_state(self, sub_override=None):
        pal = get_profile_palette(settings_state.theme)
        sub_dict = sub_override if isinstance(sub_override, dict) else {}

        has_access = bool(
            sub_dict.get("is_active")
            if "is_active" in sub_dict
            else getattr(subscription_state, "has_access", False)
        )
        expires_at = (
            sub_dict.get("subscription_end_date")
            or sub_dict.get("trial_end_date")
            or getattr(subscription_state, "expires_at", None)
            or getattr(subscription_state, "subscription_end_date", None)
            or getattr(subscription_state, "trial_ends_at", None)
        )
        is_admin = bool(sub_dict.get("is_admin")) or (
            isinstance(getattr(api, "user_data", None), dict)
            and api.user_data.get("role") == "admin"
        )

        if is_admin:
            self.status_icon.icon = "crown"
            self.status_icon.text_color = pal["accent"]
            self.status_icon.icon_color = pal["accent"]
            self.expires_lbl.text = "Действует до: Безлимит"
            self.sub_action_btn.text = "Тарифы"
        elif has_access:
            self.status_icon.icon = "star-circle"
            self.status_icon.text_color = pal["accent"]
            self.status_icon.icon_color = pal["accent"]
            exp_str = _fmt_date(expires_at, with_time=False, default="Активна")
            self.expires_lbl.text = f"Действует до: {exp_str}"
            self.sub_action_btn.text = "Продлить"
        else:
            self.status_icon.icon = "account-outline"
            self.status_icon.text_color = pal["text_secondary"]
            self.status_icon.icon_color = pal["text_secondary"]
            self.expires_lbl.text = "Действует до: Не активна"
            self.sub_action_btn.text = "Оформить"

    # ==========================================================
    # ДЕЙСТВИЯ: ЛОГИН, ПАРОЛЬ, ВЫХОД, УДАЛЕНИЕ АККАУНТА
    # ==========================================================
    def _on_save_login_pressed(self, *args):
        new_username = self.login_input.text.strip()
        if len(new_username) < 3:
            notify.warning("Логин должен содержать минимум 3 символа")
            return
        if len(new_username) > 20:
            notify.warning("Логин должен быть не длиннее 20 символов")
            return
        current_name = (api.user_data or {}).get("username")
        if current_name and new_username == current_name:
            notify.info("Этот логин уже установлен")
            return

        self.save_login_btn.disabled = True
        api.update_username(
            new_username=new_username,
            on_success=self._on_login_updated,
            on_failure=self._on_login_failed,
        )

    def _on_login_updated(self, data):
        self.save_login_btn.disabled = False
        self.login_input.text = ""
        if isinstance(data, dict):
            api.user_data = {**(api.user_data or {}), **data}
            self._apply_user_dict(api.user_data)

        app = MDApp.get_running_app()
        if app and getattr(app, 'sidebar', None):
            try:
                app.sidebar.update_user_info(
                    username=api.user_data.get("username"),
                    is_authenticated=True,
                )
            except Exception:
                pass
        notify.success("Логин успешно изменён")

    def _on_login_failed(self, req, err):
        self.save_login_btn.disabled = False
        msg = "Не удалось изменить логин"
        if isinstance(err, dict):
            msg = err.get("detail") or msg
        elif isinstance(err, str) and err:
            msg = err
        notify.error(str(msg))

    def _on_change_password_pressed(self, *args):
        old_p = self.old_pass_input.text.strip()
        new_p = self.new_pass_input.text.strip()
        if not old_p or not new_p:
            notify.warning("Заполните оба поля пароля")
            return
        if len(new_p) < 6:
            notify.warning("Новый пароль должен быть не короче 6 символов")
            return
        if old_p == new_p:
            notify.warning("Новый пароль должен отличаться от старого")
            return

        self.save_pass_btn.disabled = True
        api.change_password(
            old_password=old_p,
            new_password=new_p,
            on_success=self._on_password_changed,
            on_failure=self._on_password_failed,
        )

    def _on_password_changed(self, data):
        self.save_pass_btn.disabled = False
        self.old_pass_input.text = ""
        self.new_pass_input.text = ""
        notify.success("Пароль успешно изменён")

    def _on_password_failed(self, req, err):
        self.save_pass_btn.disabled = False
        msg = "Не удалось изменить пароль"
        if isinstance(err, dict):
            msg = err.get("detail") or msg
        elif isinstance(err, str) and err:
            msg = err
        notify.error(str(msg))

    def _on_logout_pressed(self, *args):
        self._show_confirm_dialog(
            title="Выход из аккаунта",
            text="Вы уверены, что хотите выйти из текущего аккаунта?",
            confirm_text="Выйти",
            is_danger=False,
            on_confirm=self._execute_logout,
        )

    def _execute_logout(self):
        api.logout()
        self._reset_profile_fields()
        try:
            subscription_state.clear()
        except Exception:
            pass

        app = MDApp.get_running_app()
        if app:
            if getattr(app, 'sidebar', None):
                try:
                    app.sidebar.update_user_info(username="Гость", is_authenticated=False)
                except Exception:
                    pass
            if app.screen_manager and app.screen_manager.has_screen('home'):
                home = app.screen_manager.get_screen('home')
                if hasattr(home, '_update_user_info'):
                    Clock.schedule_once(lambda dt: home._update_user_info(), 0)
                if hasattr(home, 'hide_subscription_status'):
                    Clock.schedule_once(lambda dt: home.hide_subscription_status(), 0)

        notify.info("Вы вышли из аккаунта")
        self._go_home()

    def _on_delete_account_pressed(self, *args):
        self._show_confirm_dialog(
            title="Удаление аккаунта",
            text=(
                "Ваш профиль, избранные песни и история будут удалены навсегда. "
                "Восстановить аккаунт будет невозможно."
            ),
            confirm_text="Удалить навсегда",
            is_danger=True,
            on_confirm=self._execute_delete_account,
        )

    def _execute_delete_account(self):
        self.delete_btn.disabled = True
        api.delete_account(
            on_success=self._on_account_deleted,
            on_failure=self._on_account_delete_failed,
        )

    def _on_account_deleted(self, data):
        self.delete_btn.disabled = False
        self._reset_profile_fields()
        try:
            subscription_state.clear()
        except Exception:
            pass

        app = MDApp.get_running_app()
        if app:
            if getattr(app, 'sidebar', None):
                try:
                    app.sidebar.update_user_info(username="Гость", is_authenticated=False)
                except Exception:
                    pass
            if app.screen_manager and app.screen_manager.has_screen('home'):
                home = app.screen_manager.get_screen('home')
                if hasattr(home, '_update_user_info'):
                    Clock.schedule_once(lambda dt: home._update_user_info(), 0)
                if hasattr(home, 'hide_subscription_status'):
                    Clock.schedule_once(lambda dt: home.hide_subscription_status(), 0)

        notify.success("Аккаунт успешно удалён")
        self._go_home()

    def _on_account_delete_failed(self, req, err):
        self.delete_btn.disabled = False
        msg = "Не удалось удалить аккаунт"
        if isinstance(err, dict):
            msg = err.get("detail") or msg
        elif isinstance(err, str) and err:
            msg = err
        notify.error(str(msg))

    # ==========================================================
    # ДИАЛОГ ПОДТВЕРЖДЕНИЯ
    # ==========================================================
    def _show_confirm_dialog(self, title, text, confirm_text, is_danger=False, on_confirm=None):
        if self._confirm_dialog:
            self._confirm_dialog.dismiss()
            self._confirm_dialog = None

        pal = get_profile_palette(settings_state.theme)
        is_light = settings_state.theme == "light"

        content = MDBoxLayout(
            orientation='vertical',
            size_hint_y=None,
            height=dp(96),
            spacing=dp(10),
            padding=[dp(4), dp(4), dp(4), 0],
        )
        msg_lbl = MDLabel(
            text=text,
            font_size=sp(13),
            theme_text_color='Custom',
            text_color=pal["text_secondary"],
            size_hint_y=1,
        )
        content.add_widget(msg_lbl)

        btns_row = MDBoxLayout(orientation='horizontal', size_hint=(1, None), height=dp(38), spacing=dp(8))

        def _cancel(*args):
            if self._confirm_dialog:
                self._confirm_dialog.dismiss()
            self._confirm_dialog = None

        def _accept(*args):
            if self._confirm_dialog:
                self._confirm_dialog.dismiss()
            self._confirm_dialog = None
            if on_confirm:
                on_confirm()

        cancel_btn = StudioProfileHardwareButton(
            text="Отмена",
            variant="neutral",
            size_hint=(0.48, 1),
            on_release=_cancel,
        )
        ok_btn = StudioProfileHardwareButton(
            text=confirm_text,
            variant="danger" if is_danger else "accent",
            size_hint=(0.52, 1),
            on_release=_accept,
        )

        btns_row.add_widget(cancel_btn)
        btns_row.add_widget(ok_btn)
        content.add_widget(btns_row)

        self._confirm_dialog = MDDialog(
            title=title,
            type="custom",
            content_cls=content,
            md_bg_color=[0.92, 0.94, 0.95, 1.0] if is_light else [0.10, 0.12, 0.15, 0.98],
            radius=[dp(16)] * 4,
            auto_dismiss=True,
        )
        self._confirm_dialog.open()