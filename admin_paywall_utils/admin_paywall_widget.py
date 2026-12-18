# admin_paywall_utils/admin_paywall_widget.py
import base64
import io

from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.text import Label as CoreLabel
from kivy.graphics import Color, InstructionGroup, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, ListProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.gridlayout import GridLayout
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDIcon, MDLabel

from chord_utils.menu_widget import draw_chords_bay_rim, draw_chords_screws
from songs_alfa_utils.menu_widget import _draw_crisp_hardware_key
from state.settings_state import settings_state as settings_manager
from utils.notifications import notify

try:
    from data.admin_paywall import admin_paywall_assets
    if getattr(admin_paywall_assets, "ASSETS_VERSION", "") != "v2_rack":
        raise ImportError("Outdated admin_paywall_assets")
except ImportError:
    from admin_paywall_utils.admin_paywall_generator import save_admin_paywall_assets
    save_admin_paywall_assets()
    from data.admin_paywall import admin_paywall_assets


def get_admin_paywall_palette(theme_id):
    if theme_id == "light":
        return {
            "accent": [0.08, 0.58, 0.30, 1.0],
            "text_primary": [0.10, 0.16, 0.13, 1.0],
            "text_secondary": [0.34, 0.42, 0.38, 0.92],
            "hint": [0.42, 0.48, 0.45, 0.90],
            "well_outer": [0.72, 0.76, 0.78, 1.0],
            "well_bg": [0.87, 0.90, 0.91, 1.0],
            "well_shadow": [0.0, 0.0, 0.0, 0.12],
            "card_bg": [0.94, 0.96, 0.95, 1.0],
            "card_line": [0.08, 0.58, 0.30, 0.42],
            "card_pop_line": [0.08, 0.58, 0.30, 0.85],
            "badge_bg": [0.08, 0.58, 0.30, 0.16],
            "danger": [0.85, 0.22, 0.22, 1.0],
            "success": [0.08, 0.62, 0.32, 1.0],
        }
    elif theme_id == "dark":
        return {
            "accent": [1.0, 0.52, 0.04, 1.0],
            "text_primary": [0.96, 0.97, 0.98, 1.0],
            "text_secondary": [0.70, 0.74, 0.78, 0.88],
            "hint": [0.54, 0.58, 0.63, 0.85],
            "well_outer": [0.18, 0.20, 0.23, 1.0],
            "well_bg": [0.045, 0.055, 0.07, 1.0],
            "well_shadow": [0.0, 0.0, 0.0, 0.55],
            "card_bg": [0.09, 0.10, 0.13, 0.98],
            "card_line": [1.0, 0.52, 0.04, 0.38],
            "card_pop_line": [1.0, 0.52, 0.04, 0.85],
            "badge_bg": [1.0, 0.52, 0.04, 0.18],
            "danger": [0.96, 0.30, 0.30, 1.0],
            "success": [0.22, 0.84, 0.42, 1.0],
        }
    return {
        "accent": [0.18, 0.95, 0.38, 1.0],
        "text_primary": [0.94, 0.99, 0.96, 1.0],
        "text_secondary": [0.68, 0.82, 0.74, 0.88],
        "hint": [0.50, 0.66, 0.58, 0.85],
        "well_outer": [0.16, 0.21, 0.19, 1.0],
        "well_bg": [0.045, 0.070, 0.060, 1.0],
        "well_shadow": [0.0, 0.0, 0.0, 0.55],
        "card_bg": [0.07, 0.11, 0.09, 0.98],
        "card_line": [0.18, 0.95, 0.38, 0.38],
        "card_pop_line": [0.18, 0.95, 0.38, 0.85],
        "badge_bg": [0.18, 0.95, 0.38, 0.18],
        "danger": [0.96, 0.32, 0.32, 1.0],
        "success": [0.18, 0.92, 0.40, 1.0],
    }


