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


def _draw_screw(draw, cx, cy, r=11, light_theme=False):
    draw.ellipse([cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2], fill=(0, 0, 0, 145 if not light_theme else 70))
    if light_theme:
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(208, 214, 222, 255), outline=(145, 152, 162, 255), width=2)
        slot_col = (120, 128, 138, 255)
    else:
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(64, 70, 80, 255), outline=(28, 32, 38, 255), width=2)
        slot_col = (24, 28, 34, 255)
    d = int(r * 0.56)
    draw.line([(cx - d, cy - d), (cx + d, cy + d)], fill=slot_col, width=2)
    draw.line([(cx - d, cy + d), (cx + d, cy - d)], fill=slot_col, width=2)


def generate_settings_panel_png(theme="dark"):
    W, H = 960, 1140
    light = theme == "light"
    green = theme == "green"

    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle([18, 20, W - 18, H - 14], radius=38, fill=(0, 0, 0, 115 if light else 195))
    shadow = shadow.filter(ImageFilter.GaussianBlur(14))
    canvas = Image.alpha_composite(canvas, shadow)

    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(plate)
    for dy in range(14, H - 14):
        t = (dy - 14) / max(1, (H - 28))
        if light:
            v = int(238 - 32 * t)
            col = (v, v + 2, v + 5, 255)
        elif green:
            v = int(56 - 24 * t)
            col = (v, v + 10, v + 4, 255)
        else:
            v = int(68 - 30 * t)
            col = (v, v + 2, v + 6, 255)
        pd.line([(16, dy), (W - 16, dy)], fill=col)

    plate_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(plate_mask).rounded_rectangle([16, 14, W - 16, H - 14], radius=36, fill=255)
    plate.putalpha(plate_mask)
    plate = _add_brushed_metal_grain(plate, 16, 14, W - 16, H - 14, strength=4)
    canvas = Image.alpha_composite(canvas, plate)

    d = ImageDraw.Draw(canvas)
    border_hi = (255, 255, 255, 200) if light else ((90, 210, 135, 95) if green else (120, 145, 185, 85))
    d.rounded_rectangle([16, 14, W - 16, H - 14], radius=36, outline=border_hi, width=2)

    nx1, ny1, nx2, ny2 = 44, 42, W - 44, H - 42
    niche_bg = (218, 224, 232, 255) if light else ((16, 26, 20, 255) if green else (20, 22, 28, 255))
    d.rounded_rectangle([nx1, ny1, nx2, ny2], radius=26, fill=niche_bg)
    d.rounded_rectangle(
        [nx1, ny1, nx2, ny2],
        radius=26,
        outline=(180, 188, 198, 255) if light else ((58, 150, 92, 130) if green else (70, 78, 92, 140)),
        width=2,
    )

    div_col = (192, 200, 210, 255) if light else ((48, 130, 78, 110) if green else (56, 62, 74, 130))
    y_div1 = 448
    y_div2 = 774
    d.line([(nx1 + 26, y_div1), (nx2 - 26, y_div1)], fill=div_col, width=2)
    d.line([(nx1 + 26, y_div2), (nx2 - 26, y_div2)], fill=div_col, width=2)

    for sx, sy in [(32, 30), (W - 32, 30), (32, H - 30), (W - 32, H - 30)]:
        _draw_screw(d, sx, sy, r=10, light_theme=light)

    bx = nx1 / float(W)
    by = (H - ny2) / float(H)
    bw = (nx2 - nx1) / float(W)
    bh = (ny2 - ny1) / float(H)
    br = 26 / float(H)

    meta = {
        "W": W,
        "H": H,
        "niche": (nx1, ny1, nx2, ny2),
        "div1": y_div1,
        "div2": y_div2,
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


def save_settings_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    panel_dark, panel_meta = generate_settings_panel_png(theme="dark")
    panel_green, _ = generate_settings_panel_png(theme="green")
    panel_light, _ = generate_settings_panel_png(theme="light")

    theme_icons = {tid: generate_theme_icon_png(tid) for tid in ("green", "light", "dark")}
    avatars = build_all_avatars(out_size=256, ss=4)

    def to_b64(img):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    out_path = os.path.join(OUTPUT_DIR, "settings_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""HD-текстуры консоли настроек, иконок тем и модульных аватаров."""\n\n')
        f.write(f"SETTINGS_PANEL_META = {repr(panel_meta)}\n\n")
        f.write(f'PANEL_DARK_B64 = "{to_b64(panel_dark)}"\n')
        f.write(f'PANEL_GREEN_B64 = "{to_b64(panel_green)}"\n')
        f.write(f'PANEL_LIGHT_B64 = "{to_b64(panel_light)}"\n\n')
        f.write("THEME_ICONS_B64 = {\n")
        for tid, img in theme_icons.items():
            f.write(f'    "{tid}": "{to_b64(img)}",\n')
        f.write("}\n\n")
        f.write("AVATARS_B64 = {\n")
        for name, img in avatars.items():
            f.write(f'    "{name}": "{to_b64(img)}",\n')
        f.write("}\n")

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import flag_assets, settings_assets\n")

    print(f"[OK] Сгенерированы ассеты настроек ({len(avatars)} ав.): {out_path}")


if __name__ == "__main__":
    save_settings_assets()
