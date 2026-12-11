"""
Генератор HD-текстур для экрана настроек GuitarFans:
1. Металлическая консоль настроек (3 темы: dark, green, light).
2. Иконки выбора темы (green, light, dark).
3. Сборка аватаров из модулей пакета settings_utils.avatars.
"""

import base64
import io
import math
import os
import random
import sys
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from settings_utils.avatars import build_all_avatars

OUTPUT_DIR = os.path.join(BASE_DIR, "data", "settings")


def _add_brushed_metal_grain(img, x1, y1, x2, y2, strength=4):
    w, h = int(x2 - x1), int(y2 - y1)
    if w <= 0 or h <= 0:
        return img
    rng = random.Random(303)
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for row in range(0, h, 2):
        delta = rng.randint(-strength, strength)
        col = (255, 255, 255, delta) if delta > 0 else (0, 0, 0, -delta)
        od.line([(0, row), (w, row)], fill=col)
    img.alpha_composite(overlay, (int(x1), int(y1)))
    return img


def _draw_screw(draw, cx, cy, r=10, light_theme=False):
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
    half = max(4, int(r * 0.52))
    draw.line([(cx - half, cy), (cx + half, cy)], fill=slot_col, width=2)
    draw.line([(cx, cy - half), (cx, cy + half)], fill=slot_col, width=2)


def generate_settings_panel_png(theme="dark"):
    """Генерирует чистую рэковую панель 960x1140 без внешней тени, с ровными винтами и 4x SSAA окантовкой ниши."""
    W, H = 960, 1140
    light = theme == "light"
    green = theme == "green"

    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    x1, y1 = 8, 8
    x2, y2 = W - 8, H - 8
    radius = 34

    # 1. Шлифованная металлическая плита (без внешней тени)
    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(plate)
    for dy in range(y1, y2 + 1):
        t = (dy - y1) / max(1, (y2 - y1))
        if light:
            v = int(234 - 32 * t)
            col = (v, v + 2, v + 5, 254)
        else:
            if t < 0.06:
                v = int(76 - 22 * (t / 0.06))
            elif t < 0.94:
                v = int(54 - 22 * ((t - 0.06) / 0.88))
            else:
                v = int(32 - 8 * ((t - 0.94) / 0.06))
            col = (v, v + 2, v + 4, 254)
        pd.line([(x1, dy), (x2, dy)], fill=col)

    plate_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(plate_mask).rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=255)
    plate.putalpha(plate_mask)
    plate = _add_brushed_metal_grain(plate, x1, y1, x2, y2, strength=4)
    canvas = Image.alpha_composite(canvas, plate)

    # 2. Внешняя фаска плиты
    bevel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bevel)
    bd.rounded_rectangle(
        [x1, y1, x2, y2],
        radius=radius,
        outline=(255, 255, 255, 200) if light else (255, 255, 255, 85),
        width=2,
    )
    bd.rounded_rectangle(
        [x1 + 2, y1 + 2, x2 - 2, y2 - 2],
        radius=radius - 2,
        outline=(0, 0, 0, 55) if light else (0, 0, 0, 175),
        width=2,
    )
    canvas = Image.alpha_composite(canvas, bevel)

    # 3. Утопленная центральная ниша (без статических линий-разделителей, чтобы не было задвоения)
    nx1, ny1, nx2, ny2 = x1 + 42, y1 + 26, x2 - 42, y2 - 26
    nr = 24

    bay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bay_d = ImageDraw.Draw(bay)
    niche_bg = (226, 231, 236, 255) if light else ((16, 24, 20, 250) if green else (14, 17, 22, 255))
    bay_d.rounded_rectangle([nx1, ny1, nx2, ny2], radius=nr, fill=niche_bg)

    bay_sh = Image.new("RGBA", (W, H), (0, 0, 0, 105 if light else 225))
    ImageDraw.Draw(bay_sh).rounded_rectangle([nx1 + 4, ny1 + 8, nx2 - 2, ny2 + 6], radius=nr, fill=(0, 0, 0, 0))
    bay.alpha_composite(bay_sh.filter(ImageFilter.GaussianBlur(7)))

    bay_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(bay_mask).rounded_rectangle([nx1, ny1, nx2, ny2], radius=nr, fill=255)
    canvas.paste(bay, (0, 0), bay_mask)

    # 4. Идеально гладкая сглаженная 4x SSAA окантовка ниши (вместо кривой векторной линии Kivy)
    SS = 4
    rim_hi = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    if light:
        rim_col = (20, 148, 76, 175)
        glow_col = (20, 148, 76, 42)
    elif green:
        rim_col = (46, 235, 102, 165)
        glow_col = (46, 235, 102, 42)
    else:
        rim_col = (255, 134, 12, 165)
        glow_col = (255, 134, 12, 42)

    glow = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle(
        [nx1 * SS, ny1 * SS, nx2 * SS, ny2 * SS],
        radius=nr * SS,
        outline=glow_col,
        width=6 * SS,
    )
    rim_hi.alpha_composite(glow.filter(ImageFilter.GaussianBlur(3 * SS)))
    ImageDraw.Draw(rim_hi).rounded_rectangle(
        [nx1 * SS, ny1 * SS, nx2 * SS, ny2 * SS],
        radius=nr * SS,
        outline=rim_col,
        width=int(2.2 * SS),
    )
    canvas = Image.alpha_composite(canvas, rim_hi.resize((W, H), Image.Resampling.LANCZOS))

    # 5. Четыре винта строго симметрично по центру боковых стоек (x = 29, y = 34)
    d = ImageDraw.Draw(canvas)
    sx_left = x1 + 21
    sx_right = x2 - 21
    sy_top = y1 + 28
    sy_bot = y2 - 28
    for sx, sy in [(sx_left, sy_top), (sx_right, sy_top), (sx_left, sy_bot), (sx_right, sy_bot)]:
        _draw_screw(d, sx, sy, r=9, light_theme=light)

    bx = nx1 / float(W)
    by = (H - ny2) / float(H)
    bw = (nx2 - nx1) / float(W)
    bh = (ny2 - ny1) / float(H)
    br = nr / float(H)

    meta = {
        "W": W,
        "H": H,
        "niche": (nx1, ny1, nx2, ny2),
        "bay_box_norm": (bx, by, bw, bh),
        "bay_radius_norm": br,
    }
    return canvas, meta



