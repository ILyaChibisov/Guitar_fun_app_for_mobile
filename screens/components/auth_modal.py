# screens/components/auth_modal.py
import re

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.modalview import ModalView
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDFlatButton, MDRaisedButton
from kivymd.uix.dialog import MDDialog
from kivymd.uix.label import MDLabel
from kivymd.uix.textfield import MDTextField

from api.client import api
from auth_utils.auth_widget import (
    AuthLanguagePager,
    StudioAuthActionButton,
    StudioAuthInput,
    StudioAuthPanel,
    get_auth_theme_palette,
)
from config.logger_config import get_logger
from config.theme import theme
from state.settings_state import settings_state
from utils.localization import get_text
from utils.notifications import notify

logger = get_logger("AuthModal")


class _LinkButton(ButtonBehavior, MDLabel):
    """Аккуратная текстовая кнопка (Зарегистрироваться / Забыли пароль?)."""

    def __init__(self, on_press_cb=None, **kwargs):
        super().__init__(**kwargs)
        self._cb = on_press_cb

    def on_release(self):
        if self._cb:
            self._cb()


class AuthModal(ModalView):
    """
    Студийное всплывающее окно авторизации и регистрации.
    Полностью совместимо с ModalView, on_close, on_login_success и всеми 3 темами.
    """

    def __init__(self, parent_screen=None, on_close=None, on_login_success=None, **kwargs):
        super().__init__(
            size_hint=(1, 1),
            auto_dismiss=False,
            background_color=(0, 0, 0, 0.38),
            background="",
            **kwargs,
        )

        self.parent_screen = parent_screen
        self.on_close_callback = on_close
        self.on_login_success_callback = on_login_success
        self._is_login_mode = True

        root_anchor = AnchorLayout(
            anchor_x="center",
            anchor_y="center",
            size_hint=(1, 1),
            padding=[dp(18), dp(24), dp(18), dp(24)],
        )

        # --- СТУДИЙНАЯ РЭКОВАЯ ПАНЕЛЬ ---
        self.card = StudioAuthPanel()
        self.card.size_hint = (1, None)
        self.card.height = dp(410)

        # --- ВЕРХНЯЯ ПАНЕЛЬ: ПЕРЕКЛЮЧАТЕЛЬ 3D-ФЛАГОВ ЯЗЫКОВ ---
        top_bar = AnchorLayout(
            anchor_x="center",
            anchor_y="center",
            size_hint_y=None,
            height=dp(36),
        )
        self.lang_pager = AuthLanguagePager(on_lang_changed=self._on_language_change)
        top_bar.add_widget(self.lang_pager)
        self.card.add_widget(top_bar)

        # --- ЗАГОЛОВОК "ДОБРО ПОЖАЛОВАТЬ!" ---
        self.title_label = MDLabel(
            text=get_text("welcome", "Добро пожаловать!"),
            font_size=sp(21),
            halign="center",
            valign="middle",
            size_hint_y=None,
            height=dp(34),
            theme_text_color="Custom",
            bold=True,
        )
        self.card.add_widget(self.title_label)

        # --- ЛЕЙБЛ ОШИБКИ ---
        self.error_label = MDLabel(
            text="",
            font_size=sp(13),
            halign="center",
            valign="middle",
            size_hint_y=None,
            height=dp(20),
            theme_text_color="Custom",
            text_color=[1, 0.35, 0.35, 1],
            opacity=0,
            bold=True,
        )
        self.card.add_widget(self.error_label)

        # --- ФОРМА ---
        self.form_box = MDBoxLayout(
            orientation="vertical",
            spacing=dp(8),
            size_hint_y=None,
            adaptive_height=True,
        )

        # 1. Email / Логин
        self.email_field = StudioAuthInput(
            hint_text=get_text("email_or_login", "Email или Логин"),
            icon_name="account-outline",
            on_validate=self._on_action_press,
        )
        self.form_box.add_widget(self.email_field)

        # 2. Логин (для регистрации)
        self.username_field = StudioAuthInput(
            hint_text=get_text("create_login", "Придумайте логин"),
            icon_name="account-plus-outline",
            opacity=0,
            disabled=True,
            on_validate=self._on_action_press,
        )
        self.username_field.height = 0
        self.form_box.add_widget(self.username_field)

        # 3. Пароль
        self.password_field = StudioAuthInput(
            hint_text=get_text("password_hint", "Пароль (мин. 6 символов)"),
            icon_name="lock-outline",
            password=True,
            on_validate=self._on_action_press,
        )
        self.form_box.add_widget(self.password_field)

        # 4. Подтверждение пароля
        self.confirm_field = StudioAuthInput(
            hint_text=get_text("repeat_password", "Повторите пароль"),
            icon_name="lock-check-outline",
            password=True,
            opacity=0,
            disabled=True,
            on_validate=self._on_action_press,
        )
        self.confirm_field.height = 0
        self.form_box.add_widget(self.confirm_field)

        self.card.add_widget(self.form_box)

        # --- АППАРАТНАЯ КНОПКА ДЕЙСТВИЯ ---
        self.action_btn = StudioAuthActionButton(
            text=get_text("login", "Войти"),
            on_release=self._on_action_press,
        )
        self.card.add_widget(self.action_btn)

        # --- КНОПКА "ЗАБЫЛИ ПАРОЛЬ?" ---
        self.forgot_btn = _LinkButton(
            text=get_text("forgot_password", "Забыли пароль?"),
            font_size=sp(13),
            halign="center",
            valign="middle",
            size_hint=(1, None),
            height=dp(24),
            theme_text_color="Custom",
            on_press_cb=lambda: self._show_forgot_password(None),
        )
        self.card.add_widget(self.forgot_btn)

        # --- ПЕРЕКЛЮЧАТЕЛЬ РЕЖИМА ---
        self.switch_btn = _LinkButton(
            text=get_text("register", "Зарегистрироваться"),
            font_size=sp(14),
            bold=True,
            halign="center",
            valign="middle",
            size_hint=(1, None),
            height=dp(28),
            theme_text_color="Custom",
            on_press_cb=self._toggle_mode,
        )
        self.card.add_widget(self.switch_btn)

        root_anchor.add_widget(self.card)
        self.add_widget(root_anchor)

        self.update_theme_colors()
        self.update_language()

    def _reset_form_fields(self):
        """Полностью очищает поля ввода и сбрасывает режим на Вход."""
        self._clear_error()
        self.email_field.text = ""
        self.username_field.text = ""
        self.password_field.text = ""
        self.confirm_field.text = ""
        self.action_btn.disabled = False

        if not self._is_login_mode:
            self._is_login_mode = True
            self.forgot_btn.opacity = 1
            self.forgot_btn.disabled = False
            self.forgot_btn.height = dp(24)

            self.username_field.opacity = 0
            self.username_field.disabled = True
            self.username_field.height = 0

            self.confirm_field.opacity = 0
            self.confirm_field.disabled = True
            self.confirm_field.height = 0
            self.card.height = dp(410)

    def on_open(self):
        self._reset_form_fields()
        self.lang_pager.sync_from_settings()
        self.update_theme_colors()
        self.update_language()

    def dismiss(self, *largs, **kwargs):
        # Разрешаем закрытие модального окна только после успешной авторизации
        if not api.is_authenticated():
            return
        super().dismiss(*largs, **kwargs)

    def _close_modal(self, *args):
        self.dismiss()
        if self.on_close_callback:
            self.on_close_callback()

    def update_theme_colors(self):
        theme_id = settings_state.theme
        pal = get_auth_theme_palette(theme_id)

        self.background_color = (0, 0, 0, 0.28) if theme_id == "light" else (0, 0, 0, 0.38)
        self.card.update_theme_colors()
        self.lang_pager.update_theme_colors()
        self.title_label.text_color = pal["text_primary"]

        self.email_field.update_theme_colors()
        self.username_field.update_theme_colors()
        self.password_field.update_theme_colors()
        self.confirm_field.update_theme_colors()
        self.action_btn.update_theme_colors()

        self.forgot_btn.text_color = pal["text_secondary"]
        self.switch_btn.text_color = pal["accent"]

    def update_language(self):
        self.lang_pager.sync_from_settings()
        self.username_field.hint_text = get_text("create_login", "Придумайте логин")
        self.password_field.hint_text = get_text("password_hint", "Пароль (мин. 6 символов)")
        self.confirm_field.hint_text = get_text("repeat_password", "Повторите пароль")
        self.forgot_btn.text = get_text("forgot_password", "Забыли пароль?")

        if self._is_login_mode:
            self.title_label.text = get_text("welcome", "Добро пожаловать!")
            self.email_field.hint_text = get_text("email_or_login", "Email или Логин")
            self.action_btn.text = get_text("login", "Войти")
            self.switch_btn.text = get_text("register", "Зарегистрироваться")
        else:
            self.title_label.text = get_text("create_account", "Создать аккаунт")
            self.email_field.hint_text = "Email"
            self.action_btn.text = get_text("register", "Зарегистрироваться")
            self.switch_btn.text = get_text("login", "Войти")

    def _show_error(self, text):
        self.error_label.text = text
        self.error_label.opacity = 1 if text else 0

    def _clear_error(self):
        self.error_label.text = ""
        self.error_label.opacity = 0

    def _on_language_change(self, lang_code):
        self.update_language()
        app = MDApp.get_running_app()
        if app and hasattr(app, "apply_language"):
            app.apply_language(lang_code)
        notify.info(f"{get_text('language', 'Язык')}: {lang_code.upper()}")

    def _toggle_mode(self, *args):
        self._clear_error()
        self._is_login_mode = not self._is_login_mode

        if self._is_login_mode:
            self.forgot_btn.opacity = 1
            self.forgot_btn.disabled = False
            self.forgot_btn.height = dp(24)

            self.username_field.opacity = 0
            self.username_field.disabled = True
            self.username_field.height = 0

            self.confirm_field.opacity = 0
            self.confirm_field.disabled = True
            self.confirm_field.height = 0
            new_height = dp(410)
        else:
            self.forgot_btn.opacity = 0
            self.forgot_btn.disabled = True
            self.forgot_btn.height = 0

            self.username_field.opacity = 1
            self.username_field.disabled = False
            self.username_field.height = dp(48)

            self.confirm_field.opacity = 1
            self.confirm_field.disabled = False
            self.confirm_field.height = dp(48)
            new_height = dp(494)

        self.email_field.text = ""
        self.username_field.text = ""
        self.password_field.text = ""
        self.confirm_field.text = ""

        self.update_language()
        Animation(height=new_height, duration=0.2, t="out_quad").start(self.card)

    def _on_action_press(self, *args):
        self._clear_error()
        email = self.email_field.text.strip()
        password = self.password_field.text

        if not email or not password:
            self._show_error(get_text("fill_all_fields", "Заполните все поля"))
            return

        if self._is_login_mode:
            self._do_login(email, password)
        else:
            username = self.username_field.text.strip()
            if not username or len(username) < 3:
                self._show_error("Логин должен быть не менее 3 символов")
                return
            if not re.match(r"[^@]+@[^@]+.[^@]+", email):
                self._show_error("Введите корректный Email")
                return
            if len(password) < 6:
                self._show_error("Пароль должен быть не менее 6 символов")
                return
            confirm = self.confirm_field.text
            if password != confirm:
                self._show_error("Пароли не совпадают")
                return
            self._do_register(username, email, password)

    # ============ ЛОГИКА ВХОДА ============

    def _do_login(self, username, password):
        self.action_btn.text = "Вход..."
        self.action_btn.disabled = True

        api.login(
            username=username,
            password=password,
            on_success=self._on_login_success,
            on_failure=self._on_login_failure,
        )

    def _on_login_success(self, result):
        self.action_btn.text = get_text("login", "Войти")
        self.action_btn.disabled = False
        api.get_current_user(on_success=self._on_user_loaded)
        notify.success(get_text("login_success", "Вход выполнен успешно!"))
        logger.info("✅ Вход выполнен")

    def _on_user_loaded(self, user):
        api.user_data = user
        self._reset_form_fields()
        if self.on_login_success_callback:
            self.on_login_success_callback()
        self.dismiss()
        if self.on_close_callback:
            self.on_close_callback()

    def _on_login_failure(self, req, error):
        self.action_btn.text = get_text("login", "Войти")
        self.action_btn.disabled = False
        if "401" in str(error) or "Unauthorized" in str(error) or "Invalid credentials" in str(error):
            self._show_error("Неверный логин/Email или пароль")
        else:
            self._show_error("Ошибка входа. Проверьте интернет.")

    # ============ ЛОГИКА РЕГИСТРАЦИИ ============

    def _do_register(self, username, email, password):
        self.action_btn.text = "Отправка кода..."
        self.action_btn.disabled = True

        api.send_verification_code(
            email=email,
            on_success=lambda res: self._on_code_sent(username, email, password),
            on_failure=self._on_code_send_failure,
        )

    def _on_code_sent(self, username, email, password):
        self.action_btn.text = get_text("register", "Зарегистрироваться")
        self.action_btn.disabled = False
        self._clear_error()

        self.code_field = MDTextField(
            hint_text="Код из письма (4 цифры)",
            mode="fill",
            size_hint_y=None,
            height=dp(56),
            font_size=sp(20),
            halign="center",
            input_filter="int",
            max_text_length=4,
        )
        self.code_dialog = MDDialog(
            title="Проверьте почту",
            text=f"Мы отправили код на {email}.",
            type="custom",
            content_cls=self.code_field,
            buttons=[
                MDFlatButton(
                    text="Отмена",
                    on_release=lambda x: self.code_dialog.dismiss(),
                ),
                MDRaisedButton(
                    text="Подтвердить",
                    md_bg_color=theme.PRIMARY,
                    on_release=lambda x: self._verify_and_register(username, email, password),
                ),
            ],
        )
        self.code_dialog.open()

    def _verify_and_register(self, username, email, password):
        code = self.code_field.text.strip()
        if len(code) != 4:
            notify.warning("Введите 4-значный код")
            return

        self.code_dialog.dismiss()
        self.action_btn.text = "Создание аккаунта..."
        self.action_btn.disabled = True

        api.register_with_code(
            username=username,
            email=email,
            password=password,
            code=code,
            on_success=self._on_register_success,
            on_failure=self._on_register_failure,
        )

    def _on_register_success(self, result):
        self.action_btn.text = get_text("register", "Зарегистрироваться")
        self.action_btn.disabled = False
        api.get_current_user(on_success=lambda user: setattr(api, "user_data", user))

        success_label = MDLabel(
            text="Ваш аккаунт успешно создан!\nДобро пожаловать в GuitarFuns.",
            halign="center",
            theme_text_color="Custom",
            text_color=[1, 1, 1, 0.9],
            size_hint_y=None,
            height=dp(60),
        )
        self.success_dialog = MDDialog(
            title="Успешная регистрация! 🎸",
            type="custom",
            content_cls=success_label,
            buttons=[
                MDRaisedButton(
                    text="Поехали!",
                    md_bg_color=theme.PRIMARY,
                    on_release=self._close_on_success,
                ),
            ],
        )
        self.success_dialog.open()

    def _close_on_success(self, *args):
        self.success_dialog.dismiss()
        self._reset_form_fields()
        if self.on_login_success_callback:
            self.on_login_success_callback()
        self.dismiss()
        if self.on_close_callback:
            self.on_close_callback()

    def _on_register_failure(self, req, error):
        self.action_btn.text = get_text("register", "Зарегистрироваться")
        self.action_btn.disabled = False
        if "Email already exists" in str(error):
            self._show_error("Эта почта уже зарегистрирована")
        elif "Username already exists" in str(error):
            self._show_error("Этот логин уже занят")
        else:
            self._show_error(str(error))

    def _on_code_send_failure(self, req, error):
        self.action_btn.text = get_text("register", "Зарегистрироваться")
        self.action_btn.disabled = False
        if "Email already exists" in str(error):
            self._show_error("Эта почта уже зарегистрирована")
        else:
            self._show_error(str(error))

    # ============ ВОССТАНОВЛЕНИЕ ПАРОЛЯ ============

    def _show_forgot_password(self, instance):
        if not self._is_login_mode:
            return

        email_input = MDTextField(
            hint_text="Email или Логин",
            mode="fill",
            size_hint_y=None,
            height=dp(56),
        )

        def send_reset_code(btn):
            identifier = email_input.text.strip()
            if not identifier:
                notify.warning("Введите Email или Логин")
                return

            dialog.dismiss()

            def on_check_success(res):
                real_email = res.get("email")
                if not real_email:
                    notify.error("У пользователя не указан Email")
                    return

                api.send_verification_code(
                    email=real_email,
                    on_success=lambda r: self._on_reset_code_sent(real_email),
                    on_failure=lambda req, err: notify.error(f"Ошибка отправки: {err}"),
                )

            def on_check_failure(req, err):
                notify.error(str(err))

            api.check_user_exists(identifier, on_success=on_check_success, on_failure=on_check_failure)

        dialog = MDDialog(
            title="Восстановление пароля",
            text="Введите почту или логин, указанные при регистрации.",
            type="custom",
            content_cls=email_input,
            buttons=[
                MDFlatButton(text="Отмена", on_release=lambda x: dialog.dismiss()),
                MDRaisedButton(
                    text="Продолжить",
                    md_bg_color=theme.PRIMARY,
                    on_release=send_reset_code,
                ),
            ],
        )
        dialog.open()

    def _on_reset_code_sent(self, email):
        content = MDBoxLayout(
            orientation="vertical",
            spacing=dp(12),
            size_hint_y=None,
            height=dp(180),
        )
        code_input = MDTextField(
            hint_text="Код из письма (4 цифры)",
            mode="fill",
            size_hint_y=None,
            height=dp(50),
            input_filter="int",
            max_text_length=4,
        )
        new_password_input = MDTextField(
            hint_text="Новый пароль",
            mode="fill",
            password=True,
            size_hint_y=None,
            height=dp(50),
        )
        confirm_password_input = MDTextField(
            hint_text="Подтвердите новый пароль",
            mode="fill",
            password=True,
            size_hint_y=None,
            height=dp(50),
        )
        content.add_widget(code_input)
        content.add_widget(new_password_input)
        content.add_widget(confirm_password_input)

        def reset_password(btn):
            code = code_input.text.strip()
            new_pass = new_password_input.text
            confirm_pass = confirm_password_input.text

            if len(code) != 4:
                notify.warning("Введите 4-значный код")
                return
            if len(new_pass) < 6:
                notify.warning("Пароль должен быть не менее 6 символов")
                return
            if new_pass != confirm_pass:
                notify.warning("Пароли не совпадают")
                return

            def on_success(res):
                notify.success("Пароль успешно изменен! Войдите с новым паролем.")
                dialog.dismiss()

            def on_failure(req, err):
                notify.error(f"Ошибка: {err}")

            api.reset_password(
                email=email,
                code=code,
                new_password=new_pass,
                on_success=on_success,
                on_failure=on_failure,
            )

        dialog = MDDialog(
            title="Новый пароль",
            text=f"Введите код из письма и придумайте новый пароль для {email}.",
            type="custom",
            content_cls=content,
            buttons=[
                MDFlatButton(text="Отмена", on_release=lambda x: dialog.dismiss()),
                MDRaisedButton(
                    text="Изменить пароль",
                    md_bg_color=theme.PRIMARY,
                    on_release=reset_password,
                ),
            ],
        )
        dialog.open()

    def on_dismiss(self):
        self._reset_form_fields()