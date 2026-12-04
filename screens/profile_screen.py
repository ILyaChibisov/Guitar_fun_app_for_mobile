# screens/profile_screen.py
"""
Студийный экран профиля из 3 раздельных рэковых блоков (в стилистике тюнера):
1. Блок профиля и подписки (аватар из настроек, ник, почта, статистика, статус доступа)
2. Блок активности и оплат (регистрация, пробный период, промокод, последняя оплата)
3. Блок безопасности и управления (смена логина, смена пароля, выход, удаление аккаунта)
"""
from datetime import datetime
from io import BytesIO

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.image import Image
from kivy.uix.widget import Widget
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.gridlayout import MDGridLayout
from kivymd.uix.label import MDIcon, MDLabel
from kivymd.uix.screen import MDScreen

from api.client import api
from config.layout_config import layout_config
from config.logger_config import screen_logger
from profile_utils.profile_widget import (
    StudioProfileDivider,
    StudioProfileHardwareButton,
    StudioProfileInputWell,
    StudioProfileMetaCell,
    StudioProfileRackBox,
    get_profile_palette,
)
from screens.settings_screen import load_avatar_texture
from state.settings_state import settings_state
from state.subscription_state import subscription_state
from utils.notifications import notify

logger = screen_logger('Profile')

try:
    from data import load_asset_as_bytes
    HAS_ASSETS = True
except ImportError:
    HAS_ASSETS = False

    def load_asset_as_bytes(name):
        return None


def _fmt_date(iso_str, with_time=False, default="—"):
    if not iso_str:
        return default
    try:
        dt = datetime.fromisoformat(str(iso_str).replace("Z", "+00:00"))
        if getattr(dt, "tzinfo", None) is not None:
            dt = dt.replace(tzinfo=None)
        return dt.strftime("%d.%m.%Y %H:%M" if with_time else "%d.%m.%Y")
    except Exception:
        return default