def generate_theme_icon_png(theme_id="green"):
    OUT = 128
    SS = 4
    S = OUT * SS
    cx, cy = S // 2, S // 2
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    if theme_id == "green":
        shield = [
            (cx, cy - 165),
            (cx + 135, cy - 115),
            (cx + 120, cy + 35),
            (cx, cy + 175),
            (cx - 120, cy + 35),
            (cx - 135, cy - 115),
        ]
        d.polygon(shield, fill=(46, 215, 115, 255), outline=(22, 120, 62, 255))
        d.line(shield + [shield[0]], fill=(160, 255, 195, 220), width=10, joint="curve")
        d.arc([cx - 65, cy - 70, cx + 65, cy + 60], start=25, end=155, fill=(255, 255, 255, 220), width=14)
        d.arc([cx - 42, cy - 45, cx + 42, cy + 35], start=25, end=155, fill=(255, 255, 255, 180), width=10)
    elif theme_id == "light":
        d.ellipse([cx - 78, cy - 78, cx + 78, cy + 78], fill=(255, 200, 48, 255), outline=(220, 148, 18, 255), width=10)
        d.ellipse([cx - 48, cy - 54, cx + 32, cy + 26], fill=(255, 236, 130, 220))
        for i in range(12):
            ang = math.radians(i * 30)
            r1, r2 = 108, 156
            x1, y1 = cx + math.cos(ang) * r1, cy + math.sin(ang) * r1
            x2, y2 = cx + math.cos(ang) * r2, cy + math.sin(ang) * r2
            d.line([(x1, y1), (x2, y2)], fill=(255, 204, 54, 255), width=16)
    else:
        moon = Image.new("L", (S, S), 0)
        md = ImageDraw.Draw(moon)
        md.ellipse([cx - 140, cy - 140, cx + 140, cy + 140], fill=255)
        md.ellipse([cx - 65, cy - 175, cx + 175, cy + 65], fill=0)
        color_layer = Image.new("RGBA", (S, S), (235, 152, 62, 255))
        canvas.paste(color_layer, (0, 0), moon)
        for sx, sy, sr in [(cx + 85, cy - 75, 14), (cx + 135, cy - 20, 10), (cx + 70, cy + 15, 8)]:
            d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(255, 210, 120, 240))

    return canvas.resize((OUT, OUT), Image.Resampling.LANCZOS)


def _img_to_b64(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def save_settings_assets():
    """Генерирует и записывает панель, иконки тем и аватары (под 3 темы) в data/settings/settings_assets.py."""
    import gc
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out_path = os.path.join(OUTPUT_DIR, "settings_assets.py")

    panels = {}
    meta_dict = {}
    for tid in ("dark", "green", "light"):
        img, meta = generate_settings_panel_png(tid)
        panels[tid] = _img_to_b64(img)
        meta_dict[tid] = meta
        img.close()

    theme_icons = {}
    for tid in ("green", "light", "dark"):
        ic = generate_theme_icon_png(tid)
        theme_icons[tid] = _img_to_b64(ic)
        ic.close()

    avatars_by_theme = {}
    for tid in ("dark", "green", "light"):
        av_map = {}
        for name, img in build_all_avatars(out_size=256, ss=2, theme=tid).items():
            av_map[name] = _img_to_b64(img)
            img.close()
        avatars_by_theme[tid] = av_map
        gc.collect()


    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""Автоматически сгенерированные HD-ассеты экрана настроек (Base64)."""\n\n')
        f.write(f'PANEL_DARK_B64 = "{panels["dark"]}"\n')
        f.write(f'PANEL_GREEN_B64 = "{panels["green"]}"\n')
        f.write(f'PANEL_LIGHT_B64 = "{panels["light"]}"\n\n')
        f.write(f"PANEL_META = {repr(meta_dict)}\n\n")

        f.write("THEME_ICONS_B64 = {\n")
        for tid, b64_str in theme_icons.items():
            f.write(f'    "{tid}": "{b64_str}",\n')
        f.write("}\n\n")

        f.write("AVATARS_BY_THEME_B64 = {\n")
        for tid, av_dict in avatars_by_theme.items():
            f.write(f'    "{tid}": {{\n')
            for name, b64_str in av_dict.items():
                f.write(f'        "{name}": "{b64_str}",\n')
            f.write("    },\n")
        f.write("}\n\n")
        f.write('AVATARS_B64 = AVATARS_BY_THEME_B64["dark"]\n')

    print(f"[OK] Ассеты настроек и аватары (dark/green/light) сохранены в: {out_path}")




if __name__ == "__main__":
    save_settings_assets()
