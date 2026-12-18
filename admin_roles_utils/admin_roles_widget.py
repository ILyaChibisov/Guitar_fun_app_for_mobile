# admin_roles_utils/admin_roles_widget.py
import base64
import io
import re
from datetime import datetime

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, InstructionGroup, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.properties import ListProperty, NumericProperty
from kivy.uix.carousel import Carousel
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.widget import Widget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDIcon, MDLabel

from admin_promo_utils.admin_promo_widget import (
    StudioAdminPromoModal,
    StudioAdminPromoRefreshKey,
    _PromoActionIconBtn,
    _PromoHardwareButton,
    _PromoInputWell,
    _make_single_line_label,
    get_admin_promo_palette,
)
from chord_utils.menu_widget import draw_chords_bay_rim, draw_chords_screws
from songs_alfa_utils.menu_widget import AlfaArrowPad
from state.settings_state import settings_state as settings_manager

try:
    from data.admin_promo import admin_promo_assets
    if getattr(admin_promo_assets, "ASSETS_VERSION", "") != "v3_rack":
        raise ImportError("Outdated admin_promo_assets")
except ImportError:
    from admin_promo_utils.admin_promo_generator import save_admin_promo_assets
    save_admin_promo_assets()
    from data.admin_promo import admin_promo_assets