class ProfileScreen(MDScreen):
    """Экран профиля из 3 аккуратных рэковых стоек в едином стиле приложения."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = 'profile'
        self.summary = None
        self.bg_color_inst = None
        self.bg_rect = None
        self.bg_texture = None

        self._delete_armed = False
        self._delete_reset_ev = None
        self._sub_listener_attached = False

        self._load_background()
        self._build_screen()
        logger.info("ProfileScreen создан из 3 раздельных рэковых блоков")

    # ============ ФОН ЭКРАНА ============

    def _load_background(self):
        with self.canvas.before:
            self.bg_color_inst = Color(0, 0, 0, 0)
            self.bg_rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_bg_rect, size=self._update_bg_rect)
        try:
            if HAS_ASSETS:
                bg_data = load_asset_as_bytes("background_jpg")
                if bg_data:
                    self.bg_texture = CoreImage(BytesIO(bg_data), ext="jpg").texture
        except Exception as e:
            logger.error(f"Ошибка загрузки фона профиля: {e}")
        self._update_screen_background()

    def _update_bg_rect(self, *args):
        if self.bg_rect:
            self.bg_rect.pos = self.pos
            self.bg_rect.size = self.size

    def _update_screen_background(self):
        if not self.bg_color_inst or not self.bg_rect:
            return
        theme_id = settings_state.theme
        if theme_id == 'green':
            if self.bg_texture:
                self.bg_rect.texture = self.bg_texture
                self.bg_color_inst.rgba = (1, 1, 1, 1)
            else:
                self.bg_rect.texture = None
                self.bg_color_inst.rgba = (0.1, 0.3, 0.2, 1)
        elif theme_id == 'dark':
            self.bg_rect.texture = None
            self.bg_color_inst.rgba = (0.07, 0.07, 0.07, 1)
        else:
            self.bg_rect.texture = None
            self.bg_color_inst.rgba = (0.969, 0.976, 0.969, 1)

    # ============ ПОСТРОЕНИЕ 3 РАЗДЕЛЬНЫХ БЛОКОВ ============

    def _build_screen(self):
        top_offset = layout_config.get_top_padding()
        bottom_offset = layout_config.get_bottom_nav_total_height()
        pad_val = layout_config.get_content_padding()
        side_pad = pad_val[0] if isinstance(pad_val, (list, tuple)) else pad_val

        root_box = MDBoxLayout(
            orientation='vertical',
            size_hint=(1, 1),
            padding=[side_pad, top_offset + dp(4), side_pad, bottom_offset + dp(6)],
            spacing=dp(8),
        )

        # ==========================================================
        # БЛОК 1 (ВЕРХНИЙ): ПРОФИЛЬ МУЗЫКАНТА + ПЛАШКА ПОДПИСКИ
        # ==========================================================
        self.top_rack = StudioProfileRackBox(preset="TOP", size_hint=(1, 0.35))

        header_box = MDBoxLayout(
            orientation='horizontal',
            size_hint=(1, 0.56),
            spacing=dp(10),
        )

        self.avatar_frame = AnchorLayout(
            anchor_x='center',
            anchor_y='center',
            size_hint=(None, None),
            size=(dp(62), dp(62)),
            pos_hint={'center_y': 0.5},
        )
        with self.avatar_frame.canvas.before:
            self._av_glow_col = Color(0.18, 0.92, 0.40, 0.22)
            self._av_glow_el = Ellipse(pos=self.avatar_frame.pos, size=self.avatar_frame.size)
        with self.avatar_frame.canvas.after:
            self._av_rim_col = Color(0.18, 0.92, 0.40, 0.85)
            self._av_rim_line = Line(
                circle=(self.avatar_frame.center_x, self.avatar_frame.center_y, dp(30)),
                width=dp(1.4),
            )
        self.avatar_frame.bind(pos=self._sync_avatar_ring, size=self._sync_avatar_ring)

        self.avatar_img = Image(
            size_hint=(None, None),
            size=(dp(56), dp(56)),
            allow_stretch=True,
            keep_ratio=True,
        )
        self.avatar_frame.add_widget(self.avatar_img)
        header_box.add_widget(self.avatar_frame)

        info_col = MDBoxLayout(orientation='vertical', size_hint=(1, 1), spacing=dp(2))
        info_col.add_widget(Widget(size_hint_y=1))

        name_row = MDBoxLayout(orientation='horizontal', size_hint=(1, None), height=dp(21), spacing=dp(6))
        self.username_lbl = MDLabel(
            text="Загрузка...",
            font_size=sp(15.5),
            bold=True,
            valign='middle',
            shorten=True,
            shorten_from='right',
            theme_text_color='Custom',
        )
        self.role_badge = MDLabel(
            text="USER",
            font_size=sp(9.5),
            bold=True,
            halign='right',
            valign='middle',
            size_hint=(None, 1),
            width=dp(52),
            theme_text_color='Custom',
        )
        name_row.add_widget(self.username_lbl)
        name_row.add_widget(self.role_badge)

        self.email_lbl = MDLabel(
            text="—",
            font_size=sp(11),
            valign='middle',
            size_hint=(1, None),
            height=dp(16),
            shorten=True,
            shorten_from='center',
            theme_text_color='Custom',
        )

        self.stats_lbl = MDLabel(
            text="Избранное: 0  •  Просмотры: 0",
            font_size=sp(10.5),
            valign='middle',
            size_hint=(1, None),
            height=dp(16),
            shorten=True,
            shorten_from='right',
            theme_text_color='Custom',
        )

        info_col.add_widget(name_row)
        info_col.add_widget(self.email_lbl)
        info_col.add_widget(self.stats_lbl)
        info_col.add_widget(Widget(size_hint_y=1))
        header_box.add_widget(info_col)

        self.top_rack.add_widget(header_box)

        # Плашка статуса подписки в нижней части верхней стойки
        self.sub_banner = MDBoxLayout(
            orientation='horizontal',
            size_hint=(1, 0.44),
            padding=[dp(8), dp(4), dp(6), dp(4)],
            spacing=dp(7),
        )
        with self.sub_banner.canvas.before:
            self._sub_bg_col = Color(0.18, 0.92, 0.40, 0.12)
            self._sub_bg_rect = RoundedRectangle(
                pos=self.sub_banner.pos,
                size=self.sub_banner.size,
                radius=[dp(9)],
            )
        with self.sub_banner.canvas.after:
            self._sub_bd_col = Color(0.18, 0.92, 0.40, 0.45)
            self._sub_bd_line = Line(
                rounded_rectangle=(
                    self.sub_banner.x,
                    self.sub_banner.y,
                    self.sub_banner.width,
                    self.sub_banner.height,
                    dp(9),
                ),
                width=dp(1.0),
            )
        self.sub_banner.bind(pos=self._sync_sub_banner, size=self._sync_sub_banner)

        self.sub_icon = MDIcon(
            icon="crown",
            font_size=sp(19),
            size_hint=(None, 1),
            width=dp(22),
            halign='center',
            valign='middle',
            theme_text_color='Custom',
        )
        self.sub_banner.add_widget(self.sub_icon)

        sub_text_col = MDBoxLayout(orientation='vertical', size_hint=(1, 1), spacing=dp(1))
        sub_text_col.add_widget(Widget(size_hint_y=1))
        self.sub_title_lbl = MDLabel(
            text="ТАРИФ: ПРОВЕРКА...",
            font_size=sp(11),
            bold=True,
            valign='middle',
            size_hint=(1, None),
            height=dp(15),
            shorten=True,
            shorten_from='right',
            theme_text_color='Custom',
        )
        self.sub_detail_lbl = MDLabel(
            text="Загрузка статуса доступа",
            font_size=sp(9.5),
            valign='middle',
            size_hint=(1, None),
            height=dp(14),
            shorten=True,
            shorten_from='right',
            theme_text_color='Custom',
        )
        sub_text_col.add_widget(self.sub_title_lbl)
        sub_text_col.add_widget(self.sub_detail_lbl)
        sub_text_col.add_widget(Widget(size_hint_y=1))
        self.sub_banner.add_widget(sub_text_col)

        self.sub_action_btn = StudioProfileHardwareButton(
            text="Продлить",
            icon_name="crown-outline",
            variant="accent",
            size_hint=(None, None),
            size=(dp(92), dp(32)),
            pos_hint={'center_y': 0.5},
            on_release=self._open_subscription_screen,
        )
        self.sub_banner.add_widget(self.sub_action_btn)
        self.top_rack.add_widget(self.sub_banner)
        root_box.add_widget(self.top_rack)

        # ==========================================================
        # БЛОК 2 (СРЕДНИЙ): СВЕДЕНИЯ ОБ АККАУНТЕ И ОПЛАТАХ (2x2)
        # ==========================================================
        self.mid_rack = StudioProfileRackBox(preset="MID", size_hint=(1, 0.25))
        meta_grid = MDGridLayout(
            cols=2,
            rows=2,
            size_hint=(1, 1),
            spacing=dp(6),
        )

        self.cell_reg = StudioProfileMetaCell("Регистрация", "—", icon_name="calendar-account")
        self.cell_trial = StudioProfileMetaCell("Пробный период", "—", icon_name="timer-sand")
        self.cell_promo = StudioProfileMetaCell("Промокод", "Не применён", icon_name="ticket-percent")
        self.cell_payment = StudioProfileMetaCell("Последняя оплата", "Нет платежей", icon_name="credit-card-check")

        meta_grid.add_widget(self.cell_reg)
        meta_grid.add_widget(self.cell_trial)
        meta_grid.add_widget(self.cell_promo)
        meta_grid.add_widget(self.cell_payment)
        self.mid_rack.add_widget(meta_grid)
        root_box.add_widget(self.mid_rack)

        # ==========================================================
        # БЛОК 3 (НИЖНИЙ): БЕЗОПАСНОСТЬ И УПРАВЛЕНИЕ АККАУНТОМ
        # ==========================================================
        self.bot_rack = StudioProfileRackBox(preset="BOT", size_hint=(1, 0.40))

        # Строка 1: смена логина
        login_row = MDBoxLayout(orientation='horizontal', size_hint=(1, 0.32), spacing=dp(6))
        self.login_input = StudioProfileInputWell(
            icon_name="account-edit-outline",
            hint_text="Новый логин (3–32 симв.)",
            size_hint=(1, 1),
        )
        self.save_login_btn = StudioProfileHardwareButton(
            text="Ник",
            icon_name="check",
            variant="neutral",
            size_hint=(None, 1),
            width=dp(62),
            on_release=self._on_change_username,
        )
        login_row.add_widget(self.login_input)
        login_row.add_widget(self.save_login_btn)

        # Строка 2: смена пароля
        pass_row = MDBoxLayout(orientation='horizontal', size_hint=(1, 0.32), spacing=dp(5))
        self.old_pass_input = StudioProfileInputWell(
            icon_name="lock-outline",
            hint_text="Текущий пароль",
            password=True,
            size_hint=(0.50, 1),
        )
        self.new_pass_input = StudioProfileInputWell(
            icon_name="key-variant",
            hint_text="Новый пароль",
            password=True,
            size_hint=(0.50, 1),
        )
        self.save_pass_btn = StudioProfileHardwareButton(
            text="Пароль",
            icon_name="shield-check-outline",
            variant="neutral",
            size_hint=(None, 1),
            width=dp(62),
            on_release=self._on_change_password,
        )
        pass_row.add_widget(self.old_pass_input)
        pass_row.add_widget(self.new_pass_input)
        pass_row.add_widget(self.save_pass_btn)

        self.bot_divider = StudioProfileDivider()

        # Строка 3: Выход и Удаление аккаунта
        actions_row = MDBoxLayout(
            orientation='horizontal',
            size_hint=(1, 0.32),
            spacing=dp(8),
        )
        self.logout_btn = StudioProfileHardwareButton(
            text="Выйти",
            icon_name="logout",
            variant="neutral",
            size_hint=(0.42, 1),
            on_release=self._on_logout,
        )
        self.delete_btn = StudioProfileHardwareButton(
            text="Удалить аккаунт",
            icon_name="delete-outline",
            variant="danger",
            size_hint=(0.58, 1),
            on_release=self._on_delete_account_tap,
        )
        actions_row.add_widget(self.logout_btn)
        actions_row.add_widget(self.delete_btn)

        self.bot_rack.add_widget(login_row)
        self.bot_rack.add_widget(pass_row)
        self.bot_rack.add_widget(self.bot_divider)
        self.bot_rack.add_widget(actions_row)
        root_box.add_widget(self.bot_rack)

        self.add_widget(root_box)

    # ============ СИНХРОНИЗАЦИЯ ХОЛСТА ============

    def _sync_avatar_ring(self, *args):
        self._av_glow_el.pos = self.avatar_frame.pos
        self._av_glow_el.size = self.avatar_frame.size
        r = min(self.avatar_frame.width, self.avatar_frame.height) * 0.5 - dp(1)
        self._av_rim_line.circle = (self.avatar_frame.center_x, self.avatar_frame.center_y, max(r, dp(10)))

    def _sync_sub_banner(self, *args):
        self._sub_bg_rect.pos = self.sub_banner.pos
        self._sub_bg_rect.size = self.sub_banner.size
        self._sub_bd_line.rounded_rectangle = (
            self.sub_banner.x,
            self.sub_banner.y,
            self.sub_banner.width,
            self.sub_banner.height,
            dp(9),
        )

    # ============ ЖИЗНЕННЫЙ ЦИКЛ И ТЕМА ============

    def on_pre_enter(self):
        if not api.is_authenticated():
            logger.info("Не авторизован, возвращаемся на home и открываем окно входа")
            app = MDApp.get_running_app()
            if self.manager:
                self.manager.current = 'home'
            if app and hasattr(app, 'open_profile'):
                Clock.schedule_once(lambda dt: app.open_profile(), 0.15)
            return
        return super().on_pre_enter()

    def on_enter(self):
        if not api.is_authenticated():
            return
        self._reset_delete_arm()
        self._update_screen_background()
        self._refresh_avatar()
        self._apply_theme_colors()
        self._attach_sub_listener()
        self._render_subscription_state()
        self._load_profile_data()

    def on_leave(self):
        self._reset_delete_arm()
        self._detach_sub_listener()

    def on_theme_change(self, *args):
        self._update_screen_background()
        self._apply_theme_colors()

    def update_theme_colors(self):
        self._update_screen_background()
        self._apply_theme_colors()

    def update_language(self):
        pass

    def _attach_sub_listener(self):
        if not self._sub_listener_attached:
            subscription_state.add_listener(self._on_sub_state_changed)
            self._sub_listener_attached = True

    def _detach_sub_listener(self):
        if self._sub_listener_attached:
            subscription_state.remove_listener(self._on_sub_state_changed)
            self._sub_listener_attached = False

    def _on_sub_state_changed(self, *args):
        self._render_subscription_state()

    def _refresh_avatar(self):
        try:
            avatar_id = getattr(settings_state, "avatar", None) or getattr(settings_state, "avatar_id", 1)
            tex = load_avatar_texture(avatar_id)
            if tex:
                self.avatar_img.texture = tex
        except Exception as e:
            logger.error(f"Ошибка загрузки аватара в профиле: {e}")

    def _apply_theme_colors(self):
        pal = get_profile_palette(settings_state.theme)

        for rack in (self.top_rack, self.mid_rack, self.bot_rack):
            rack.update_theme_colors()
        self.bot_divider._redraw()
        for cell in (self.cell_reg, self.cell_trial, self.cell_promo, self.cell_payment):
            cell.update_theme_colors()
        for inp in (self.login_input, self.old_pass_input, self.new_pass_input):
            inp.update_theme_colors()
        for btn in (self.sub_action_btn, self.save_login_btn, self.save_pass_btn, self.logout_btn, self.delete_btn):
            btn.update_theme_colors()

        self.username_lbl.color = pal["text_primary"]
        self.email_lbl.color = pal["text_secondary"]
        self.stats_lbl.color = pal["text_secondary"]
        self.role_badge.color = pal["accent"]

        ac = pal["accent"]
        self._av_glow_col.rgba = (ac[0], ac[1], ac[2], 0.20)
        self._av_rim_col.rgba = (ac[0], ac[1], ac[2], 0.85)
        self._render_subscription_state()

    def _reset_profile_fields(self):
        """Очищает отображаемые данные профиля при выходе или удалении аккаунта."""
        self.summary = None
        self.username_lbl.text = "Загрузка..."
        self.email_lbl.text = "—"
        self.role_badge.text = "USER"
        self.stats_lbl.text = "Избранное: 0  •  Просмотры: 0"

        self.cell_reg.set_value("—")
        self.cell_trial.set_value("—")
        self.cell_promo.set_value("Не применён")
        self.cell_payment.set_value("Нет платежей")

        self.login_input.text = ""
        self.old_pass_input.text = ""
        self.new_pass_input.text = ""

    # ============ ЗАГРУЗКА ДАННЫХ ПРОФИЛЯ ============

    def _load_profile_data(self):
        if not api.is_authenticated():
            return

        cached_user = getattr(api, "user_data", None)
        if isinstance(cached_user, dict):
            self._apply_user_dict(cached_user)

        api.get_profile_summary(
            on_success=self._on_summary_loaded,
            on_failure=self._on_summary_failed,
        )

    def _on_summary_loaded(self, data):
        if not isinstance(data, dict) or data.get("error"):
            api.get_current_user(
                on_success=self._on_me_fallback,
                on_failure=self._on_summary_failed,
            )
            return

        self.summary = data
        self._apply_user_dict(data)

        stats = data.get("stats") if isinstance(data.get("stats"), dict) else {}
        fav_count = int(stats.get("favorites_count", 0) or 0)
        views_count = int(stats.get("viewed_songs_count", 0) or 0)
        self.stats_lbl.text = f"Избранное: {fav_count}  •  Просмотры: {views_count}"

        self.cell_reg.set_value(
            _fmt_date(data.get("created_at"), with_time=False, default="Неизвестно")
        )

        sub_info = data.get("subscription") if isinstance(data.get("subscription"), dict) else {}

        trial_end = sub_info.get("trial_end_date")
        if sub_info.get("is_trial_active"):
            self.cell_trial.set_value(
                f"до {_fmt_date(trial_end, with_time=False)}" if trial_end else "Активен"
            )
        elif trial_end:
            self.cell_trial.set_value(f"до {_fmt_date(trial_end, with_time=False)}")
        else:
            self.cell_trial.set_value("Завершён / нет")

        promo_info = data.get("last_promo")
        if isinstance(promo_info, dict):
            code = promo_info.get("code") or "Активирован"
            days = promo_info.get("days_added") or 0
            suffix = f" +{days} дн." if days else ""
            self.cell_promo.set_value(f"{code}{suffix}")
        else:
            self.cell_promo.set_value("Не применён")

        last_pay = data.get("last_payment")
        if isinstance(last_pay, dict):
            amount = last_pay.get("amount_rub")
            plan = last_pay.get("plan_title") or last_pay.get("plan_id") or ""
            if amount is not None and plan:
                self.cell_payment.set_value(f"{amount} ₽ · {plan}")
            elif amount is not None:
                self.cell_payment.set_value(f"{amount} ₽")
            else:
                paid_at = _fmt_date(last_pay.get("paid_at"), with_time=False, default="")
                self.cell_payment.set_value(paid_at or "Оплачено")
        else:
            self.cell_payment.set_value("Нет платежей")

        if sub_info and hasattr(subscription_state, "update_from_dict"):
            try:
                subscription_state.update_from_dict(sub_info)
            except Exception as e:
                logger.warning(f"subscription_state.update_from_dict: {e}")

        self._render_subscription_state(sub_override=sub_info)

    def _on_summary_failed(self, _req=None, error=None):
        error_msg = str(error or "")
        logger.warning(f"Не удалось загрузить сводку профиля: {error_msg}")
        if 'Not authenticated' in error_msg or 'Invalid token' in error_msg or '401' in error_msg:
            self._finish_logout_and_open_auth("Сессия истекла. Пожалуйста, войдите снова.", is_warning=True)
            return
        api.get_current_user(
            on_success=self._on_me_fallback,
            on_failure=lambda _r, _e: None,
        )

    def _on_me_fallback(self, data):
        if isinstance(data, dict):
            self._apply_user_dict(data)
            self.cell_reg.set_value(_fmt_date(data.get("created_at"), default="—"))

    def _apply_user_dict(self, user_data):
        username = user_data.get("username") or "Музыкант"
        email = user_data.get("email") or "Почта не указана"
        is_admin = (user_data.get("role") == "admin") or bool(user_data.get("is_admin"))

        self.username_lbl.text = username
        self.email_lbl.text = email
        self.role_badge.text = (
            "ADMIN" if is_admin
            else "PRO" if getattr(subscription_state, "has_access", False)
            else "USER"
        )

    def _render_subscription_state(self, sub_override=None):
        pal = get_profile_palette(settings_state.theme)
        sub_dict = sub_override if isinstance(sub_override, dict) else {}
        has_access = bool(
            sub_dict.get("is_active")
            if "is_active" in sub_dict
            else getattr(subscription_state, "has_access", False)
        )
        is_trial = bool(
            sub_dict.get("is_trial_active")
            if "is_trial_active" in sub_dict
            else getattr(subscription_state, "is_trial", False)
        )
        expires_at = (
            sub_dict.get("subscription_end_date")
            or sub_dict.get("trial_end_date")
            or getattr(subscription_state, "expires_at", None)
            or getattr(subscription_state, "subscription_end_date", None)
            or getattr(subscription_state, "trial_ends_at", None)
        )
        plan_name = getattr(subscription_state, "plan_name", None)
        is_admin = bool(sub_dict.get("is_admin")) or (
            isinstance(getattr(api, "user_data", None), dict)
            and api.user_data.get("role") == "admin"
        )

        if has_access:
            ac = pal["accent"]
            self._sub_bg_col.rgba = (ac[0], ac[1], ac[2], 0.14)
            self._sub_bd_col.rgba = (ac[0], ac[1], ac[2], 0.50)
            self.sub_icon.icon = "crown"
            self.sub_icon.text_color = ac
            self.sub_icon.icon_color = ac
            self.sub_title_lbl.color = pal["text_primary"]
            self.sub_detail_lbl.color = pal["text_secondary"]

            if is_admin:
                self.sub_title_lbl.text = "БЕЗЛИМИТНЫЙ ДОСТУП"
                self.sub_detail_lbl.text = "Полные права администратора"
            elif is_trial:
                self.sub_title_lbl.text = "ПРОБНЫЙ ДОСТУП"
                exp_str = _fmt_date(expires_at, with_time=False, default="")
                self.sub_detail_lbl.text = f"Действует до {exp_str}" if exp_str else "Ознакомительный период"
            else:
                label = str(plan_name).upper() if plan_name else "PREMIUM"
                self.sub_title_lbl.text = f"ТАРИФ: {label}"
                exp_str = _fmt_date(expires_at, with_time=False, default="")
                self.sub_detail_lbl.text = f"Действует до {exp_str}" if exp_str else "Полный доступ ко всем функциям"

            self.sub_action_btn.text = "Продлить"
        else:
            wn = pal["warning"]
            self._sub_bg_col.rgba = (wn[0], wn[1], wn[2], 0.14)
            self._sub_bd_col.rgba = (wn[0], wn[1], wn[2], 0.50)
            self.sub_icon.icon = "crown-off-outline"
            self.sub_icon.text_color = wn
            self.sub_icon.icon_color = wn
            self.sub_title_lbl.color = pal["text_primary"]
            self.sub_detail_lbl.color = pal["text_secondary"]
            self.sub_title_lbl.text = "ПОДПИСКА НЕ АКТИВНА"
            self.sub_detail_lbl.text = "Оформите доступ для снятия ограничений"
            self.sub_action_btn.text = "Оформить"

    # ============ ДЕЙСТВИЯ ПОЛЬЗОВАТЕЛЯ ============

    def _open_subscription_screen(self, *args):
        if self.manager and self.manager.has_screen("paywall"):
            self.manager.current = "paywall"
            return

        app = MDApp.get_running_app()
        if app and hasattr(app, "root") and hasattr(app.root, "switch_screen"):
            app.root.switch_screen("subscription")
        elif self.manager and self.manager.has_screen("subscription"):
            self.manager.current = "subscription"
        else:
            notify.warning("Экран оплаты временно недоступен")

    def _on_change_username(self, *args):
        new_username = self.login_input.text.strip()
        if len(new_username) < 3 or len(new_username) > 32:
            notify.warning("Логин должен быть от 3 до 32 символов")
            return

        self.save_login_btn.disabled = True
        api.change_username(
            new_username,
            on_success=self._on_username_updated,
            on_failure=self._on_username_failed,
        )

    def _on_username_updated(self, data):
        self.save_login_btn.disabled = False
        new_name = (data or {}).get("new_username") or self.login_input.text.strip()
        self.username_lbl.text = new_name
        self.login_input.text = ""
        if isinstance(getattr(api, "user_data", None), dict):
            api.user_data["username"] = new_name
        app = MDApp.get_running_app()
        if app and hasattr(app, "sidebar"):
            try:
                app.sidebar.update_user_info()
            except Exception:
                pass
        notify.success("Никнейм обновлён")

    def _on_username_failed(self, _req=None, error=None):
        self.save_login_btn.disabled = False
        notify.error(str(error or "Не удалось изменить логин"))

    def _on_change_password(self, *args):
        old_pw = self.old_pass_input.text
        new_pw = self.new_pass_input.text
        if not old_pw or not new_pw:
            notify.warning("Заполните текущий и новый пароль")
            return
        if len(new_pw) < 6:
            notify.warning("Новый пароль должен быть не короче 6 символов")
            return

        self.save_pass_btn.disabled = True
        api.change_password(
            old_pw, new_pw,
            on_success=self._on_password_updated,
            on_failure=self._on_password_failed,
        )

    def _on_password_updated(self, _data):
        self.save_pass_btn.disabled = False
        self.old_pass_input.text = ""
        self.new_pass_input.text = ""
        notify.success("Пароль успешно изменён")

    def _on_password_failed(self, _req=None, error=None):
        self.save_pass_btn.disabled = False
        notify.error(str(error or "Ошибка смены пароля"))

    # ============ ВЫХОД ИЗ АККАУНТА И ОТКРЫТИЕ ОКНА АВТОРИЗАЦИИ ============

    def _finish_logout_and_open_auth(self, message="Вы вышли из аккаунта", is_warning=False):
        """Полная очистка сессии и переход на окно авторизации (как в рабочем профиле)."""
        if hasattr(api, "_clear_tokens"):
            api._clear_tokens()
        api.user_data = None
        try:
            subscription_state.reset()
        except Exception:
            pass

        self._reset_profile_fields()

        if is_warning:
            notify.warning(message)
        else:
            notify.success(message)

        app = MDApp.get_running_app()
        if app and hasattr(app, "_on_logout_done"):
            try:
                app._on_logout_done()
            except Exception as e:
                logger.error(f"Ошибка в _on_logout_done: {e}")

        if self.manager:
            if self.manager.has_screen("home"):
                self.manager.current = "home"
            elif self.manager.has_screen("songs"):
                self.manager.current = "songs"

        if app and hasattr(app, "open_profile"):
            Clock.schedule_once(lambda dt: app.open_profile(), 0.35)

    def _on_logout(self, *args):
        self.logout_btn.disabled = True

        def on_logout_success(_result=None):
            self.logout_btn.disabled = False
            self._finish_logout_and_open_auth("Вы вышли из аккаунта")

        def on_logout_failure(_req=None, error=None):
            self.logout_btn.disabled = False
            logger.error(f"Ошибка выхода на сервере: {error}")
            # Даже если токен уже истёк на сервере, локально разлогиниваем и открываем вход
            self._finish_logout_and_open_auth("Вы вышли из аккаунта")

        api.logout(
            on_success=on_logout_success,
            on_failure=on_logout_failure,
        )

    # ============ ДВУХЭТАПНОЕ УДАЛЕНИЕ ============

    def _on_delete_account_tap(self, *args):
        if not self._delete_armed:
            self._delete_armed = True
            self.delete_btn.text = "Точно удалить?"
            self.delete_btn.icon_name = "alert-octagon"
            notify.warning("Нажмите ещё раз в течение 5 сек. для удаления аккаунта")
            if self._delete_reset_ev:
                self._delete_reset_ev.cancel()
            self._delete_reset_ev = Clock.schedule_once(lambda dt: self._reset_delete_arm(), 5.0)
            return

        self._reset_delete_arm()
        self.delete_btn.disabled = True
        api.delete_account(
            on_success=self._on_account_deleted,
            on_failure=self._on_account_delete_failed,
        )

    def _reset_delete_arm(self):
        self._delete_armed = False
        if self._delete_reset_ev:
            self._delete_reset_ev.cancel()
            self._delete_reset_ev = None
        if hasattr(self, "delete_btn"):
            self.delete_btn.text = "Удалить аккаунт"
            self.delete_btn.icon_name = "delete-outline"

    def _on_account_deleted(self, _data):
        self.delete_btn.disabled = False
        self._finish_logout_and_open_auth("Аккаунт удалён")

    def _on_account_delete_failed(self, _req=None, error=None):
        self.delete_btn.disabled = False
        notify.error(str(error or "Не удалось удалить аккаунт"))