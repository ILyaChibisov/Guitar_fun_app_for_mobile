# screens/components/auth_modal.py
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.modalview import ModalView
from kivy.uix.widget import Widget
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDIcon, MDLabel

from api.client import api
from auth_utils.auth_widget import (
    AuthLanguagePager,
    StudioAuthActionButton,
    StudioAuthInput,
    StudioAuthPanel,
    get_auth_theme_palette,
)
from config.logger_config import get_logger
from localization import get_text
from state.settings_state import settings_state as settings_manager

logger = get_logger("AuthModal")


class AuthModal(ModalView):
    """Студийное модальное окно входа, регистрации и восстановления доступа."""

    MODE_LOGIN = "login"
    MODE_REGISTER = "register"
    MODE_FORGOT = "forgot"

    def __init__(self, parent_screen=None, on_close=None, on_login_success=None, **kwargs):
        super().__init__(**kwargs)
        self.parent_screen = parent_screen
        self.on_close = on_close
        self.on_login_success = on_login_success
        self.mode = self.MODE_LOGIN
        self._code_sent = False
        self._is_loading = False

        self.size_hint = (None, None)
        self.background = ""
        self.background_color = [0, 0, 0, 0]
        self.overlay_color = [0, 0, 0, 0.74]
        self.auto_dismiss = False

        # Внешний контейнер: [переключатель языка] -> [рэковая рамка] -> [уведомления под рамкой]
        self.wrapper = MDBoxLayout(
            orientation="vertical",
            size_hint=(1, None),
            adaptive_height=True,
            spacing=dp(10),
        )

        # 1. Пагинация языков НАД рамкой (только на вкладке авторизации)
        self.lang_bar = AnchorLayout(
            anchor_x="center",
            anchor_y="center",
            size_hint=(1, None),
            height=dp(34),
        )
        self.lang_pager = AuthLanguagePager(on_lang_changed=self._on_language_changed)
        self.lang_bar.add_widget(self.lang_pager)
        self.wrapper.add_widget(self.lang_bar)

        # 2. Основная студийная рамка
        self.panel = StudioAuthPanel(size_hint=(1, None), adaptive_height=True)
        self.panel.spacing = dp(10)

        # Заголовок по центру ("Авторизация" / "Регистрация" / "Восстановление доступа")
        title_row = MDBoxLayout(
            orientation="horizontal",
            size_hint=(1, None),
            height=dp(28),
            spacing=dp(8),
        )
        title_row.add_widget(Widget(size_hint_x=1))
        self.title_icon = MDIcon(
            icon="shield-account-outline",
            font_size=sp(20),
            size_hint=(None, None),
            size=(dp(22), dp(22)),
            pos_hint={"center_y": 0.5},
            halign="center",
            valign="middle",
            theme_text_color="Custom",
        )
        self.title_label = MDLabel(
            text=get_text("auth_title_login", "Авторизация"),
            font_size=sp(17.5),
            bold=True,
            max_lines=1,
            halign="center",
            valign="middle",
            size_hint=(None, 1),
            adaptive_width=True,
            theme_text_color="Custom",
        )
        title_row.add_widget(self.title_icon)
        title_row.add_widget(self.title_label)
        title_row.add_widget(Widget(size_hint_x=1))
        self.panel.add_widget(title_row)

        # Выразительный отступ после заголовка "Авторизация"
        self.panel.add_widget(Widget(size_hint=(1, None), height=dp(6)))

        # Поля ввода (высота 44dp)
        self.login_input = StudioAuthInput(
            hint_text=get_text("auth_login_or_email_hint", "Логин или Email"),
            icon_name="account-outline",
            on_validate=lambda *_: self._submit(),
        )
        self.login_input.height = dp(44)
        self.panel.add_widget(self.login_input)

        self.email_input = StudioAuthInput(
            hint_text=get_text("auth_email_hint", "Email"),
            icon_name="email-outline",
            on_validate=lambda *_: self._submit(),
        )
        self.email_input.height = dp(44)

        self.password_input = StudioAuthInput(
            hint_text=get_text("auth_password_hint", "Пароль"),
            icon_name="lock-outline",
            password=True,
            on_validate=lambda *_: self._submit(),
        )
        self.password_input.height = dp(44)
        self.panel.add_widget(self.password_input)

        self.confirm_password_input = StudioAuthInput(
            hint_text=get_text("auth_password_confirm_hint", "Повторите пароль"),
            icon_name="lock-check-outline",
            password=True,
            on_validate=lambda *_: self._submit(),
        )
        self.confirm_password_input.height = dp(44)

        self.code_input = StudioAuthInput(
            hint_text=get_text("auth_code_hint", "Код из письма"),
            icon_name="numeric",
            on_validate=lambda *_: self._submit(),
        )
        self.code_input.height = dp(44)

        # Выразительный отступ после полей ввода перед кнопками
        self.fields_bottom_spacer = Widget(size_hint=(1, None), height=dp(8))
        self.panel.add_widget(self.fields_bottom_spacer)

        # Кнопки столбиком (по 1 в ряд) разной толщины:
        self.submit_btn = StudioAuthActionButton(
            text=get_text("auth_btn_login", "Войти"),
            on_release=lambda *_: self._submit(),
        )
        self.submit_btn.height = dp(46)
        self.panel.add_widget(self.submit_btn)

        self.reg_mode_btn = StudioAuthActionButton(
            text=get_text("auth_btn_register_tab", "Регистрация"),
            on_release=self._on_primary_switch,
        )
        self.reg_mode_btn.height = dp(35)
        self.panel.add_widget(self.reg_mode_btn)

        self.forgot_mode_btn = StudioAuthActionButton(
            text=get_text("auth_btn_forgot_tab", "Восстановить доступ"),
            on_release=lambda *_: self._set_mode(self.MODE_FORGOT),
        )
        self.forgot_mode_btn.height = dp(33)
        self.panel.add_widget(self.forgot_mode_btn)

        self.wrapper.add_widget(self.panel)

        # 3. Уведомления ПОД рамкой (фиксированная высота, рамка не меняет размер)
        self.status_label = MDLabel(
            text="",
            font_size=sp(13),
            bold=True,
            halign="center",
            valign="middle",
            max_lines=2,
            size_hint=(1, None),
            height=dp(26),
            theme_text_color="Custom",
        )
        self.wrapper.add_widget(self.status_label)

        self.panel.bind(minimum_height=self._sync_panel_padding)
        self.wrapper.bind(minimum_height=self._sync_modal_size)
        Window.bind(size=self._sync_modal_size)
        self.add_widget(self.wrapper)

        self.update_theme_colors()

    def _sync_panel_padding(self, inst, h):
        extra_v = max(0.0, (h - dp(290)) * 0.045)
        v_pad = round(dp(22) + extra_v, 1)
        new_pad = [dp(24), v_pad, dp(24), v_pad]
        if [round(v, 1) for v in self.panel.padding] != new_pad:
            self.panel.padding = new_pad

    def _sync_modal_size(self, *args):
        target_w = min(dp(380), Window.width * 0.90)
        if abs(self.width - target_w) > 0.5:
            self.width = target_w
        if self.wrapper.minimum_height > 10:
            self.height = self.wrapper.minimum_height

    def _show_status(self, text, is_error=True):
        pal = get_auth_theme_palette(settings_manager.theme)
        self.status_label.text = str(text)
        self.status_label.text_color = pal["danger"] if is_error else pal["success"]

    def _clear_status(self):
        self.status_label.text = ""

    def _reset_form_fields(self):
        self._is_loading = False
        self._code_sent = False
        self.submit_btn.disabled = False
        self.reg_mode_btn.disabled = False
        self.forgot_mode_btn.disabled = False
        self.login_input.text = ""
        self.email_input.text = ""
        self.password_input.text = ""
        self.confirm_password_input.text = ""
        self.code_input.text = ""
        self._clear_status()
        self._sync_action_button_text()

    def _sync_action_button_text(self):
        if self._is_loading:
            if self.mode == self.MODE_REGISTER:
                self.submit_btn.text = (
                    get_text("auth_btn_registering", "Регистрация...")
                    if self._code_sent
                    else get_text("auth_btn_sending_reset", "Отправка...")
                )
            elif self.mode == self.MODE_FORGOT:
                self.submit_btn.text = get_text("auth_btn_sending_reset", "Отправка...")
            else:
                self.submit_btn.text = get_text("auth_btn_logging_in", "Авторизация...")
        else:
            if self.mode == self.MODE_REGISTER:
                self.submit_btn.text = (
                    get_text("auth_btn_register", "Зарегистрироваться")
                    if self._code_sent
                    else get_text("auth_btn_send_reset", "Отправить код")
                )
            elif self.mode == self.MODE_FORGOT:
                self.submit_btn.text = (
                    get_text("auth_btn_save_new_pass", "Сменить пароль")
                    if self._code_sent
                    else get_text("auth_btn_send_reset", "Отправить код")
                )
            else:
                self.submit_btn.text = get_text("auth_btn_login", "Войти")

    def _on_primary_switch(self, *args):
        if self.mode == self.MODE_LOGIN:
            self._set_mode(self.MODE_REGISTER)
        else:
            self._set_mode(self.MODE_LOGIN)

    def _rebuild_mode_fields(self):
        for w in (
            self.login_input,
            self.email_input,
            self.password_input,
            self.confirm_password_input,
            self.code_input,
        ):
            if w.parent is not None:
                self.panel.remove_widget(w)

        spacer_idx = self.panel.children.index(self.fields_bottom_spacer)

        if self.mode == self.MODE_LOGIN:
            self.panel.add_widget(self.login_input, index=spacer_idx + 1)
            self.panel.add_widget(self.password_input, index=spacer_idx + 1)
            if self.forgot_mode_btn.parent is None:
                reg_idx = self.panel.children.index(self.reg_mode_btn)
                self.panel.add_widget(self.forgot_mode_btn, index=reg_idx)
        elif self.mode == self.MODE_REGISTER:
            self.panel.add_widget(self.login_input, index=spacer_idx + 1)
            self.panel.add_widget(self.email_input, index=spacer_idx + 1)
            self.panel.add_widget(self.password_input, index=spacer_idx + 1)
            self.panel.add_widget(self.confirm_password_input, index=spacer_idx + 1)
            if self._code_sent:
                self.panel.add_widget(self.code_input, index=spacer_idx + 1)
            if self.forgot_mode_btn.parent is not None:
                self.panel.remove_widget(self.forgot_mode_btn)
        else:
            self.panel.add_widget(self.email_input, index=spacer_idx + 1)
            if self._code_sent:
                self.panel.add_widget(self.code_input, index=spacer_idx + 1)
            self.panel.add_widget(self.password_input, index=spacer_idx + 1)
            if self.forgot_mode_btn.parent is not None:
                self.panel.remove_widget(self.forgot_mode_btn)

        self.update_language()
        Clock.schedule_once(self._sync_modal_size, 0)

    def _set_mode(self, new_mode):
        if self._is_loading:
            return
        self.mode = new_mode
        self._code_sent = False
        self.code_input.text = ""
        self._clear_status()

        # Выбор языка показываем только над рамкой авторизации
        if self.mode == self.MODE_LOGIN:
            if self.lang_bar.parent is None:
                panel_idx = self.wrapper.children.index(self.panel)
                self.wrapper.add_widget(self.lang_bar, index=panel_idx + 1)
        else:
            if self.lang_bar.parent is not None:
                self.wrapper.remove_widget(self.lang_bar)

        self._rebuild_mode_fields()

    def _on_language_changed(self, lang_code):
        self.update_language()
        app = MDApp.get_running_app()
        if app and getattr(app, "screen_manager", None):
            for screen in app.screen_manager.screens:
                if hasattr(screen, "update_language"):
                    try:
                        screen.update_language()
                    except Exception:
                        pass
            if getattr(app, "sidebar", None) and hasattr(app.sidebar, "update_language"):
                try:
                    app.sidebar.update_language()
                except Exception:
                    pass

    def update_language(self):
        if self.mode == self.MODE_REGISTER:
            self.title_icon.icon = "account-plus-outline"
            self.title_label.text = get_text("auth_title_register", "Регистрация")
            self.login_input.hint_text = get_text("auth_login_hint", "Логин")
            self.reg_mode_btn.text = get_text("auth_back_to_login", "Вернуться ко входу")
            self.password_input.hint_text = get_text("auth_password_hint", "Пароль")
        elif self.mode == self.MODE_FORGOT:
            self.title_icon.icon = "lock-reset"
            self.title_label.text = get_text("auth_title_forgot", "Восстановление доступа")
            self.reg_mode_btn.text = get_text("auth_back_to_login", "Вернуться ко входу")
            self.password_input.hint_text = get_text("auth_new_password_hint", "Новый пароль")
        else:
            self.title_icon.icon = "shield-account-outline"
            self.title_label.text = get_text("auth_title_login", "Авторизация")
            self.login_input.hint_text = get_text("auth_login_or_email_hint", "Логин или Email")
            self.reg_mode_btn.text = get_text("auth_btn_register_tab", "Регистрация")
            self.password_input.hint_text = get_text("auth_password_hint", "Пароль")

        self.email_input.hint_text = get_text("auth_email_hint", "Email")
        self.confirm_password_input.hint_text = get_text("auth_password_confirm_hint", "Повторите пароль")
        self.code_input.hint_text = get_text("auth_code_hint", "Код из письма")
        self.forgot_mode_btn.text = get_text("auth_btn_forgot_tab", "Восстановить доступ")
        self._sync_action_button_text()

    def update_theme_colors(self):
        pal = get_auth_theme_palette(settings_manager.theme)
        self.lang_pager.update_theme_colors()
        self.panel.update_theme_colors()
        self.title_icon.text_color = pal["accent"]
        self.title_label.text_color = pal["text_primary"]
        self.login_input.update_theme_colors()
        self.email_input.update_theme_colors()
        self.password_input.update_theme_colors()
        self.confirm_password_input.update_theme_colors()
        self.code_input.update_theme_colors()
        self.submit_btn.update_theme_colors()
        self.reg_mode_btn.update_theme_colors()
        self.forgot_mode_btn.update_theme_colors()

    def _set_loading(self, loading: bool):
        self._is_loading = loading
        self.submit_btn.disabled = loading
        self.reg_mode_btn.disabled = loading
        self.forgot_mode_btn.disabled = loading
        self._sync_action_button_text()

    def _submit(self):
        if self._is_loading:
            return
        self._clear_status()

        if self.mode == self.MODE_LOGIN:
            login_val = self.login_input.text.strip()
            password_val = self.password_input.text

            if not login_val or not password_val:
                self._show_status(get_text("auth_err_empty_login", "Введите логин и пароль"), is_error=True)
                return
            self._set_loading(True)
            api.login(
                login_val,
                password_val,
                on_success=self._on_login_success_resp,
                on_failure=self._on_login_failure_resp,
            )

        elif self.mode == self.MODE_REGISTER:
            login_val = self.login_input.text.strip()
            email_val = self.email_input.text.strip()
            password_val = self.password_input.text
            confirm_val = self.confirm_password_input.text

            if not login_val or not email_val or not password_val or not confirm_val:
                self._show_status(get_text("auth_err_empty_register", "Заполните все поля"), is_error=True)
                return
            if len(login_val) < 3:
                self._show_status(get_text("auth_err_short_login", "Логин должен быть не короче 3 символов"), is_error=True)
                return
            if "@" not in email_val or "." not in email_val:
                self._show_status(get_text("auth_err_invalid_email", "Введите корректный Email"), is_error=True)
                return
            if len(password_val) < 6:
                self._show_status(get_text("auth_err_short_password", "Пароль должен быть не короче 6 символов"), is_error=True)
                return
            if password_val != confirm_val:
                self._show_status(get_text("auth_err_passwords_mismatch", "Пароли не совпадают"), is_error=True)
                return

            if not self._code_sent:
                self._set_loading(True)
                api.send_verification_code(
                    email_val,
                    on_success=self._on_reg_code_sent,
                    on_failure=self._on_generic_failure,
                )
            else:
                code_val = self.code_input.text.strip()
                if not code_val:
                    self._show_status(get_text("auth_err_empty_code", "Введите код из письма"), is_error=True)
                    return
                self._set_loading(True)
                api.register_with_code(
                    login_val,
                    email_val,
                    password_val,
                    code_val,
                    on_success=self._on_login_success_resp,
                    on_failure=self._on_generic_failure,
                )

        else:
            email_val = self.email_input.text.strip()

            if not email_val or "@" not in email_val or "." not in email_val:
                self._show_status(get_text("auth_err_invalid_email", "Введите корректный Email"), is_error=True)
                return

            if not self._code_sent:
                self._set_loading(True)
                api.check_user_exists(
                    email_val,
                    on_success=lambda _res: api.send_verification_code(
                        email_val,
                        on_success=self._on_forgot_code_sent,
                        on_failure=self._on_generic_failure,
                    ),
                    on_failure=self._on_generic_failure,
                )
            else:
                code_val = self.code_input.text.strip()
                new_pass = self.password_input.text

                if not code_val:
                    self._show_status(get_text("auth_err_empty_code", "Введите код из письма"), is_error=True)
                    return
                if len(new_pass) < 6:
                    self._show_status(get_text("auth_err_short_password", "Пароль должен быть не короче 6 символов"), is_error=True)
                    return
                self._set_loading(True)
                api.reset_password(
                    email_val,
                    code_val,
                    new_pass,
                    on_success=self._on_password_reset_done,
                    on_failure=self._on_generic_failure,
                )

    def _on_reg_code_sent(self, result):
        self._set_loading(False)
        self._code_sent = True
        self._rebuild_mode_fields()
        self._show_status(get_text("auth_code_sent", "Код отправлен на ваш Email!"), is_error=False)

    def _on_forgot_code_sent(self, result):
        self._set_loading(False)
        self._code_sent = True
        self._rebuild_mode_fields()
        self._show_status(get_text("auth_code_sent", "Код отправлен на ваш Email!"), is_error=False)

    def _on_password_reset_done(self, result):
        self._set_loading(False)
        self._set_mode(self.MODE_LOGIN)
        self._show_status(get_text("auth_password_reset_ok", "Пароль успешно изменён!"), is_error=False)

    def _on_login_success_resp(self, result):
        # Загружаем user_data через get_current_user, чтобы api.is_authenticated() стал True
        def _user_loaded(user_data):
            self._set_loading(False)
            ok_msg = (
                get_text("auth_success_register", "Аккаунт создан!")
                if self.mode == self.MODE_REGISTER
                else get_text("auth_success_login", "Вход выполнен!")
            )
            self._show_status(ok_msg, is_error=False)
            Clock.schedule_once(lambda _dt: self._complete_login(user_data), 0.35)

        def _user_failed(req, err):
            self._set_loading(False)
            if api.access_token and not api.user_data:
                api.user_data = {"username": self.login_input.text.strip()}
            self._complete_login(api.user_data or {})

        api.get_current_user(on_success=_user_loaded, on_failure=_user_failed)

    def _on_login_failure_resp(self, req, err):
        self._set_loading(False)
        err_str = str(err or "")
        if "401" in err_str or "400" in err_str or "Unauthorized" in err_str:
            msg = get_text("auth_err_login_failed", "Неверный логин или пароль")
        else:
            msg = get_text("auth_err_connection", "Ошибка подключения к серверу")
        self._show_status(msg, is_error=True)

    def _on_generic_failure(self, req, err):
        self._set_loading(False)
        msg = str(err) if err else get_text("auth_err_connection", "Ошибка подключения к серверу")
        self._show_status(msg, is_error=True)

    def _complete_login(self, data):
        super().dismiss()
        if self.on_login_success:
            self.on_login_success(data)

    def dismiss(self, *largs, **kwargs):
        if not api.is_authenticated():
            return
        super().dismiss(*largs, **kwargs)
        if self.on_close:
            self.on_close()

    def _on_modal_keyboard(self, window, key, scancode, codepoint, modifier):
        if key == 27 and not api.is_authenticated():
            return True
        return False

    def on_open(self):
        Window.bind(on_keyboard=self._on_modal_keyboard)
        self._set_mode(self.MODE_LOGIN)
        self._reset_form_fields()
        self.lang_pager.sync_from_settings()
        self.update_theme_colors()
        self.update_language()
        self._sync_modal_size()

    def on_dismiss(self):
        Window.unbind(on_keyboard=self._on_modal_keyboard)
        self._reset_form_fields()