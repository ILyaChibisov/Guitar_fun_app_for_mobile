"""
Генератор 4x SSAA студийных ассетов для бокового меню (Sidebar) GuitarFans:
1. Рэковая боковая панель под 3 темы (green, dark, light) с винтами и неоновой фаской ниши.
2. Набор 4x SSAA иконок разделов: profile, settings, help, promo, feedback, admin.
"""

import base64
import io
import math
import os
import random
from PIL import Image, ImageChops, ImageDraw, ImageFilter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "sidebar")


def _img_to_b64(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def _add_brushed_metal_grain(img, x1, y1, x2, y2, strength=4):
    w, h = int(x2 - x1), int(y2 - y1)
    if w <= 0 or h <= 0:
        return img
    rng = random.Random(707)
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for row in range(0, h, 2):
        delta = rng.randint(-strength, strength)
        col = (255, 255, 255, delta) if delta > 0 else (0, 0, 0, -delta)
        od.line([(0, row), (w, row)], fill=col)
    img.alpha_composite(overlay, (int(x1), int(y1)))
    return img


def _draw_screw(draw, cx, cy, r=8, light_theme=False):
    draw.ellipse(
        [cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2],
        fill=(115, 121, 127, 220) if light_theme else (8, 10, 12, 240),
    )
    if light_theme:
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(202, 208, 216, 255), outline=(245, 248, 250, 210), width=1)
        slot_col = (85, 90, 96, 235)
    else:
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(82, 88, 98, 255), outline=(145, 154, 166, 165), width=1)
        slot_col = (20, 23, 28, 245)
    half = max(3, int(r * 0.52))
    draw.line([(cx - half, cy), (cx + half, cy)], fill=slot_col, width=2)
    draw.line([(cx, cy - half), (cx, cy + half)], fill=slot_col, width=2)


