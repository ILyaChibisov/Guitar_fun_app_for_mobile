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


def _draw_screw(draw, sx, sy, r=9, light_theme=False):
    """Рисует студийный винт под крест."""
    draw.ellipse(
        [sx - r - 2, sy - r - 2, sx + r + 2, sy + r + 2],
        fill=(110, 116, 122, 220) if light_theme else (8, 10, 12, 240),
    )
    draw.ellipse(
        [sx - r, sy - r, sx + r, sy + r],
        fill=(195, 202, 208, 255) if light_theme else (88, 94, 102, 255),
        outline=(245, 248, 250, 200) if light_theme else (150, 158, 168, 160),
        width=1,
    )
    slot_col = (85, 90, 96, 230) if light_theme else (22, 25, 28, 240)
    half = max(4, r // 2)
    draw.line([(sx - half, sy), (sx + half, sy)], fill=slot_col, width=2)
    draw.line([(sx, sy - half), (sx, sy + half)], fill=slot_col, width=2)


def generate_stats_panel_png(theme="dark"):
    """Генерирует единую студийную рэковую панель 960x1160 для экрана статистики."""
    W, H = 960, 1160
    light_theme = theme == "light"
    green_theme = theme == "green"
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    pad = 8
    x1, y1 = pad, pad
    x2, y2 = W - pad, H - pad
    radius = 36

    # 1. Шлифованная металлическая плита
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

    # 2. Двойная внешняя фаска
    bevel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bv_draw = ImageDraw.Draw(bevel)
    bv_draw.rounded_rectangle(
        [x1, y1, x2, y2],
        radius=radius,
        outline=(255, 255, 255, 195 if light_theme else 90),
        width=2,
    )
    bv_draw.rounded_rectangle(
        [x1 + 2, y1 + 2, x2 - 2, y2 - 2],
        radius=radius - 2,
        outline=(0, 0, 0, 60 if light_theme else 175),
        width=2,
    )
    canvas.paste(Image.alpha_composite(canvas, bevel), (0, 0), mask)

    # 3. Утопленная центральная ниша
    bay_x1, bay_y1 = x1 + 42, y1 + 22
    bay_x2, bay_y2 = x2 - 42, y2 - 22
    bay_r = 24

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [bay_x1 - 2, bay_y1 - 1, bay_x2 + 2, bay_y2 + 3],
        radius=bay_r + 2,
        outline=(255, 255, 255, 165 if light_theme else 50),
        width=2,
    )

    bay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    b_draw = ImageDraw.Draw(bay)
    if light_theme:
        bay_fill = (232, 236, 238, 255)
        shadow_alpha = 110
    elif green_theme:
        bay_fill = (18, 24, 22, 248)
        shadow_alpha = 225
    else:
        bay_fill = (14, 16, 20, 255)
        shadow_alpha = 240

    b_draw.rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=bay_fill)
    bay_sh = Image.new("RGBA", (W, H), (0, 0, 0, shadow_alpha))
    ImageDraw.Draw(bay_sh).rounded_rectangle(
        [bay_x1 + 4, bay_y1 + 8, bay_x2 - 2, bay_y2 + 6], radius=bay_r, fill=(0, 0, 0, 0)
    )
    bay.alpha_composite(bay_sh.filter(ImageFilter.GaussianBlur(radius=7)))

    bay_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(bay_mask).rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=255)
    canvas.paste(bay, (0, 0), bay_mask)

    # 4. Четыре аппаратных винта
    for sx, sy in [
        (x1 + 21, y1 + 30),
        (x2 - 21, y1 + 30),
        (x1 + 21, y2 - 30),
        (x2 - 21, y2 - 30),
    ]:
        _draw_screw(draw, sx, sy, r=10, light_theme=light_theme)

    meta = {
        "bay_box_norm": [
            round(bay_x1 / W, 4),
            round(1.0 - bay_y2 / H, 4),
            round((bay_x2 - bay_x1) / W, 4),
            round((bay_y2 - bay_y1) / H, 4),
        ],
        "bay_radius_norm": round(bay_r / H, 4),
    }
    return canvas, meta


def generate_led_window_png(light_theme=False):
    """Генерирует утопленное тёмное стекло LED-дисплея 420x120 для счётчиков сводки."""
    W, H = 420, 120
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    x1, y1, x2, y2 = 4, 4, W - 4, H - 4
    r = 18

    draw.rounded_rectangle(
        [x1 - 2, y1 - 1, x2 + 2, y2 + 2],
        radius=r + 2,
        outline=(255, 255, 255, 175 if light_theme else 52),
        width=2,
    )

    scr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(scr)
    fill_col = (22, 28, 26, 250) if light_theme else (7, 10, 9, 252)
    s_draw.rounded_rectangle([x1, y1, x2, y2], radius=r, fill=fill_col)
    # Верхний стеклянный блик
    s_draw.rounded_rectangle(
        [x1 + 6, y1 + 4, x2 - 6, y1 + int((y2 - y1) * 0.36)],
        radius=r - 4,
        fill=(255, 255, 255, 16),
    )

    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle([x1, y1, x2, y2], radius=r, fill=255)
    canvas.paste(scr, (0, 0), mask)
    return canvas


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

    print(f"[OK] Сгенерированы ассеты статистики: {out_path}")


if __name__ == "__main__":
    save_stats_assets()
