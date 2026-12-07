# notification_utils/notification_generator.py
import base64
import io
import os
import random
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "notifications")


def _add_brushed_metal_grain(img, x1, y1, x2, y2, strength=4):
    """Деликатная горизонтальная шлифовка алюминия."""
    rng = random.Random(404)
    grain = Image.new("RGBA", img.size, (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(grain)
    for y in range(y1, y2 + 1):
        delta = rng.randint(-strength, strength)
        if delta > 0:
            g_draw.line([(x1, y), (x2, y)], fill=(255, 255, 255, delta))
        elif delta < 0:
            g_draw.line([(x1, y), (x2, y)], fill=(0, 0, 0, -delta))
    return Image.alpha_composite(img, grain)


def _draw_screw(draw, sx, sy, r=7, light_theme=False):
    """Рисует аппаратный винт под крест."""
    draw.ellipse(
        [sx - r - 2, sy - r - 2, sx + r + 2, sy + r + 2],
        fill=(115, 121, 127, 220) if light_theme else (8, 10, 12, 240),
    )
    draw.ellipse(
        [sx - r, sy - r, sx + r, sy + r],
        fill=(198, 205, 211, 255) if light_theme else (88, 94, 102, 255),
        outline=(245, 248, 250, 200) if light_theme else (150, 158, 168, 160),
        width=1,
    )
    slot_col = (85, 90, 96, 230) if light_theme else (22, 25, 28, 240)
    half = max(3, r // 2)
    draw.line([(sx - half, sy), (sx + half, sy)], fill=slot_col, width=2)
    draw.line([(sx, sy - half), (sx, sy + half)], fill=slot_col, width=2)


def generate_toast_panel_png(light_theme=False, green_theme=False):
    """Генерирует рэковую рамку уведомления с 4 винтами."""
    W, H = 960, 132
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    # Мягкая внешняя тень для читаемости поверх экрана
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(
        [6, 6, W - 6, H - 2], radius=28, fill=(0, 0, 0, 110 if light_theme else 185)
    )
    canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(radius=4)))

    x1, y1 = 6, 4
    x2, y2 = W - 6, H - 6
    radius = 26

    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    p_draw = ImageDraw.Draw(plate)
    for y in range(y1, y2 + 1):
        t = (y - y1) / max(1, (y2 - y1))
        if light_theme:
            v = int(236 - 28 * t)
            col = (v, v + 2, v + 4, 254)
        else:
            if t < 0.14:
                v = int(80 - 24 * (t / 0.14))
            elif t < 0.88:
                v = int(56 - 24 * ((t - 0.14) / 0.74))
            else:
                v = int(32 - 8 * ((t - 0.88) / 0.12))
            col = (v, v + 2, v + 4, 254)
        p_draw.line([(x1, y), (x2, y)], fill=col)

    plate = _add_brushed_metal_grain(plate, x1, y1, x2, y2, strength=4)
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=255)
    canvas.paste(plate, (0, 0), mask)

    bevel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bv_draw = ImageDraw.Draw(bevel)
    bv_draw.rounded_rectangle(
        [x1, y1, x2, y2],
        radius=radius,
        outline=(255, 255, 255, 200 if light_theme else 95),
        width=2,
    )
    bv_draw.rounded_rectangle(
        [x1 + 2, y1 + 2, x2 - 2, y2 - 2],
        radius=radius - 2,
        outline=(0, 0, 0, 55 if light_theme else 175),
        width=2,
    )
    canvas.paste(Image.alpha_composite(canvas, bevel), (0, 0), mask)

    side_ear_w = 46
    top_bot_h = 13
    bay_x1, bay_y1 = x1 + side_ear_w, y1 + top_bot_h
    bay_x2, bay_y2 = x2 - side_ear_w, y2 - top_bot_h
    bay_r = 18

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [bay_x1 - 2, bay_y1 - 1, bay_x2 + 2, bay_y2 + 2],
        radius=bay_r + 2,
        outline=(255, 255, 255, 165 if light_theme else 48),
        width=2,
    )

    bay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    b_draw = ImageDraw.Draw(bay)
    if light_theme:
        bay_fill = (204, 210, 216, 255)
        shadow_alpha = 100
    elif green_theme:
        bay_fill = (22, 28, 26, 252)
        shadow_alpha = 215
    else:
        bay_fill = (15, 18, 22, 255)
        shadow_alpha = 235
    b_draw.rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=bay_fill)

    bay_sh = Image.new("RGBA", (W, H), (0, 0, 0, shadow_alpha))
    ImageDraw.Draw(bay_sh).rounded_rectangle(
        [bay_x1 + 4, bay_y1 + 6, bay_x2 - 2, bay_y2 + 5], radius=bay_r, fill=(0, 0, 0, 0)
    )
    bay.alpha_composite(bay_sh.filter(ImageFilter.GaussianBlur(radius=5)))

    bay_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(bay_mask).rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=255)
    canvas.paste(bay, (0, 0), bay_mask)

    screw_x = x1 + side_ear_w // 2
    for sx, sy in [
        (screw_x, y1 + 24),
        (W - screw_x, y1 + 24),
        (screw_x, y2 - 24),
        (W - screw_x, y2 - 24),
    ]:
        _draw_screw(draw, sx, sy, r=7, light_theme=light_theme)

    meta = {
        "rim_box_norm": [
            round(bay_x1 / W, 4),
            round(1.0 - bay_y2 / H, 4),
            round((bay_x2 - bay_x1) / W, 4),
            round((bay_y2 - bay_y1) / H, 4),
        ],
        "rim_radius_norm": round(bay_r / H, 4),
    }
    return canvas, meta


def save_notification_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    panel_dark, panel_meta = generate_toast_panel_png(light_theme=False, green_theme=False)
    panel_green, _ = generate_toast_panel_png(light_theme=False, green_theme=True)
    panel_light, _ = generate_toast_panel_png(light_theme=True, green_theme=False)

    def to_b64(img):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    out_path = os.path.join(OUTPUT_DIR, "notification_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""HD-текстуры рэковых плашек уведомлений."""\n\n')
        f.write(f"PANEL_SIZE = {panel_dark.size}\n")
        f.write(f"PANEL_META = {repr(panel_meta)}\n\n")
        f.write(f'PANEL_DARK_B64 = "{to_b64(panel_dark)}"\n')
        f.write(f'PANEL_GREEN_B64 = "{to_b64(panel_green)}"\n')
        f.write(f'PANEL_LIGHT_B64 = "{to_b64(panel_light)}"\n')

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import notification_assets\n")

    print(f"[OK] Сгенерированы HD-текстуры для notification_utils: {out_path}")


if __name__ == "__main__":
    save_notification_assets()