def generate_sidebar_panel_png(theme="dark"):
    """Генерирует 4x SSAA студийную панель 600x1320 без винтов с идеально гладкими правыми скруглениями."""
    OUT_W, OUT_H = 600, 1320
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS
    light = theme == "light"
    green = theme == "green"
    outer_r = 44 * SS

    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    # 1. Шлифованная металлическая основа (генерируем в 1x и масштабируем для скорости)
    plate_1x = Image.new("RGBA", (OUT_W, OUT_H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(plate_1x)
    for dy in range(OUT_H):
        t = dy / float(OUT_H - 1)
        if light:
            v = int(236 - 24 * t)
            col = (v, v + 3, v + 5, 255)
        elif green:
            v = int(34 - 14 * t)
            col = (v, int(v * 1.48) + 8, int(v * 1.18) + 4, 255)
        else:
            v = int(46 - 20 * t)
            col = (v, v + 2, v + 5, 255)
        pd.line([(0, dy), (OUT_W - 1, dy)], fill=col)

    plate_1x = _add_brushed_metal_grain(plate_1x, 0, 0, OUT_W, OUT_H, strength=4)
    plate = plate_1x.resize((W, H), Image.Resampling.BILINEAR)

    # Обрезаем панель с идеально ровными скруглениями справа (слева край ровный)
    outer_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(outer_mask).rounded_rectangle(
        [-outer_r, 0, W - 1, H - 1],
        radius=outer_r,
        fill=255,
    )
    canvas.paste(plate, (0, 0), outer_mask)

    # 2. Внешняя световая фаска по контуру панели
    rim_outer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(rim_outer).rounded_rectangle(
        [-outer_r, 1 * SS, W - 2 * SS, H - 2 * SS],
        radius=outer_r,
        outline=(255, 255, 255, 195 if light else 75),
        width=int(1.8 * SS),
    )
    canvas = Image.alpha_composite(canvas, rim_outer)

    # 3. Утопленная центральная ниша с параллельным радиусом скругления (outer_r - inset)
    inset = 18 * SS
    nx1, ny1, nx2, ny2 = inset, inset, W - inset, H - inset
    nr = outer_r - inset  # Концентрическое скругление, параллельное внешнему краю

    bay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bay_d = ImageDraw.Draw(bay)
    niche_bg = (226, 233, 229, 255) if light else ((12, 26, 20, 252) if green else (15, 17, 22, 252))
    bay_d.rounded_rectangle([nx1, ny1, nx2, ny2], radius=nr, fill=niche_bg)

    bay_sh = Image.new("RGBA", (W, H), (0, 0, 0, 95 if light else 210))
    ImageDraw.Draw(bay_sh).rounded_rectangle(
        [nx1 + 3 * SS, ny1 + 6 * SS, nx2 - 2 * SS, ny2 + 4 * SS],
        radius=nr,
        fill=(0, 0, 0, 0),
    )
    bay.alpha_composite(bay_sh.filter(ImageFilter.GaussianBlur(5 * SS)))

    bay_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(bay_mask).rounded_rectangle([nx1, ny1, nx2, ny2], radius=nr, fill=255)
    canvas.paste(bay, (0, 0), bay_mask)

    # 4. Гладкая неоновая окантовка ниши
    rim_hi = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if light:
        rim_col = (20, 148, 76, 175)
        glow_col = (20, 148, 76, 40)
    elif green:
        rim_col = (46, 235, 102, 170)
        glow_col = (46, 235, 102, 44)
    else:
        rim_col = (255, 134, 12, 170)
        glow_col = (255, 134, 12, 44)

    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle(
        [nx1, ny1, nx2, ny2],
        radius=nr,
        outline=glow_col,
        width=5 * SS,
    )
    rim_hi.alpha_composite(glow.filter(ImageFilter.GaussianBlur(3 * SS)))
    ImageDraw.Draw(rim_hi).rounded_rectangle(
        [nx1, ny1, nx2, ny2],
        radius=nr,
        outline=rim_col,
        width=int(2.2 * SS),
    )
    canvas = Image.alpha_composite(canvas, rim_hi)

    return canvas.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS)




def _stylize_icon_mask(mask_hi, color_rgba, light_theme=False):
    """Превращает 4x SSAA маску в объёмную иконку с верхней фаской."""
    S = mask_hi.width
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(base)
    r0, g0, b0, a0 = color_rgba

    for y in range(S):
        t = y / max(1, S - 1)
        factor = 1.15 - 0.28 * t if not light_theme else 1.08 - 0.22 * t
        col = (
            max(0, min(255, int(r0 * factor))),
            max(0, min(255, int(g0 * factor))),
            max(0, min(255, int(b0 * factor))),
            a0,
        )
        bd.line([(0, y), (S - 1, y)], fill=col)

    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    out.paste(base, (0, 0), mask_hi)

    shifted = Image.new("L", (S, S), 0)
    shifted.paste(mask_hi, (0, 6))
    top_rim = ImageChops.subtract(mask_hi, shifted)
    rim = Image.new("RGBA", (S, S), (255, 255, 255, 155 if not light_theme else 185))
    rim_comp = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    rim_comp.paste(rim, (0, 0), top_rim)
    return Image.alpha_composite(out, rim_comp)


def generate_sidebar_icon_png(icon_key, color_rgba, light_theme=False):
    """Генерирует 4x SSAA иконку раздела (profile, settings, help, promo, feedback, admin)."""
    OUT = 96
    SS = 4
    S = OUT * SS  # 384x384
    cx, cy = S // 2, S // 2
    W = 255
    T = 0

    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)

    if icon_key == "profile":
        # Медиатор-бейдж с силуэтом музыканта
        d.ellipse([cx - 64, 58, cx + 64, 186], fill=W)
        d.pieslice([cx - 122, 206, cx + 122, 396], start=180, end=360, fill=W)
        d.rounded_rectangle([cx - 122, 294, cx + 122, 336], radius=18, fill=W)

        # sidebar_utils/sidebar_generator.py (фрагмент в generate_sidebar_icon_png)

    elif icon_key == "paywall":
    # Студийная VIP-корона подписки с тремя вершинами и основанием
        crown_poly = [
            (62, 266),
            (46, 126),
            (132, 186),
            (cx, 94),
            (S - 132, 186),
            (S - 46, 126),
            (S - 62, 266),
        ]
        d.polygon(crown_poly, fill=W)
        # Три жемчужины на вершинах короны
        d.ellipse([28, 98, 66, 136], fill=W)
        d.ellipse([cx - 20, 68, cx + 20, 108], fill=W)
        d.ellipse([S - 66, 98, S - 28, 136], fill=W)
        # Нижняя планка короны
        d.rounded_rectangle([62, 284, S - 62, 318], radius=14, fill=W)


    elif icon_key == "settings":
        # Студийная шестерня-регулятор (8 зубцов)
        r_out = 148
        r_mid = 114
        r_in = 52
        for i in range(8):
            ang = math.radians(i * 45)
            tooth = Image.new("L", (S, S), 0)
            td = ImageDraw.Draw(tooth)
            td.rounded_rectangle([cx - 22, cy - r_out, cx + 22, cy - r_mid + 14], radius=8, fill=W)
            tooth_rot = tooth.rotate(i * 45, resample=Image.BICUBIC, center=(cx, cy))
            m = ImageChops.lighter(m, tooth_rot)
        d = ImageDraw.Draw(m)
        d.ellipse([cx - r_mid, cy - r_mid, cx + r_mid, cy + r_mid], fill=W)
        d.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], fill=T)


    elif icon_key == "help":
        # Студийное кольцо со знаком вопроса (идеально гладкие 4x SSAA контуры)
        d.ellipse([44, 44, S - 44, S - 44], fill=W)
        d.ellipse([78, 78, S - 78, S - 78], fill=T)
        # Верхний плавный крючок знака вопроса (через концентрические круги)
        q_cy = 152
        r_out_q = 48
        r_in_q = 22
        d.ellipse([cx - r_out_q, q_cy - r_out_q, cx + r_out_q, q_cy + r_out_q], fill=W)
        d.ellipse([cx - r_in_q, q_cy - r_in_q, cx + r_in_q, q_cy + r_in_q], fill=T)
        # Вырезаем левый нижний сектор крючка, чтобы открыть вход
        d.polygon([
            (cx - 60, q_cy + 8),
            (cx, q_cy),
            (cx, q_cy + 60),
            (cx - 60, q_cy + 60),
        ], fill=T)

        # Скругляем левый кончик крючка
        cap_r = (r_out_q - r_in_q) // 2
        cap_x = cx - (r_out_q + r_in_q) // 2
        d.ellipse([cap_x - cap_r, q_cy + 8 - cap_r, cap_x + cap_r, q_cy + 8 + cap_r], fill=W)

        # Плавный переход в вертикальную ножку
        d.polygon([
            (cx, q_cy + r_in_q),
            (cx + 34, q_cy + 34),
            (cx + 13, q_cy + 62),
            (cx - 13, q_cy + 62),
            (cx - 13, q_cy + 36),
        ], fill=W)
        d.rounded_rectangle([cx - 13, 196, cx + 13, 236], radius=13, fill=W)

        # Точка знака вопроса
        d.ellipse([cx - 15, 254, cx + 15, 284], fill=W)


    elif icon_key == "promo":
        # Студийный билет / купон со скидкой %
        d.rounded_rectangle([42, 92, S - 42, S - 92], radius=26, fill=W)
        # Боковые вырезы билета
        d.ellipse([22, cy - 26, 66, cy + 26], fill=T)
        d.ellipse([S - 66, cy - 26, S - 22, cy + 26], fill=T)
        # Знак процента внутри
        d.line([(cx - 46, cy + 46), (cx + 46, cy - 46)], fill=T, width=22)
        d.ellipse([cx - 56, cy - 54, cx - 20, cy - 18], fill=T)
        d.ellipse([cx + 20, cy + 18, cx + 56, cy + 54], fill=T)

    elif icon_key == "feedback":
        # Диалоговое облако с тремя точками
        d.rounded_rectangle([46, 66, S - 46, S - 104], radius=38, fill=W)
        d.polygon([(104, S - 108), (82, S - 46), (156, S - 108)], fill=W)
        for dx in (-58, 0, 58):
            d.ellipse([cx + dx - 15, cy - 34, cx + dx + 15, cy - 4], fill=T)

    elif icon_key == "admin":
        # Щит модератора с галочкой
        shield = [
            (cx, 44),
            (S - 58, 86),
            (S - 68, 212),
            (cx, S - 40),
            (68, 212),
            (58, 86),
        ]
        d.polygon(shield, fill=W)
        d.line(shield + [shield[0]], fill=W, width=18, joint="curve")
        # Галочка внутри щита
        d.line([(cx - 48, cy + 4), (cx - 12, cy + 40), (cx + 56, cy - 34)], fill=T, width=24, joint="curve")

    styled = _stylize_icon_mask(m, color_rgba, light_theme=light_theme)
    return styled.resize((OUT, OUT), Image.Resampling.LANCZOS)


