# paywall_utils/paywall_generator.py
import base64
import io
import os
import random
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "paywall")


def _add_brushed_metal_grain(img, x1, y1, x2, y2, strength=4):
    """Деликатная горизонтальная шлифовка алюминия."""
    rng = random.Random(204)
    grain = Image.new("RGBA", img.size, (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(grain)
    for y in range(y1, y2 + 1):
        delta = rng.randint(-strength, strength)
        if delta > 0:
            g_draw.line([(x1, y), (x2, y)], fill=(255, 255, 255, delta))
        elif delta < 0:
            g_draw.line([(x1, y), (x2, y)], fill=(0, 0, 0, -delta))
    return Image.alpha_composite(img, grain)


def generate_plan_card_png(theme="dark"):
    """Генерирует 4x SSAA рэковую карточку тарифа (стойка 54px, без вшитых винтов)."""
    W, H = 960, 184
    SS = 4
    SW, SH = W * SS, H * SS

    light = theme == "light"
    green = theme == "green"

    canvas = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    pad = 6 * SS
    x1, y1 = pad, pad
    x2, y2 = SW - pad, SH - pad
    radius = 28 * SS

    # 1. Металлический корпус
    plate = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    p_draw = ImageDraw.Draw(plate)
    for y in range(y1, y2 + 1):
        t = (y - y1) / max(1, (y2 - y1))
        if light:
            v = int(234 - 30 * t)
            col = (v, v + 2, v + 4, 252)
        else:
            if t < 0.14:
                v = int(78 - 25 * (t / 0.14))
            elif t < 0.88:
                v = int(53 - 23 * ((t - 0.14) / 0.74))
            else:
                v = int(30 - 8 * ((t - 0.88) / 0.12))
            col = (v, v + 2, v + 4, 252)
        p_draw.line([(x1, y), (x2, y)], fill=col)

    plate = _add_brushed_metal_grain(plate, x1, y1, x2, y2, strength=4)
    mask = Image.new("L", (SW, SH), 0)
    ImageDraw.Draw(mask).rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=255)
    canvas.paste(plate, (0, 0), mask)

    # 2. Внешняя фаска корпуса
    bevel = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    bv_draw = ImageDraw.Draw(bevel)
    bv_draw.rounded_rectangle(
        [x1, y1, x2, y2],
        radius=radius,
        outline=(255, 255, 255, 200 if light else 90),
        width=2 * SS,
    )
    bv_draw.rounded_rectangle(
        [x1 + 2 * SS, y1 + 2 * SS, x2 - 2 * SS, y2 - 2 * SS],
        radius=radius - 2 * SS,
        outline=(0, 0, 0, 55 if light else 175),
        width=2 * SS,
    )
    canvas.paste(Image.alpha_composite(canvas, bevel), (0, 0), mask)

    # 3. Утопленная внутренняя ниша (единая стойка 54px: x1 + 48 = 54)
    bay_x1 = x1 + 48 * SS
    bay_x2 = x2 - 48 * SS
    bay_y1 = y1 + 14 * SS
    bay_y2 = y2 - 14 * SS
    bay_r = 20 * SS

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [bay_x1 - 2 * SS, bay_y1 - 2 * SS, bay_x2 + 2 * SS, bay_y2 + 2 * SS],
        radius=bay_r + 2 * SS,
        outline=(255, 255, 255, 165 if light else 48),
        width=2 * SS,
    )

    if light:
        bay_fill = (196, 202, 208, 255)
        shadow_alpha = 110
    elif green:
        bay_fill = (20, 25, 27, 255)
        shadow_alpha = 220
    else:
        bay_fill = (15, 18, 22, 255)
        shadow_alpha = 235

    bay = Image.new("RGBA", (SW, SH), bay_fill)
    bay_sh = Image.new("RGBA", (SW, SH), (0, 0, 0, shadow_alpha))
    ImageDraw.Draw(bay_sh).rounded_rectangle(
        [bay_x1 + 4 * SS, bay_y1 + 6 * SS, bay_x2 - 2 * SS, bay_y2 + 5 * SS],
        radius=bay_r,
        fill=(0, 0, 0, 0),
    )
    bay.alpha_composite(bay_sh.filter(ImageFilter.GaussianBlur(radius=5 * SS)))
    ImageDraw.Draw(bay).rounded_rectangle(
        [bay_x1, bay_y1, bay_x2, bay_y2],
        radius=bay_r,
        outline=(115, 122, 128, 220) if light else (6, 8, 10, 240),
        width=2 * SS,
    )

    bay_mask = Image.new("L", (SW, SH), 0)
    ImageDraw.Draw(bay_mask).rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=255)
    canvas.paste(bay, (0, 0), bay_mask)

    meta = {
        "rim_box_norm": [
            round((bay_x1 / SS) / W, 4),
            round(1.0 - (bay_y2 / SS) / H, 4),
            round(((bay_x2 - bay_x1) / SS) / W, 4),
            round(((bay_y2 - bay_y1) / SS) / H, 4),
        ],
        "rim_radius_norm": round((bay_r / SS) / H, 4),
    }
    return canvas.resize((W, H), Image.Resampling.LANCZOS), meta


def _img_to_b64(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def save_paywall_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    card_dark, meta = generate_plan_card_png("dark")
    card_green, _ = generate_plan_card_png("green")
    card_light, _ = generate_plan_card_png("light")

    out_path = os.path.join(OUTPUT_DIR, "paywall_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""HD-текстуры студийных карточек подписки (Paywall)."""\n\n')
        f.write(f"PLAN_CARD_SIZE = {card_dark.size}\n")
        f.write(f"PLAN_CARD_META = {repr(meta)}\n\n")
        f.write(f'PLAN_DARK_B64 = "{_img_to_b64(card_dark)}"\n')
        f.write(f'PLAN_GREEN_B64 = "{_img_to_b64(card_green)}"\n')
        f.write(f'PLAN_LIGHT_B64 = "{_img_to_b64(card_light)}"\n')

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import paywall_assets\n")

    print(f"[OK] Сгенерированы 4x SSAA текстуры Paywall: {out_path}")


if __name__ == "__main__":
    save_paywall_assets()
