# paywall_utils/paywall_widget.py
import base64
import io

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, InstructionGroup, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, ListProperty, NumericProperty
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.widget import Widget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel

from songs_alfa_utils.menu_widget import draw_songs_bay_rim, draw_songs_screws
from state.settings_state import settings_state as settings_manager

try:
    from data.paywall import paywall_assets
except ImportError:
    from paywall_utils.paywall_generator import save_paywall_assets
    save_paywall_assets()
    from data.paywall import paywall_assets


def get_paywall_palette(theme_id):
    if theme_id == "light":
        return {
            "accent": [0.06, 0.56, 0.28, 1.0],
            "accent_soft": [0.06, 0.56, 0.28, 0.14],
            "text_primary": [0.10, 0.16, 0.13, 1.0],
            "text_secondary": [0.34, 0.42, 0.38, 0.92],
            "badge_bg": [0.08, 0.58, 0.30, 1.0],
            "badge_text": [1.0, 1.0, 1.0, 1.0],
            "old_price": [0.48, 0.52, 0.50, 0.85],
        }
    elif theme_id == "dark":
        return {
            "accent": [1.0, 0.52, 0.04, 1.0],
            "accent_soft": [1.0, 0.52, 0.04, 0.16],
            "text_primary": [0.96, 0.97, 0.98, 1.0],
            "text_secondary": [0.72, 0.76, 0.80, 0.88],
            "badge_bg": [1.0, 0.52, 0.04, 1.0],
            "badge_text": [0.08, 0.08, 0.08, 1.0],
            "old_price": [0.58, 0.62, 0.66, 0.85],
        }
    return {
        "accent": [0.18, 0.95, 0.38, 1.0],
        "accent_soft": [0.18, 0.95, 0.38, 0.15],
        "text_primary": [0.94, 0.99, 0.96, 1.0],
        "text_secondary": [0.74, 0.86, 0.80, 0.88],
        "badge_bg": [0.16, 0.85, 0.34, 1.0],
        "badge_text": [0.04, 0.12, 0.07, 1.0],
        "old_price": [0.56, 0.68, 0.62, 0.85],
    }