def calculate_plans_from_params(base_price_1m: int, disc_3m: int, disc_6m: int, disc_12m: int) -> list:
    """
    Выполняет расчёт 4 тарифов на основе базовой цены 1 месяца и процентов скидок.
    Возвращает структуру, полностью совместимую с PaywallScreen.
    """
    base = max(1, int(base_price_1m))
    specs = [
        ("plan_1m", "1 месяц", 1, 30, 0, False),
        ("plan_3m", "3 месяца", 3, 90, max(0, min(95, int(disc_3m))), False),
        ("plan_6m", "6 месяцев", 6, 180, max(0, min(95, int(disc_6m))), False),
        ("plan_12m", "1 год", 12, 365, max(0, min(95, int(disc_12m))), True),
    ]

    result = []
    for pid, title, months, days, disc, is_popular in specs:
        old_price = base * months
        price_rub = max(1, round(old_price * (100 - disc) / 100.0))
        per_month = max(1, round(price_rub / months))
        saved = max(0, old_price - price_rub)

        if disc <= 0 or saved <= 0:
            desc = f"{per_month} ₽/мес • Базовый"
        else:
            desc = f"{per_month} ₽/мес • Выгода {saved} ₽"

        result.append(
            {
                "id": pid,
                "title": title,
                "months": months,
                "days": days,
                "price_rub": price_rub,
                "old_price_rub": old_price,
                "discount_percent": disc,
                "price_per_month": per_month,
                "saved_rub": saved,
                "description": desc,
                "popular": is_popular,
            }
        )
    return result


class _ParamNumberField(MDBoxLayout):
    """Компактный блок с подписью сверху и полностью векторным утопленным числовым полем ввода."""

    def __init__(self, caption, initial_val, suffix="₽", on_value_changed=None, **kwargs):
        super().__init__(**kwargs)
        self.on_value_changed = on_value_changed
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.height = dp(56)
        self.spacing = dp(3)

        self.cap_lbl = MDLabel(
            text=caption,
            font_size=sp(11),
            bold=True,
            halign="left",
            valign="middle",
            max_lines=1,
            size_hint=(1, None),
            height=dp(16),
            padding=[dp(2), 0, 0, 0],
            theme_text_color="Custom",
        )
        self.add_widget(self.cap_lbl)

        self.well = MDBoxLayout(
            orientation="horizontal",
            size_hint=(1, None),
            height=dp(37),
            padding=[dp(10), dp(2), dp(10), dp(2)],
            spacing=dp(4),
        )
        with self.well.canvas.before:
            self._outer_col = Color(0.16, 0.21, 0.19, 1.0)
            self._outer_rect = RoundedRectangle(pos=self.well.pos, size=self.well.size, radius=[dp(9.5)], segments=32)

            self._bg_col = Color(0.045, 0.070, 0.060, 1.0)
            self._bg_rect = RoundedRectangle(pos=self.well.pos, size=self.well.size, radius=[dp(8)], segments=32)

            self._sh_col = Color(0.0, 0.0, 0.0, 0.55)
            self._sh_rect = RoundedRectangle(pos=self.well.pos, size=self.well.size, radius=[dp(7)], segments=24)

        with self.well.canvas.after:
            self._line_col = Color(0.18, 0.95, 0.38, 0.45)
            self._line = Line(
                rounded_rectangle=(self.well.x, self.well.y, self.well.width, self.well.height, dp(8.75), 32),
                width=dp(0.9),
            )
        self.well.bind(pos=self._sync_well, size=self._sync_well)

        self.text_input = TextInput(
            text=str(initial_val),
            multiline=False,
            input_filter="int",
            font_size=sp(14.5),
            background_normal="",
            background_active="",
            background_color=[0, 0, 0, 0],
            padding=[0, dp(7), 0, dp(7)],
            size_hint=(1, 1),
            write_tab=False,
            use_bubble=False,
            use_handles=False,
        )
        self.text_input.bind(
            text=self._on_text,
            focus=self._on_focus,
            height=self._center_pad,
            line_height=self._center_pad,
        )

        self.suffix_lbl = MDLabel(
            text=suffix,
            font_size=sp(13),
            bold=True,
            halign="right",
            valign="middle",
            max_lines=1,
            size_hint=(None, 1),
            width=dp(18),
            theme_text_color="Custom",
        )

        self.well.add_widget(self.text_input)
        self.well.add_widget(self.suffix_lbl)
        self.add_widget(self.well)
        self.update_theme_colors()

    def _center_pad(self, *args):
        v_pad = max(0.0, (self.text_input.height - self.text_input.line_height) * 0.5)
        self.text_input.padding = [0, v_pad, 0, v_pad]

    def _sync_well(self, *args):
        x, y, w, h = self.well.x, self.well.y, self.well.width, self.well.height
        if w <= dp(6) or h <= dp(6):
            return

        r_out = dp(9.5)
        pad = dp(1.5)
        r_in = max(dp(4), r_out - pad)

        self._outer_rect.pos = (x, y)
        self._outer_rect.size = (w, h)
        self._outer_rect.radius = [r_out]

        self._bg_rect.pos = (x + pad, y + pad)
        self._bg_rect.size = (w - pad * 2, h - pad * 2)
        self._bg_rect.radius = [r_in]

        sh_h = min(dp(4), (h - pad * 2) * 0.14)
        self._sh_rect.pos = (x + pad + dp(1), y + h - pad - sh_h)
        self._sh_rect.size = (max(dp(4), w - (pad + dp(1)) * 2), sh_h)
        self._sh_rect.radius = [r_in, r_in, dp(2), dp(2)]

        rim_off = pad * 0.5
        self._line.rounded_rectangle = (
            x + rim_off,
            y + rim_off,
            w - rim_off * 2,
            h - rim_off * 2,
            r_out - rim_off,
            32,
        )
        self._center_pad()

    def _on_focus(self, inst, focused):
        pal = get_admin_paywall_palette(settings_manager.theme)
        r, g, b, _ = pal["accent"]
        if focused:
            self._line_col.rgba = (r, g, b, 0.92)
            self._line.width = dp(1.15)
        else:
            self._line_col.rgba = (r, g, b, 0.45)
            self._line.width = dp(0.9)

    def _on_text(self, inst, val):
        if len(val) > 6:
            inst.text = val[:6]
            return
        if self.on_value_changed:
            self.on_value_changed()

    def get_int(self, default=0):
        try:
            raw = (self.text_input.text or "").strip()
            return int(raw) if raw else default
        except ValueError:
            return default

    def set_int(self, val):
        self.text_input.text = str(int(val))

    def update_theme_colors(self):
        pal = get_admin_paywall_palette(settings_manager.theme)
        self._outer_col.rgba = pal["well_outer"]
        self._bg_col.rgba = pal["well_bg"]
        self._sh_col.rgba = pal["well_shadow"]
        self.cap_lbl.text_color = pal["text_secondary"]
        self.suffix_lbl.text_color = pal["accent"]
        self.text_input.foreground_color = pal["text_primary"]
        self.text_input.hint_text_color = pal["hint"]
        self.text_input.cursor_color = pal["accent"]
        self._on_focus(self.text_input, self.text_input.focus)


