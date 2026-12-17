# help_utils/help_generator.py
"""
Генератор HD-текстур для экрана помощи (HelpScreen):
1. Металлическая рэковая консоль под 3 темы (dark, green, light) без вшитых винтов и рамок.
2. Персонажи-аватары без круглых рамок (напрямую из settings_utils.avatars).
"""

import base64
import io
import os
import random
import sys
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from settings_utils.avatars import AVATAR_MODULES

OUTPUT_DIR = os.path.join(BASE_DIR, "data", "help")


def _add_brushed_metal_grain(img, x1, y1, x2, y2, strength=4):
    w, h = int(x2 - x1), int(y2 - y1)
    if w <= 0 or h <= 0:
        return img
    rng = random.Random(505)
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for row in range(0, h, 2):
        delta = rng.randint(-strength, strength)
        col = (255, 255, 255, delta) if delta > 0 else (0, 0, 0, -delta)
        od.line([(0, row), (w, row)], fill=col)
    img.alpha_composite(overlay, (int(x1), int(y1)))
    return img


def generate_help_panel_png(theme="dark"):
    """Генерирует рэковую консоль 960x1360 (стойка 54px, без вшитых винтов и рамок)."""
    W, H = 960, 1360
    light = theme == "light"
    green = theme == "green"

    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    x1, y1 = 8, 8
    x2, y2 = W - 8, H - 8
    radius = 32

    # 1. Шлифованная металлическая плита
    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(plate)
    for dy in range(y1, y2 + 1):
        t = (dy - y1) / max(1, (y2 - y1))
        if light:
            v = int(234 - 32 * t)
            col = (v, v + 2, v + 5, 254)
        else:
            if t < 0.05:
                v = int(76 - 22 * (t / 0.05))
            elif t < 0.95:
                v = int(54 - 22 * ((t - 0.05) / 0.90))
            else:
                v = int(32 - 8 * ((t - 0.95) / 0.05))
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

    # 3. Утопленная центральная ниша (единая стойка 54px: nx1 = 8 + 46 = 54)
    nx1, ny1, nx2, ny2 = x1 + 46, y1 + 26, x2 - 46, y2 - 26
    nr = 22

    bay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bay_d = ImageDraw.Draw(bay)
    niche_bg = (228, 233, 237, 255) if light else ((20, 25, 27, 255) if green else (15, 18, 22, 255))
    bay_d.rounded_rectangle([nx1, ny1, nx2, ny2], radius=nr, fill=niche_bg)

    bay_sh = Image.new("RGBA", (W, H), (0, 0, 0, 95 if light else (220 if green else 235)))
    ImageDraw.Draw(bay_sh).rounded_rectangle([nx1 + 4, ny1 + 8, nx2 - 2, ny2 + 6], radius=nr, fill=(0, 0, 0, 0))
    bay.alpha_composite(bay_sh.filter(ImageFilter.GaussianBlur(7)))

    bay_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(bay_mask).rounded_rectangle([nx1, ny1, nx2, ny2], radius=nr, fill=255)
    canvas.paste(bay, (0, 0), bay_mask)

    return canvas


def _img_to_b64(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def save_help_assets():
    """Генерирует панель консоли (3 темы) и персонажей-аватаров БЕЗ круглых рамок в data/help/help_assets.py."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out_path = os.path.join(OUTPUT_DIR, "help_assets.py")

    panels = {
        tid: _img_to_b64(generate_help_panel_png(tid))
        for tid in ("dark", "green", "light")
    }

    raw_avatars = {
        mod.AVATAR_KEY: _img_to_b64(mod.build_avatar(out_size=256, ss=4))
        for mod in AVATAR_MODULES
    }

    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""Автоматически сгенерированные HD-ассеты экрана помощи (Base64)."""\n\n')
        f.write(f'PANEL_DARK_B64 = "{panels["dark"]}"\n')
        f.write(f'PANEL_GREEN_B64 = "{panels["green"]}"\n')
        f.write(f'PANEL_LIGHT_B64 = "{panels["light"]}"\n\n')

        f.write("RAW_AVATARS_B64 = {\n")
        for key, b64_str in raw_avatars.items():
            f.write(f'    "{key}": "{b64_str}",\n')
        f.write("}\n")

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import help_assets\n")

    print(f"[OK] Ассеты экрана помощи (панели + аватары без рамок) сохранены в: {out_path}")


if __name__ == "__main__":
    save_help_assets()