class StudioPlanCard(FloatLayout):
    """Студийная рэковая карточка тарифа подписки с векторными винтами и тонкой рамкой ниши."""

    CARD_HEIGHT = dp(92)
    TAP_THRESHOLD = dp(15)

    press_glow = NumericProperty(0.0)
    card_scale = NumericProperty(1.0)
    is_highlighted = BooleanProperty(False)
    accent_color = ListProperty([0.18, 0.95, 0.38, 1.0])

    _panel_dark_tex = None
    _panel_green_tex = None
    _panel_light_tex = None

    def __init__(self, plan: dict, on_click=None, **kwargs):
        super().__init__(**kwargs)
        self.plan = plan
        self.on_click_callback = on_click
        self.is_highlighted = bool(plan.get("popular") or plan.get("discount_percent", 0) >= 20)
        self._touch_down_pos = None

        self.size_hint = (1, None)
        self.height = self.CARD_HEIGHT

        if StudioPlanCard._panel_dark_tex is None:
            StudioPlanCard._panel_dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(paywall_assets.PLAN_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioPlanCard._panel_green_tex = CoreImage(
                io.BytesIO(base64.b64decode(paywall_assets.PLAN_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioPlanCard._panel_light_tex = CoreImage(
                io.BytesIO(base64.b64decode(paywall_assets.PLAN_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)

        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

        # Внутренний контент: отступы синхронизируются с геометрией внутренней ниши
        self.content = MDBoxLayout(
            orientation="horizontal",
            size_hint=(1, 1),
            pos_hint={"x": 0, "y": 0},
            padding=[dp(28), dp(12), dp(24), dp(12)],
            spacing=dp(6),
            md_bg_color=[0, 0, 0, 0],
        )

        # Левая колонка: Название тарифа + бейдж скидки + подзаголовок
        left_col = MDBoxLayout(
            orientation="vertical",
            size_hint=(1, 1),
            spacing=dp(4),
            md_bg_color=[0, 0, 0, 0],
        )

        title_row = MDBoxLayout(
            orientation="horizontal",
            size_hint=(1, None),
            height=dp(26),
            spacing=dp(8),
            md_bg_color=[0, 0, 0, 0],
        )

        self.title_label = MDLabel(
            text=plan.get("title", "—"),
            font_size=sp(16),
            bold=True,
            max_lines=1,
            valign="middle",
            size_hint=(None, 1),
            adaptive_width=True,
            theme_text_color="Custom",
        )
        title_row.add_widget(self.title_label)

        discount = int(plan.get("discount_percent", 0) or 0)
        self.badge_box = None
        self.badge_label = None
        if discount > 0:
            self.badge_box = MDBoxLayout(
                size_hint=(None, None),
                size=(dp(48), dp(20)),
                pos_hint={"center_y": 0.5},
                padding=[dp(4), 0, dp(4), 0],
            )
            with self.badge_box.canvas.before:
                self._badge_bg_col = Color(0.18, 0.85, 0.34, 1.0)
                self._badge_rect = RoundedRectangle(
                    pos=self.badge_box.pos,
                    size=self.badge_box.size,
                    radius=[dp(6)],
                    segments=32,
                )
            self.badge_box.bind(
                pos=lambda inst, val: setattr(self._badge_rect, "pos", val),
                size=lambda inst, val: setattr(self._badge_rect, "size", val),
            )
            self.badge_label = MDLabel(
                text=f"−{discount}%",
                font_size=sp(11),
                bold=True,
                max_lines=1,
                halign="center",
                valign="middle",
                theme_text_color="Custom",
            )
            self.badge_box.add_widget(self.badge_label)
            title_row.add_widget(self.badge_box)

        title_row.add_widget(Widget(size_hint_x=1))
        left_col.add_widget(title_row)

        per_month = plan.get("price_per_month")
        days = plan.get("days", 30)
        sub_text = plan.get("description") or (
            f"{per_month} ₽/мес • {days} дн." if per_month else f"{days} дней доступа"
        )
        self.sub_label = MDLabel(
            text=sub_text,
            font_size=sp(12),
            max_lines=1,
            shorten=True,
            shorten_from="right",
            valign="middle",
            size_hint=(1, 1),
            theme_text_color="Custom",
        )
        left_col.add_widget(self.sub_label)

        # Правая колонка: Итоговая цена + старая цена
        right_col = MDBoxLayout(
            orientation="vertical",
            size_hint=(None, 1),
            width=dp(76),
            spacing=dp(4),
            md_bg_color=[0, 0, 0, 0],
        )

        price_rub = plan.get("price_rub", 0)
        self.price_label = MDLabel(
            text=f"{price_rub} ₽",
            font_size=sp(16.5),
            bold=True,
            max_lines=1,
            halign="right",
            valign="middle",
            size_hint=(1, None),
            height=dp(26),
            theme_text_color="Custom",
        )
        right_col.add_widget(self.price_label)

        old_price = plan.get("old_price_rub")
        if old_price and int(old_price) > int(price_rub):
            self.old_price_label = MDLabel(
                text=f"[s]{old_price} ₽[/s]",
                markup=True,
                font_size=sp(11.5),
                max_lines=1,
                halign="right",
                valign="middle",
                size_hint=(1, 1),
                theme_text_color="Custom",
            )
        else:
            self.old_price_label = MDLabel(
                text="Стандарт",
                font_size=sp(11),
                max_lines=1,
                halign="right",
                valign="middle",
                size_hint=(1, 1),
                theme_text_color="Custom",
            )
        right_col.add_widget(self.old_price_label)

        self.arrow_label = MDLabel(
            text="›",
            font_size=sp(20),
            max_lines=1,
            size_hint=(None, 1),
            width=dp(12),
            halign="center",
            valign="middle",
            theme_text_color="Custom",
        )

        self.content.add_widget(left_col)
        self.content.add_widget(right_col)
        self.content.add_widget(self.arrow_label)
        self.add_widget(self.content)

        self.bind(
            pos=self._redraw_frame,
            size=self._redraw_frame,
            press_glow=self._redraw_frame,
            card_scale=self._redraw_frame,
            accent_color=self._redraw_frame,
        )
        self.update_theme_colors()

    def update_theme_colors(self):
        theme_id = settings_manager.theme
        pal = get_paywall_palette(theme_id)
        self.accent_color = pal["accent"]
        self.title_label.text_color = pal["text_primary"]
        self.sub_label.text_color = pal["text_secondary"]
        self.price_label.text_color = pal["accent"]
        self.old_price_label.text_color = pal["old_price"]
        self.arrow_label.text_color = pal["accent"]

        if self.badge_box and self.badge_label:
            self._badge_bg_col.rgba = pal["badge_bg"]
            self.badge_label.text_color = pal["badge_text"]

        self._redraw_frame()

    def _redraw_frame(self, *args):
        self.canvas.before.clear()
        self._rim_group.clear()
        self._screws_group.clear()

        if self.width <= 4 or self.height <= 4:
            return

        theme_id = settings_manager.theme
        is_light = theme_id == "light"
        if is_light:
            panel_tex = self._panel_light_tex
        elif theme_id == "green":
            panel_tex = self._panel_green_tex
        else:
            panel_tex = self._panel_dark_tex

        cx, cy = self.center
        sc = float(self.card_scale)
        w = self.width * sc
        h = self.height * sc
        x = cx - w * 0.5
        y = cy - h * 0.5

        r, g, b, _ = self.accent_color
        pg = float(self.press_glow)

        meta = paywall_assets.PLAN_CARD_META
        rx_n, ry_n, rw_n, rh_n = meta["rim_box_norm"]
        rim_x = x + rx_n * w
        rim_y = y + ry_n * h
        rim_w = rw_n * w
        rim_h = rh_n * h
        rim_r = dp(9)

        # Синхронизируем внутренние отступы контента строго внутри обводки ниши
        pad_side = self.width * rx_n + dp(12)
        pad_vert = self.height * ry_n + dp(8)
        self.content.padding = [pad_side, pad_vert, pad_side - dp(4), pad_vert]

        with self.canvas.before:
            Color(1, 1, 1, 1)
            Rectangle(texture=panel_tex, pos=(x, y), size=(w, h))
            if self.is_highlighted:
                Color(r, g, b, 0.08)
                Rectangle(pos=(rim_x, rim_y), size=(rim_w, rim_h))
            if pg > 0.01:
                Color(r, g, b, 0.16 * pg)
                Rectangle(pos=(rim_x, rim_y), size=(rim_w, rim_h))

        if pg > 0.01:
            self._rim_group.add(Color(r, g, b, 0.40 * pg))
            self._rim_group.add(Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 64), width=dp(2.2)))
            self._rim_group.add(Color(min(1.0, r + 0.18), min(1.0, g + 0.18), min(1.0, b + 0.18), 0.95 * pg))
            self._rim_group.add(Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 64), width=dp(1.2)))
        elif self.is_highlighted:
            self._rim_group.add(Color(r, g, b, 0.14))
            self._rim_group.add(Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 64), width=dp(1.8)))
            self._rim_group.add(Color(r, g, b, 0.72 if is_light else 0.68))
            self._rim_group.add(Line(rounded_rectangle=(rim_x, rim_y, rim_w, rim_h, rim_r, 64), width=dp(1.05)))
        else:
            draw_songs_bay_rim(self._rim_group, [(rim_x, rim_y, rim_w, rim_h, rim_r)], theme_id)

        draw_songs_screws(self._screws_group, x, y, w, h, theme_id)

    def _animate_press_down(self):
        Animation.cancel_all(self, "press_glow", "card_scale")
        Animation(press_glow=1.0, card_scale=0.975, duration=0.08, t="out_quad").start(self)

    def _animate_press_release(self, trigger_callback=False):
        Animation.cancel_all(self, "press_glow", "card_scale")
        anim = Animation(press_glow=1.0, card_scale=1.01, duration=0.08, t="out_quad") + Animation(
            press_glow=0.0, card_scale=1.0, duration=0.22, t="out_cubic"
        )
        anim.start(self)
        if trigger_callback and self.on_click_callback:
            Clock.schedule_once(lambda dt: self.on_click_callback(self.plan), 0.10)

    def on_touch_down(self, touch):
        if getattr(self, "disabled", False) or self.opacity < 0.1:
            return False
        if not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)

        self._touch_down_pos = touch.pos
        self._animate_press_down()
        touch.grab(self)
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self:
            return False
        if self._touch_down_pos is None:
            return False
        dx = touch.x - self._touch_down_pos[0]
        dy = touch.y - self._touch_down_pos[1]
        if abs(dx) > self.TAP_THRESHOLD or abs(dy) > self.TAP_THRESHOLD:
            self._touch_down_pos = None
            self._animate_press_release(trigger_callback=False)
            touch.ungrab(self)
            return False

    def on_touch_up(self, touch):
        if touch.grab_current is not self:
            return False
        touch.ungrab(self)
        if self._touch_down_pos is None:
            return False
        dx = touch.x - self._touch_down_pos[0]
        dy = touch.y - self._touch_down_pos[1]
        self._touch_down_pos = None
        is_tap = abs(dx) < self.TAP_THRESHOLD and abs(dy) < self.TAP_THRESHOLD
        self._animate_press_release(trigger_callback=is_tap)
        return True