class StudioAdminRolesHeaderRack(FloatLayout):
    """Верхняя рэковая панель со счётчиком действующих администраторов и кнопкой обновления."""

    _dark_tex = None
    _green_tex = None
    _light_tex = None

    def __init__(self, on_refresh=None, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (1, None)
        self.height = dp(50)

        if StudioAdminRolesHeaderRack._dark_tex is None:
            StudioAdminRolesHeaderRack._dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_promo_assets.HEADER_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioAdminRolesHeaderRack._green_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_promo_assets.HEADER_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioAdminRolesHeaderRack._light_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_promo_assets.HEADER_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        with self.canvas.before:
            Color(1, 1, 1, 1)
            self._bg_rect = Rectangle(texture=self._dark_tex, pos=self.pos, size=self.size)

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)
        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

        self.inner_box = MDBoxLayout(
            orientation="horizontal",
            size_hint=(None, None),
            padding=[dp(10), dp(2), dp(6), dp(2)],
            spacing=dp(8),
        )
        self.icon_w = MDIcon(
            icon="shield-crown-outline",
            font_size=sp(18),
            size_hint=(None, None),
            size=(dp(20), dp(20)),
            pos_hint={"center_y": 0.5},
            halign="center",
            valign="middle",
            theme_text_color="Custom",
        )
        self.count_label = _make_single_line_label(
            text="Загрузка…",
            font_size=sp(12.0),
            bold=True,
            valign="middle",
            size_hint=(1, 1),
            theme_text_color="Custom",
        )
        self.refresh_btn = StudioAdminPromoRefreshKey(on_release=on_refresh)

        self.inner_box.add_widget(self.icon_w)
        self.inner_box.add_widget(self.count_label)
        self.inner_box.add_widget(self.refresh_btn)
        self.add_widget(self.inner_box)

        self.bind(pos=self._sync_layout, size=self._sync_layout)
        self.update_theme_colors()

    def _sync_layout(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        if self.width <= 10 or self.height <= 10:
            return

        bx_n, by_n, bw_n, bh_n = admin_promo_assets.HEADER_META["bay_box_norm"]
        bay_x = self.x + bx_n * self.width
        bay_y = self.y + by_n * self.height
        bay_w = bw_n * self.width
        bay_h = bh_n * self.height

        self.inner_box.pos = (bay_x, bay_y)
        self.inner_box.size = (max(dp(20), bay_w), max(dp(16), bay_h))

        theme_id = settings_manager.theme
        draw_chords_bay_rim(self._rim_group, bay_x, bay_y, bay_w, bay_h, theme_id, radius_dp=8)
        draw_chords_screws(self._screws_group, self.x, self.y, self.width, self.height, theme_id)

    def set_text(self, text):
        self.count_label.text = text

    def update_theme_colors(self):
        theme_id = settings_manager.theme
        if theme_id == "light":
            self._bg_rect.texture = self._light_tex
        elif theme_id == "green":
            self._bg_rect.texture = self._green_tex
        else:
            self._bg_rect.texture = self._dark_tex

        pal = get_admin_promo_palette(theme_id)
        self.icon_w.text_color = pal["accent"]
        self.count_label.text_color = pal["text_primary"]
        self.refresh_btn.update_theme_colors()
        self._sync_layout()


class StudioAdminAssignRoleRack(MDBoxLayout):
    """Рэковая консоль назначения статуса администратора по Email."""

    _dark_tex = None
    _green_tex = None
    _light_tex = None

    def __init__(self, on_assign=None, **kwargs):
        super().__init__(**kwargs)
        self._on_assign_cb = on_assign
        self._status_event = None
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.adaptive_height = True
        self.padding = [dp(28), dp(14), dp(28), dp(14)]
        self.spacing = dp(8)

        if StudioAdminAssignRoleRack._dark_tex is None:
            StudioAdminAssignRoleRack._dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_promo_assets.CARD_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioAdminAssignRoleRack._green_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_promo_assets.CARD_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioAdminAssignRoleRack._light_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_promo_assets.CARD_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        with self.canvas.before:
            Color(1, 1, 1, 1)
            self._bg_rect = Rectangle(texture=self._dark_tex, pos=self.pos, size=self.size)

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)
        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

        title_row = MDBoxLayout(
            orientation="horizontal",
            size_hint=(1, None),
            height=dp(24),
            spacing=dp(6),
        )
        title_row.add_widget(Widget(size_hint_x=1))
        self.title_icon = MDIcon(
            icon="account-plus-outline",
            font_size=sp(18),
            size_hint=(None, None),
            size=(dp(20), dp(20)),
            pos_hint={"center_y": 0.5},
            halign="center",
            valign="middle",
            theme_text_color="Custom",
        )
        self.title_lbl = MDLabel(
            text="Назначить администратора",
            font_size=sp(14.5),
            bold=True,
            max_lines=1,
            halign="center",
            valign="middle",
            size_hint=(None, 1),
            adaptive_width=True,
            theme_text_color="Custom",
        )
        title_row.add_widget(self.title_icon)
        title_row.add_widget(self.title_lbl)
        title_row.add_widget(Widget(size_hint_x=1))
        self.add_widget(title_row)

        self.email_well = _PromoInputWell(
            icon_name="email-outline",
            hint_text="Введите Email пользователя",
            on_validate=lambda inst: self._handle_submit(),
        )
        self.add_widget(self.email_well)

        self.status_lbl = MDLabel(
            text="",
            font_size=sp(11.5),
            bold=True,
            halign="center",
            valign="middle",
            max_lines=1,
            size_hint=(1, None),
            height=dp(18),
            theme_text_color="Custom",
        )

        self.assign_btn = _PromoHardwareButton(
            text="Выдать права админа",
            on_release=self._handle_submit,
        )
        self.add_widget(self.assign_btn)

        self.bind(pos=self._sync_layout, size=self._sync_layout)
        self.update_theme_colors()

    def _sync_layout(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        if self.width <= 10 or self.height <= 10:
            return

        bx_n, by_n, bw_n, bh_n = admin_promo_assets.CARD_META["bay_box_norm"]
        bay_x = self.x + bx_n * self.width
        bay_y = self.y + by_n * self.height
        bay_w = bw_n * self.width
        bay_h = bh_n * self.height

        pad_x = round(self.width * bx_n + dp(10), 1)
        pad_y = round(self.height * by_n + dp(8), 1)
        new_pad = [pad_x, pad_y, pad_x, pad_y]
        if [round(v, 1) for v in self.padding] != new_pad:
            self.padding = new_pad

        theme_id = settings_manager.theme
        draw_chords_bay_rim(self._rim_group, bay_x, bay_y, bay_w, bay_h, theme_id, radius_dp=9)
        draw_chords_screws(self._screws_group, self.x, self.y, self.width, self.height, theme_id)

    def show_status(self, text, is_error=False, auto_clear_after=2.5):
        if self._status_event:
            self._status_event.cancel()
            self._status_event = None
        pal = get_admin_promo_palette(settings_manager.theme)
        self.status_lbl.text = text
        self.status_lbl.text_color = pal["danger"] if is_error else pal["success"]
        if self.status_lbl.parent is None:
            btn_idx = self.children.index(self.assign_btn)
            self.add_widget(self.status_lbl, index=btn_idx + 1)
        if auto_clear_after > 0:
            self._status_event = Clock.schedule_once(lambda dt: self.clear_status(), auto_clear_after)

    def clear_status(self):
        if self._status_event:
            self._status_event.cancel()
            self._status_event = None
        self.status_lbl.text = ""
        if self.status_lbl.parent is not None:
            self.remove_widget(self.status_lbl)

    def clear_fields(self):
        self.email_well.text = ""

    def _handle_submit(self):
        self.clear_status()
        email = (self.email_well.text or "").strip().lower()
        if not email or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            self.show_status("Введите корректный Email", is_error=True)
            return
        if self._on_assign_cb:
            self._on_assign_cb(self, email)

    def update_theme_colors(self):
        theme_id = settings_manager.theme
        if theme_id == "light":
            self._bg_rect.texture = self._light_tex
        elif theme_id == "green":
            self._bg_rect.texture = self._green_tex
        else:
            self._bg_rect.texture = self._dark_tex

        pal = get_admin_promo_palette(theme_id)
        self.title_icon.text_color = pal["accent"]
        self.title_lbl.text_color = pal["text_primary"]
        self.email_well.update_theme_colors()
        self.assign_btn.update_theme_colors()
        self._sync_layout()


class StudioAdminUserCard(FloatLayout):
    """Рэковая карточка действующего администратора (Email, ник, дата назначения, кнопка снятия прав)."""

    CARD_HEIGHT = dp(96)
    press_glow = NumericProperty(0.0)
    card_scale = NumericProperty(1.0)
    accent_color = ListProperty([0.18, 0.95, 0.38, 1.0])

    _panel_dark_tex = None
    _panel_green_tex = None
    _panel_light_tex = None

    def __init__(self, admin_user: dict, on_revoke=None, **kwargs):
        super().__init__(**kwargs)
        self.admin_user = admin_user
        self.on_revoke_callback = on_revoke
        self.size_hint = (1, None)
        self.height = self.CARD_HEIGHT

        if StudioAdminUserCard._panel_dark_tex is None:
            StudioAdminUserCard._panel_dark_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_promo_assets.CARD_DARK_B64)), ext="png", mipmap=True
            ).texture
            StudioAdminUserCard._panel_green_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_promo_assets.CARD_GREEN_B64)), ext="png", mipmap=True
            ).texture
            StudioAdminUserCard._panel_light_tex = CoreImage(
                io.BytesIO(base64.b64decode(admin_promo_assets.CARD_LIGHT_B64)), ext="png", mipmap=True
            ).texture

        self._rim_group = InstructionGroup()
        self.canvas.after.add(self._rim_group)
        self._screws_group = InstructionGroup()
        self.canvas.after.add(self._screws_group)

        self.content = MDBoxLayout(
            orientation="vertical",
            size_hint=(1, 1),
            pos_hint={"x": 0, "y": 0},
            padding=[dp(26), dp(8), dp(26), dp(8)],
            spacing=dp(2),
        )

        # 1. Верхняя строка: ник (или «Не зарегистрирован») + бейдж
        uname = admin_user.get("username") or "Не зарегистрирован"
        registered = admin_user.get("registered", False)
        top_row = MDBoxLayout(orientation="horizontal", size_hint_y=None, height=dp(17), spacing=dp(4))
        self.meta_label = _make_single_line_label(
            text=f"Ник: {uname}",
            font_size=sp(10.5),
            bold=True,
            valign="middle",
            theme_text_color="Custom",
            size_hint_x=1,
        )
        top_row.add_widget(self.meta_label)

        # 2. Средняя строка: Email + Бейдж «Админ» / «Вечный админ»
        mid_row = MDBoxLayout(orientation="horizontal", size_hint_y=None, height=dp(25), spacing=dp(8))
        self.email_label = _make_single_line_label(
            text=admin_user.get("email", "—"),
            font_size=sp(14.5),
            bold=True,
            theme_text_color="Custom",
            valign="middle",
            size_hint_x=1,
        )
        badge_txt = "Вечный админ" if admin_user.get("is_permanent") else "Админ"
        badge_w = dp(92) if admin_user.get("is_permanent") else dp(76)
        self.badge_box = MDBoxLayout(
            size_hint=(None, None),
            size=(badge_w, dp(20)),
            pos_hint={"center_y": 0.5},
            padding=[dp(4), 0, dp(4), 0],
        )
        with self.badge_box.canvas.before:
            self._badge_bg = Color(0.18, 0.95, 0.38, 0.18)
            self._badge_rect = RoundedRectangle(
                pos=self.badge_box.pos, size=self.badge_box.size, radius=[dp(7)], segments=16
            )
        with self.badge_box.canvas.after:
            self._badge_line_col = Color(0.18, 0.95, 0.38, 0.65)
            self._badge_line = Line(
                rounded_rectangle=(
                    self.badge_box.x,
                    self.badge_box.y,
                    self.badge_box.width,
                    self.badge_box.height,
                    dp(7),
                    16,
                ),
                width=dp(0.95),
            )
        self.badge_box.bind(pos=self._sync_badge, size=self._sync_badge)
        self.badge_label = _make_single_line_label(
            text=badge_txt,
            font_size=sp(10.0),
            bold=True,
            halign="center",
            valign="middle",
            theme_text_color="Custom",
        )
        self.badge_box.add_widget(self.badge_label)
        mid_row.add_widget(self.email_label)
        mid_row.add_widget(self.badge_box)

        # 3. Нижняя строка: дата назначения + кнопка снятия прав
        bot_row = MDBoxLayout(orientation="horizontal", size_hint_y=None, height=dp(25), spacing=dp(6))
        granted_at = admin_user.get("granted_at")
        date_text = "Назначен: —"
        if granted_at:
            try:
                dt = datetime.fromisoformat(str(granted_at).replace("Z", "+00:00"))
                date_text = dt.strftime("Назначен: %d.%m.%Y %H:%M")
            except Exception:
                date_text = f"Назначен: {granted_at}"
        if not registered:
            date_text = f"{date_text} • не зарегистрирован"
        self.date_label = _make_single_line_label(
            text=date_text,
            font_size=sp(10.5),
            valign="middle",
            theme_text_color="Custom",
            size_hint_x=1,
        )
        can_revoke = not admin_user.get("is_permanent")
        self.revoke_btn = _PromoActionIconBtn(
            icon_name="account-remove-outline",
            btn_kind="danger",
            on_release=self._trigger_revoke,
        )
        self.revoke_btn.disabled = not can_revoke
        self.revoke_btn.opacity = 1.0 if can_revoke else 0.35
        bot_row.add_widget(self.date_label)
        bot_row.add_widget(self.revoke_btn)

        self.content.add_widget(top_row)
        self.content.add_widget(mid_row)
        self.content.add_widget(bot_row)
        self.add_widget(self.content)

        self._redraw_trigger = Clock.create_trigger(self._redraw_frame, 0)
        self.bind(
            pos=self._redraw_trigger,
            size=self._redraw_trigger,
            press_glow=self._redraw_trigger,
            card_scale=self._redraw_trigger,
            accent_color=self._redraw_trigger,
        )
        self.update_theme_colors()

    def _sync_badge(self, *args):
        self._badge_rect.pos = self.badge_box.pos
        self._badge_rect.size = self.badge_box.size
        self._badge_line.rounded_rectangle = (
            self.badge_box.x,
            self.badge_box.y,
            self.badge_box.width,
            self.badge_box.height,
            dp(7),
            16,
        )

    def update_theme_colors(self):
        pal = get_admin_promo_palette(settings_manager.theme)
        self.accent_color = pal["accent"]
        self.meta_label.text_color = pal["accent"]
        self.email_label.text_color = pal["text_primary"]
        self.date_label.text_color = pal["text_secondary"]
        st_col = pal["status_active"]
        self.badge_label.text_color = st_col
        self._badge_bg.rgba = st_col[:3] + [0.16]
        self._badge_line_col.rgba = st_col[:3] + [0.65]
        self.revoke_btn.update_theme_colors()
        self._redraw_trigger()

    def _redraw_frame(self, *args):
        self.canvas.before.clear()
        self._rim_group.clear()
        self._screws_group.clear()
        if self.width <= 4 or self.height <= 4:
            return
        theme_id = settings_manager.theme
        if theme_id == "light":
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

        meta = admin_promo_assets.CARD_META
        rx_n, ry_n, rw_n, rh_n = meta["bay_box_norm"]
        rim_x = x + rx_n * w
        rim_y = y + ry_n * h
        rim_w = rw_n * w
        rim_h = rh_n * h

        pad_side = round(self.width * rx_n + dp(10), 1)
        pad_vert = round(self.height * ry_n + dp(5), 1)
        new_pad = [pad_side, pad_vert, pad_side, pad_vert]
        if [round(v, 1) for v in self.content.padding] != new_pad:
            self.content.padding = new_pad

        r, g, b, _ = self.accent_color
        pg = float(self.press_glow)
        with self.canvas.before:
            Color(1, 1, 1, 1)
            Rectangle(texture=panel_tex, pos=(x, y), size=(w, h))
            if pg > 0.01:
                Color(r, g, b, 0.14 * pg)
                Rectangle(pos=(rim_x, rim_y), size=(rim_w, rim_h))
        draw_chords_bay_rim(self._rim_group, rim_x, rim_y, rim_w, rim_h, theme_id, radius_dp=9)
        draw_chords_screws(self._screws_group, x, y, w, h, theme_id)

    def _trigger_revoke(self, *args):
        if self.on_revoke_callback:
            Animation(card_scale=0.975, press_glow=1.0, duration=0.08).start(self)
            Clock.schedule_once(
                lambda dt: Animation(card_scale=1.0, press_glow=0.0, duration=0.16).start(self), 0.09
            )
            self.on_revoke_callback(self.admin_user)