class _PlanPreviewTile(MDBoxLayout):
    """Компактная карточка предварительного расчёта одного тарифа (сетка 2x2)."""

    def __init__(self, is_popular=False, **kwargs):
        super().__init__(**kwargs)
        self.is_popular = is_popular
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.height = dp(82)
        self.padding = [dp(10), dp(7), dp(10), dp(7)]
        self.spacing = dp(2)

        with self.canvas.before:
            self._bg_col = Color(0.08, 0.10, 0.12, 0.98)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(10)], segments=24)
        with self.canvas.after:
            self._line_col = Color(0.18, 0.95, 0.38, 0.45)
            self._line = Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, dp(10), 24),
                width=dp(1.1) if is_popular else dp(0.85),
            )
        self.bind(pos=self._sync_bg, size=self._sync_bg)

        # Верхняя строка: Срок + бейдж скидки
        top_row = MDBoxLayout(orientation="horizontal", size_hint=(1, None), height=dp(20), spacing=dp(4))
        self.title_lbl = MDLabel(
            text="1 месяц",
            font_size=sp(12.5),
            bold=True,
            valign="middle",
            max_lines=1,
            size_hint=(1, 1),
            theme_text_color="Custom",
        )
        self.disc_box = MDBoxLayout(
            size_hint=(None, None),
            size=(dp(44), dp(18)),
            pos_hint={"center_y": 0.5},
        )
        with self.disc_box.canvas.before:
            self._badge_col = Color(0.18, 0.95, 0.38, 0.18)
            self._badge_rect = RoundedRectangle(
                pos=self.disc_box.pos, size=self.disc_box.size, radius=[dp(5)], segments=16
            )
        self.disc_box.bind(
            pos=lambda inst, val: setattr(self._badge_rect, "pos", val),
            size=lambda inst, val: setattr(self._badge_rect, "size", val),
        )
        self.disc_lbl = MDLabel(
            text="-10%",
            font_size=sp(10),
            bold=True,
            halign="center",
            valign="middle",
            max_lines=1,
            theme_text_color="Custom",
        )
        self.disc_box.add_widget(self.disc_lbl)
        top_row.add_widget(self.title_lbl)
        top_row.add_widget(self.disc_box)

        # Средняя строка: Итоговая цена + старая цена
        price_row = MDBoxLayout(orientation="horizontal", size_hint=(1, None), height=dp(26), spacing=dp(6))
        self.price_lbl = MDLabel(
            text="199 ₽",
            font_size=sp(16.5),
            bold=True,
            valign="middle",
            max_lines=1,
            size_hint=(None, 1),
            adaptive_width=True,
            theme_text_color="Custom",
        )
        self.old_price_lbl = MDLabel(
            text="",
            font_size=sp(11),
            valign="middle",
            max_lines=1,
            markup=True,
            size_hint=(1, 1),
            theme_text_color="Custom",
        )
        price_row.add_widget(self.price_lbl)
        price_row.add_widget(self.old_price_lbl)

        # Нижняя строка: цена за месяц и экономия
        self.sub_lbl = MDLabel(
            text="199 ₽/мес • Базовый",
            font_size=sp(10),
            valign="middle",
            max_lines=1,
            shorten=True,
            shorten_from="right",
            size_hint=(1, None),
            height=dp(16),
            theme_text_color="Custom",
        )

        self.add_widget(top_row)
        self.add_widget(price_row)
        self.add_widget(self.sub_lbl)
        self.update_theme_colors()

    def _sync_bg(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._line.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(10), 24)

    def set_plan(self, plan: dict):
        self.title_lbl.text = plan.get("title", "")
        price = plan.get("price_rub", 0)
        old_p = plan.get("old_price_rub", price)
        disc = int(plan.get("discount_percent", 0) or 0)

        self.price_lbl.text = f"{price} ₽"
        if disc > 0 and old_p > price:
            self.disc_lbl.text = f"-{disc}%"
            self.disc_box.opacity = 1
            self.old_price_lbl.text = f"[s]{old_p} ₽[/s]"
        else:
            self.disc_lbl.text = ""
            self.disc_box.opacity = 0
            self.old_price_lbl.text = ""
        self.sub_lbl.text = plan.get("description", "")

    def update_theme_colors(self):
        pal = get_admin_paywall_palette(settings_manager.theme)
        self._bg_col.rgba = pal["card_bg"]
        self._line_col.rgba = pal["card_pop_line"] if self.is_popular else pal["card_line"]
        self.title_lbl.text_color = pal["text_primary"]
        self.price_lbl.text_color = pal["accent"]
        self.old_price_lbl.text_color = pal["text_secondary"]
        self.sub_lbl.text_color = pal["text_secondary"]
        self._badge_col.rgba = pal["badge_bg"]
        self.disc_lbl.text_color = pal["accent"]


