# admin_stats_utils/stats_generator.py
import base64
import io
import os
import random
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "admin_stats")


def _add_brushed_metal_grain(img, x1, y1, x2, y2, strength=4):
    """Горизонтальная шлифовка алюминия."""
    rng = random.Random(777)
    grain = Image.new("RGBA", img.size, (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(grain)
    for y in range(y1, y2 + 1):
        delta = rng.randint(-strength, strength)
        if delta > 0:
            g_draw.line([(x1, y), (x2, y)], fill=(255, 255, 255, delta))
        elif delta < 0:
            g_draw.line([(x1, y), (x2, y)], fill=(0, 0, 0, -delta))
    return Image.alpha_composite(img, grain)


def generate_stats_panel_png(theme="dark"):
    """Генерирует 4x SSAA студийную рэковую панель 960x880 для экрана статистики (стойка 54px, без вшитых винтов)."""
    OUT_W, OUT_H = 960, 880
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS

    light_theme = theme == "light"
    green_theme = theme == "green"
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    pad = 6 * SS
    x1, y1 = pad, pad
    x2, y2 = W - pad, H - pad
    radius = 32 * SS

    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    p_draw = ImageDraw.Draw(plate)
    for y in range(y1, y2 + 1):
        t = (y - y1) / max(1, (y2 - y1))
        if light_theme:
            v = int(230 - 32 * t)
            col = (v, v + 2, v + 4, 252)
        else:
            if t < 0.05:
                v = int(78 - 24 * (t / 0.05))
            elif t < 0.95:
                v = int(54 - 22 * ((t - 0.05) / 0.90))
            else:
                v = int(32 - 10 * ((t - 0.95) / 0.05))
            col = (v, v + 2, v + 4, 252)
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
        outline=(255, 255, 255, 195 if light_theme else 90),
        width=2 * SS,
    )
    bv_draw.rounded_rectangle(
        [x1 + 2 * SS, y1 + 2 * SS, x2 - 2 * SS, y2 - 2 * SS],
        radius=radius - 2 * SS,
        outline=(0, 0, 0, 60 if light_theme else 175),
        width=2 * SS,
    )
    canvas.paste(Image.alpha_composite(canvas, bevel), (0, 0), mask)

    # Единая боковая стойка 54px (x1 + 48 = 54)
    bay_x1, bay_y1 = x1 + 48 * SS, y1 + 20 * SS
    bay_x2, bay_y2 = x2 - 48 * SS, y2 - 20 * SS
    bay_r = 22 * SS

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [bay_x1 - 2 * SS, bay_y1 - 2 * SS, bay_x2 + 2 * SS, bay_y2 + 2 * SS],
        radius=bay_r + 2 * SS,
        outline=(255, 255, 255, 165 if light_theme else 48),
        width=2 * SS,
    )

    bay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    b_draw = ImageDraw.Draw(bay)
    if light_theme:
        bay_fill = (228, 233, 237, 255)
        shadow_alpha = 105
    elif green_theme:
        bay_fill = (20, 25, 27, 255)
        shadow_alpha = 220
    else:
        bay_fill = (15, 18, 22, 255)
        shadow_alpha = 235

    b_draw.rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=bay_fill)
    bay_sh = Image.new("RGBA", (W, H), (0, 0, 0, shadow_alpha))
    ImageDraw.Draw(bay_sh).rounded_rectangle(
        [bay_x1 + 4 * SS, bay_y1 + 8 * SS, bay_x2 - 2 * SS, bay_y2 + 6 * SS],
        radius=bay_r,
        fill=(0, 0, 0, 0),
    )
    bay.alpha_composite(bay_sh.filter(ImageFilter.GaussianBlur(radius=7 * SS)))
    ImageDraw.Draw(bay).rounded_rectangle(
        [bay_x1, bay_y1, bay_x2, bay_y2],
        radius=bay_r,
        outline=(115, 122, 128, 220) if light_theme else (6, 8, 10, 240),
        width=2 * SS,
    )

    bay_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(bay_mask).rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=255)
    canvas.paste(bay, (0, 0), bay_mask)

    meta = {
        "bay_box_norm": [
            round((bay_x1 / SS) / OUT_W, 4),
            round(1.0 - (bay_y2 / SS) / OUT_H, 4),
            round(((bay_x2 - bay_x1) / SS) / OUT_W, 4),
            round(((bay_y2 - bay_y1) / SS) / OUT_H, 4),
        ],
        "bay_radius_norm": round((bay_r / SS) / OUT_H, 4),
    }
    return canvas.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS), meta


def generate_led_window_png(light_theme=False):
    """Генерирует 4x SSAA утопленное тёмное стекло LED-дисплея 420x120 для счётчиков сводки."""
    OUT_W, OUT_H = 420, 120
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS

    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    x1, y1, x2, y2 = 4 * SS, 4 * SS, W - 4 * SS, H - 4 * SS
    r = 18 * SS

    draw.rounded_rectangle(
        [x1 - 2 * SS, y1 - 1 * SS, x2 + 2 * SS, y2 + 2 * SS],
        radius=r + 2 * SS,
        outline=(255, 255, 255, 175 if light_theme else 52),
        width=2 * SS,
    )

    scr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(scr)
    fill_col = (22, 28, 26, 250) if light_theme else (7, 10, 9, 252)
    s_draw.rounded_rectangle([x1, y1, x2, y2], radius=r, fill=fill_col)
    s_draw.rounded_rectangle(
        [x1 + 6 * SS, y1 + 4 * SS, x2 - 6 * SS, y1 + int((y2 - y1) * 0.36)],
        radius=r - 4 * SS,
        fill=(255, 255, 255, 16),
    )

    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle([x1, y1, x2, y2], radius=r, fill=255)
    canvas.paste(scr, (0, 0), mask)
    return canvas.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS)


def save_stats_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    panel_dark, panel_meta = generate_stats_panel_png(theme="dark")
    panel_green, _ = generate_stats_panel_png(theme="green")
    panel_light, _ = generate_stats_panel_png(theme="light")

    led_dark = generate_led_window_png(light_theme=False)
    led_light = generate_led_window_png(light_theme=True)

    def to_b64(img):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    out_path = os.path.join(OUTPUT_DIR, "stats_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""HD-текстуры консоли статистики песен и LED-дисплеев."""\n\n')
        f.write(f"STATS_PANEL_META = {repr(panel_meta)}\n\n")
        f.write(f'PANEL_DARK_B64 = "{to_b64(panel_dark)}"\n')
        f.write(f'PANEL_GREEN_B64 = "{to_b64(panel_green)}"\n')
        f.write(f'PANEL_LIGHT_B64 = "{to_b64(panel_light)}"\n\n')
        f.write(f'LED_DARK_B64 = "{to_b64(led_dark)}"\n')
        f.write(f'LED_LIGHT_B64 = "{to_b64(led_light)}"\n')

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import stats_assets\n")

    print(f"[OK] Сгенерированы 4x SSAA ассеты статистики: {out_path}")


if __name__ == "__main__":
    save_stats_assets()