class StudioAdminUsersListSection(MDBoxLayout):
    """Блок действующих администраторов с заголовком, горизонтальной каруселью и пагинацией."""

    def __init__(self, on_revoke=None, **kwargs):
        super().__init__(**kwargs)
        self.on_revoke_callback = on_revoke
        self._admins = []
        self._cards = []
        self._slides = []
        self._page = 0
        self.orientation = "vertical"
        self.size_hint = (1, None)
        self.adaptive_height = True
        self.spacing = dp(4)

        self.section_title = MDLabel(
            text="Действующие администраторы",
            font_size=sp(14),
            bold=True,
            halign="center",
            valign="middle",
            size_hint=(1, None),
            height=dp(24),
            theme_text_color="Custom",
        )
        self.add_widget(self.section_title)

        self.card_holder = MDBoxLayout(
            orientation="vertical",
            size_hint=(1, None),
            height=StudioAdminUserCard.CARD_HEIGHT,
        )
        self.add_widget(self.card_holder)

        self.carousel = None
        self.nav_row = MDBoxLayout(
            orientation="horizontal",
            size_hint=(1, None),
            height=dp(32),
            padding=[dp(24), 0, dp(24), 0],
            spacing=dp(8),
        )
        self.prev_btn = AlfaArrowPad(direction="left", on_release=lambda: self._step(-1))
        self.prev_btn.width = dp(38)
        self.page_lbl = MDLabel(
            text="0 / 0",
            font_size=sp(12.5),
            bold=True,
            halign="center",
            valign="middle",
            size_hint=(1, 1),
            theme_text_color="Custom",
        )
        self.next_btn = AlfaArrowPad(direction="right", on_release=lambda: self._step(1))
        self.next_btn.width = dp(38)
        self.nav_row.add_widget(self.prev_btn)
        self.nav_row.add_widget(self.page_lbl)
        self.nav_row.add_widget(self.next_btn)
        self.add_widget(self.nav_row)

        self.update_theme_colors()

    def set_placeholder(self, text):
        self._admins = []
        self._cards = []
        self._slides = []
        self._page = 0
        self.carousel = None
        self.card_holder.clear_widgets()
        self.card_holder.height = dp(48)
        pal = get_admin_promo_palette(settings_manager.theme)
        lbl = MDLabel(
            text=text,
            halign="center",
            valign="middle",
            font_size=sp(13),
            theme_text_color="Custom",
            text_color=pal["text_secondary"],
            size_hint=(1, 1),
        )
        self.card_holder.add_widget(lbl)
        self.nav_row.opacity = 0
        self.nav_row.disabled = True
        self.nav_row.height = 0

    def set_admins(self, admins):
        self._admins = list(admins or [])
        if not self._admins:
            self.set_placeholder("Администраторов пока нет")
            return
        if self._page >= len(self._admins):
            self._page = max(0, len(self._admins) - 1)
        self._build_carousel()

    def _build_carousel(self):
        total = len(self._admins)
        self.card_holder.clear_widgets()
        self.card_holder.height = StudioAdminUserCard.CARD_HEIGHT
        self._cards = []
        self._slides = []
        self.carousel = Carousel(
            direction="right",
            loop=(total > 1),
            size_hint=(1, 1),
            anim_move_duration=0.22,
        )
        self.carousel.bind(current_slide=self._on_slide_changed)
        for adm in self._admins:
            slide = MDBoxLayout(orientation="vertical", size_hint=(1, 1))
            card = StudioAdminUserCard(admin_user=adm, on_revoke=self.on_revoke_callback)
            slide.add_widget(card)
            self.carousel.add_widget(slide)
            self._slides.append(slide)
            self._cards.append(card)
        self.card_holder.add_widget(self.carousel)
        if 0 <= self._page < len(self._slides):
            self.carousel.load_slide(self._slides[self._page])
        self._sync_nav_bar()

        def _force_sync_cards(dt):
            self.card_holder.do_layout()
            for sl in self._slides:
                sl.do_layout()
            for c in self._cards:
                c.do_layout()
                c._redraw_frame()

        Clock.schedule_once(_force_sync_cards, 0)

    def _on_slide_changed(self, instance, slide):
        if not self._slides or slide not in self._slides:
            return
        self._page = self._slides.index(slide)
        self._sync_nav_bar()
        if 0 <= self._page < len(self._cards):
            self._cards[self._page]._redraw_trigger()

    def _step(self, delta):
        total = len(self._admins)
        if total <= 1 or not self.carousel:
            return
        if delta > 0:
            self.carousel.load_next(mode="next")
        else:
            self.carousel.load_previous()

    def _sync_nav_bar(self):
        total = len(self._admins)
        self.page_lbl.text = f"{self._page + 1} / {total}"
        if total > 1:
            self.nav_row.opacity = 1
            self.nav_row.disabled = False
            self.nav_row.height = dp(32)
        else:
            self.nav_row.opacity = 0
            self.nav_row.disabled = True
            self.nav_row.height = 0

    def update_theme_colors(self):
        pal = get_admin_promo_palette(settings_manager.theme)
        self.section_title.text_color = pal["text_primary"]
        self.page_lbl.text_color = pal["text_primary"]
        self.prev_btn.update_theme_colors()
        self.next_btn.update_theme_colors()
        for card in self._cards:
            card.update_theme_colors()
        for child in self.card_holder.children:
            if isinstance(child, MDLabel):
                child.text_color = pal["text_secondary"]


class StudioAdminRoleModal(StudioAdminPromoModal):
    """Студийное модальное окно подтверждения снятия прав администратора."""
    pass