class _ApplyTariffsButton(ButtonBehavior, Widget):
    """Аппаратная металлическая кнопка 'Установить новые тарифы'."""

    is_pressed = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.95, 0.38, 1.0])

    def __init__(self, text="Установить новые тарифы", on_release=None, **kwargs):
        super().__init__(**kwargs)
        self.text = text
        self._on_release_cb = on_release
        self.size_hint = (1, None)
        self.height = dp(44)

        self.bind(
            pos=self._redraw,
            size=self._redraw,
            is_pressed=self._redraw,
            accent_color=self._redraw,
            disabled=self._redraw,
        )
        self.update_theme_colors()

    def on_press(self):
        if self.disabled:
            return
        Clock.unschedule(self._reset)
        self.is_pressed = True

    def on_release(self):
        if self.disabled:
            return
        Clock.schedule_once(self._reset, 0.14)
        if self._on_release_cb:
            self._on_release_cb()

    def _reset(self, dt):
        self.is_pressed = False

    def update_theme_colors(self):
        pal = get_admin_paywall_palette(settings_manager.theme)
        self.accent_color = pal["accent"]
        self._redraw()

    def _redraw(self, *args):
        self.canvas.clear()
        if self.width <= 6 or self.height <= 6:
            return
        is_light = settings_manager.theme == "light"
        r, g, b, _ = self.accent_color

        kx, ky, kw, kh = _draw_crisp_hardware_key(
            self.canvas,
            self.x,
            self.y,
            self.width,
            self.height,
            radius=dp(10),
            is_light=is_light,
            pressed=self.is_pressed,
            r=r,
            g=g,
            b=b,
            lit_rim=not self.disabled,
        )

        alpha = 0.45 if self.disabled else 1.0
        txt_col = (
            (0.06, 0.48, 0.24, alpha)
            if is_light
            else (min(1.0, r + 0.28), min(1.0, g + 0.28), min(1.0, b + 0.28), alpha)
        )
        lbl = CoreLabel(text=self.text, font_size=sp(14), bold=True, color=txt_col)
        lbl.refresh()
        tex = lbl.texture
        if tex:
            with self.canvas:
                Color(1, 1, 1, 1)
                Rectangle(
                    texture=tex,
                    pos=(round(kx + (kw - tex.width) * 0.5), round(ky + (kh - tex.height) * 0.5)),
                    size=tex.size,
                )