def save_sidebar_assets():
    """Генерирует и записывает HD-ассеты бокового меню в data/sidebar/sidebar_assets.py."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out_path = os.path.join(OUTPUT_DIR, "sidebar_assets.py")

    panels = {
        tid: _img_to_b64(generate_sidebar_panel_png(tid))
        for tid in ("green", "dark", "light")
    }

    icon_keys = ("profile", "paywall", "settings", "help", "promo", "feedback", "admin")
    theme_states = {
        "green": {
            "normal": ((188, 232, 206, 230), False),
            "active": ((56, 245, 133, 255), False),
        },
        "dark": {
            "normal": ((205, 212, 220, 230), False),
            "active": ((255, 148, 36, 255), False),
        },
        "light": {
            "normal": ((54, 76, 64, 235), True),
            "active": ((16, 148, 74, 255), True),
        },
    }

    icons_b64 = {}
    for tid, states in theme_states.items():
        icons_b64[tid] = {"normal": {}, "active": {}}
        for state_name, (col, is_light) in states.items():
            for ik in icon_keys:
                img = generate_sidebar_icon_png(ik, col, light_theme=is_light)
                icons_b64[tid][state_name][ik] = _img_to_b64(img)

    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""Автоматически сгенерированные 4x SSAA ассеты бокового меню (Base64)."""\n\n')
        f.write("SIDEBAR_PANELS_B64 = {\n")
        for tid, b64_str in panels.items():
            f.write(f'    "{tid}": "{b64_str}",\n')
        f.write("}\n\n")
        f.write("SIDEBAR_ICONS_B64 = {\n")
        for tid, states in icons_b64.items():
            f.write(f'    "{tid}": {{\n')
            for state_name, items in states.items():
                f.write(f'        "{state_name}": {{\n')
                for ik, b64_str in items.items():
                    f.write(f'            "{ik}": "{b64_str}",\n')
                f.write("        },\n")
            f.write("    },\n")
        f.write("}\n")

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import sidebar_assets\n")

    print(f"[OK] Студийные ассеты бокового меню сохранены в: {out_path}")


if __name__ == "__main__":
    save_sidebar_assets()