class StudioAdminPaywallConsole(MDBoxLayout):
    """Единая студийная консоль настройки базового тарифа и скидок с живым перерасчётом."""

    _dark_tex = None
    _green_tex = None
    _light_tex = None

    def __init__(self, on_apply=None, **kwargs):
        super().__init__(**kwargs)
        self.on_apply = on_apply
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.adaptive_height = True
        self.padding = [dp(28), dp(16), dp(28), dp(16)]
        self.spacing = dp(8)

        if StudioAdminPaywallConsole._dark_tex is None:
            StudioAdminPaywallConsole._dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_paywall_assets.PANEL_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioAdminPaywallConsole._green_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_paywall_assets.PANEL_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioAdminPaywallConsole._light_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_paywall_assets.PANEL_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        with self.canvas.before:
            Color(1, 1, 1, 1)
            self._bg_rect = Rectangle(texture=self._dark_tex, pos=self.pos, size=self.size)

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)

        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

        # 1. Сетка параметров 2x2: Базовый тариф (1 мес) + 3 скидки
        params_grid = GridLayout(
            cols=2,
            spacing=[dp(8), dp(6)],
            size_hint=(1, None),
            height=dp(118),
        )
        self.base_price_field = _ParamNumberField(
            caption="База (1 месяц)",
            initial_val=199,
            suffix="₽",
            on_value_changed=self._recalculate_preview,
        )
        self.disc_3m_field = _ParamNumberField(
            caption="Скидка 3 мес.",
            initial_val=10,
            suffix="%",
            on_value_changed=self._recalculate_preview,
        )
        self.disc_6m_field = _ParamNumberField(
            caption="Скидка 6 мес.",
            initial_val=15,
            suffix="%",
            on_value_changed=self._recalculate_preview,
        )
        self.disc_12m_field = _ParamNumberField(
            caption="Скидка 1 год",
            initial_val=20,
            suffix="%",
            on_value_changed=self._recalculate_preview,
        )
        params_grid.add_widget(self.base_price_field)
        params_grid.add_widget(self.disc_3m_field)
        params_grid.add_widget(self.disc_6m_field)
        params_grid.add_widget(self.disc_12m_field)
        self.add_widget(params_grid)

        # 2. Заголовок блока предпросмотра
        self.preview_caption = MDLabel(
            text="Предварительный расчёт тарифов",
            font_size=sp(12),
            bold=True,
            halign="center",
            valign="middle",
            max_lines=1,
            size_hint=(1, None),
            height=dp(20),
            theme_text_color="Custom",
        )
        self.add_widget(self.preview_caption)

        # 3. Сетка 2x2 карточек предварительного расчёта
        preview_grid = GridLayout(
            cols=2,
            spacing=[dp(8), dp(8)],
            size_hint=(1, None),
            height=dp(172),
        )
        self.preview_tiles = [
            _PlanPreviewTile(is_popular=False),
            _PlanPreviewTile(is_popular=False),
            _PlanPreviewTile(is_popular=False),
            _PlanPreviewTile(is_popular=True),
        ]
        for tile in self.preview_tiles:
            preview_grid.add_widget(tile)
        self.add_widget(preview_grid)

        # 4. Аппаратная кнопка сохранения новых тарифов
        self.apply_btn = _ApplyTariffsButton(
            text="Установить новые тарифы",
            on_release=self._handle_apply,
        )
        self.add_widget(self.apply_btn)

        self._current_plans = []
        self._recalculate_preview()
        self.bind(pos=self._sync_layout, size=self._sync_layout)
        self.update_theme_colors()

    def set_initial_plans(self, plans: list):
        """Заполняет поля ввода на основе текущих тарифов с сервера."""
        if not plans:
            return
        by_id = {p.get("id"): p for p in plans}
        p1 = by_id.get("plan_1m") or (plans[0] if len(plans) > 0 else {})
        p3 = by_id.get("plan_3m") or (plans[1] if len(plans) > 1 else {})
        p6 = by_id.get("plan_6m") or (plans[2] if len(plans) > 2 else {})
        p12 = by_id.get("plan_12m") or (plans[3] if len(plans) > 3 else {})

        if p1.get("price_rub"):
            self.base_price_field.set_int(p1["price_rub"])
        if "discount_percent" in p3:
            self.disc_3m_field.set_int(p3["discount_percent"])
        if "discount_percent" in p6:
            self.disc_6m_field.set_int(p6["discount_percent"])
        if "discount_percent" in p12:
            self.disc_12m_field.set_int(p12["discount_percent"])
        self._recalculate_preview()

    def _recalculate_preview(self):
        base_1m = max(1, self.base_price_field.get_int(default=199))
        d3 = max(0, min(95, self.disc_3m_field.get_int(default=0)))
        d6 = max(0, min(95, self.disc_6m_field.get_int(default=0)))
        d12 = max(0, min(95, self.disc_12m_field.get_int(default=0)))

        self._current_plans = calculate_plans_from_params(base_1m, d3, d6, d12)
        for tile, plan in zip(self.preview_tiles, self._current_plans):
            tile.set_plan(plan)

    def _handle_apply(self):
        base_1m = self.base_price_field.get_int(default=0)
        if base_1m < 1:
            notify.warning("Укажите базовую цену за 1 месяц (минимум 1 ₽)")
            return

        for label_name, field in (
            ("3 мес.", self.disc_3m_field),
            ("6 мес.", self.disc_6m_field),
            ("1 год", self.disc_12m_field),
        ):
            val = field.get_int(default=0)
            if not (0 <= val <= 95):
                notify.warning(f"Скидка ({label_name}) должна быть от 0 до 95%")
                return

        self._recalculate_preview()
        payload = {
            "base_price_1m": base_1m,
            "discounts": {
                "plan_3m": self.disc_3m_field.get_int(default=0),
                "plan_6m": self.disc_6m_field.get_int(default=0),
                "plan_12m": self.disc_12m_field.get_int(default=0),
            },
            "plans": list(self._current_plans),
        }
        if self.on_apply:
            self.on_apply(payload)

    def _sync_layout(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        if self.width <= 10 or self.height <= 10:
            return

        bx_n, by_n, bw_n, bh_n = admin_paywall_assets.PANEL_META["bay_box_norm"]
        bay_x = self.x + bx_n * self.width
        bay_y = self.y + by_n * self.height
        bay_w = bw_n * self.width
        bay_h = bh_n * self.height

        pad_x = self.width * bx_n + dp(10)
        pad_y = self.height * by_n + dp(10)
        new_pad = [pad_x, pad_y, pad_x, pad_y]
        if [round(v, 1) for v in self.padding] != [round(v, 1) for v in new_pad]:
            self.padding = new_pad

        theme_id = settings_manager.theme
        draw_chords_bay_rim(self._rim_group, bay_x, bay_y, bay_w, bay_h, theme_id, radius_dp=9)
        draw_chords_screws(self._screws_group, self.x, self.y, self.width, self.height, theme_id)

    def update_theme_colors(self):
        theme_id = settings_manager.theme
        if theme_id == "light":
            self._bg_rect.texture = self._light_tex
        elif theme_id == "green":
            self._bg_rect.texture = self._green_tex
        else:
            self._bg_rect.texture = self._dark_tex

        pal = get_admin_paywall_palette(theme_id)
        self.preview_caption.text_color = pal["text_primary"]
        for f in (self.base_price_field, self.disc_3m_field, self.disc_6m_field, self.disc_12m_field):
            f.update_theme_colors()
        for tile in self.preview_tiles:
            tile.update_theme_colors()
        self.apply_btn.update_theme_colors()
        self._sync_layout()