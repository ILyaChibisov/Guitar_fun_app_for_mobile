# metronome_utils/metronome_generator.py
import base64
import io
import math
import os
import random
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "metronome")

SSAA = 4


def _add_wood_grain(img, poly_pts, seed=42):
    """Накладывает реалистичную текстуру волокон красного дерева на корпус."""
    rng = random.Random(seed)
    w, h = img.size
    grain = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(grain)

    xs = [p[0] for p in poly_pts]
    ys = [p[1] for p in poly_pts]
    min_x, max_x = int(min(xs)), int(max(xs))
    min_y, max_y = int(min(ys)), int(max(ys))

    for x in range(min_x, max_x, 2 * SSAA):
        alpha = rng.randint(6, 20)
        is_dark = rng.random() > 0.42
        col = (32, 12, 5, alpha) if is_dark else (188, 118, 66, alpha // 2)
        pts = []
        phase = rng.uniform(0, math.pi * 2)
        freq = rng.uniform(0.002, 0.006)
        amp = rng.uniform(1.5, 4.0) * SSAA
        for y in range(min_y, max_y + 16 * SSAA, 16 * SSAA):
            wx = x + math.sin(y * freq + phase) * amp
            pts.append((wx, y))
        if len(pts) > 1:
            draw.line(pts, fill=col, width=rng.randint(1, 2) * SSAA)

    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(poly_pts, fill=255)
    grain_masked = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    grain_masked.paste(grain, (0, 0), mask)
    return Image.alpha_composite(img, grain_masked)


def _draw_linear_gradient_poly(canvas, poly_pts, color_left, color_right):
    """Заливает многоугольник горизонтальным градиентом с антиалиасингом."""
    w, h = canvas.size
    xs = [p[0] for p in poly_pts]
    ys = [p[1] for p in poly_pts]
    min_x, max_x = int(min(xs)), int(max(xs))
    min_y, max_y = int(min(ys)), int(max(ys))

    grad = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(grad)
    span = max(1, max_x - min_x)
    for x in range(min_x, max_x + 1):
        t = (x - min_x) / span
        r = int(color_left[0] + (color_right[0] - color_left[0]) * t)
        g = int(color_left[1] + (color_right[1] - color_left[1]) * t)
        b = int(color_left[2] + (color_right[2] - color_left[2]) * t)
        g_draw.line([(x, min_y), (x, max_y)], fill=(r, g, b, 255))

    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(poly_pts, fill=255)
    canvas.paste(grad, (0, 0), mask)


def generate_graphite_metronome():
    """Генерирует HD-корпус классического деревянного метронома и текстуру маятника (4x SSAA)."""
    W, H = 640 * SSAA, 840 * SSAA
    cx = 288 * SSAA

    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    # 1. Мягкая контактная тень под основанием
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow)
    s_draw.ellipse(
        [cx - 190 * SSAA, 742 * SSAA, cx + 225 * SSAA, 782 * SSAA],
        fill=(0, 0, 0, 145),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=14 * SSAA))
    canvas = Image.alpha_composite(canvas, shadow)

    # 2. Заводной ключ справа (латунь)
    key_x = cx + 178 * SSAA
    key_y = 665 * SSAA
    draw = ImageDraw.Draw(canvas)
    draw.rectangle(
        [cx + 135 * SSAA, key_y - 6 * SSAA, key_x + 8 * SSAA, key_y + 6 * SSAA],
        fill=(145, 112, 52, 255),
    )
    draw.rectangle(
        [cx + 135 * SSAA, key_y - 3 * SSAA, key_x + 8 * SSAA, key_y],
        fill=(228, 194, 118, 255),
    )
    draw.ellipse(
        [key_x, key_y - 26 * SSAA, key_x + 36 * SSAA, key_y + 26 * SSAA],
        fill=(196, 156, 76, 255),
        outline=(118, 86, 34, 255),
        width=3 * SSAA,
    )
    draw.ellipse(
        [key_x + 8 * SSAA, key_y - 16 * SSAA, key_x + 28 * SSAA, key_y + 16 * SSAA],
        fill=(0, 0, 0, 0),
        outline=(240, 212, 138, 220),
        width=2 * SSAA,
    )

    # 3. Координаты пирамидального корпуса с 3D-гранью справа
    top_y = 62 * SSAA
    bot_y = 758 * SSAA
    top_half_w = 54 * SSAA
    bot_half_w = 166 * SSAA
    side_top_w = 18 * SSAA
    side_bot_w = 46 * SSAA

    front_poly = [
        (cx - top_half_w, top_y),
        (cx + top_half_w, top_y),
        (cx + bot_half_w, bot_y),
        (cx - bot_half_w, bot_y),
    ]
    side_poly = [
        (cx + top_half_w, top_y),
        (cx + top_half_w + side_top_w, top_y + 8 * SSAA),
        (cx + bot_half_w + side_bot_w, bot_y - 12 * SSAA),
        (cx + bot_half_w, bot_y),
    ]

    _draw_linear_gradient_poly(canvas, front_poly, (164, 102, 56), (112, 64, 32))
    canvas = _add_wood_grain(canvas, front_poly, seed=101)

    _draw_linear_gradient_poly(canvas, side_poly, (84, 46, 22), (46, 24, 10))
    canvas = _add_wood_grain(canvas, side_poly, seed=202)

    draw = ImageDraw.Draw(canvas)
    draw.line(
        [(cx - top_half_w, top_y), (cx - bot_half_w, bot_y)],
        fill=(212, 148, 94, 190),
        width=3 * SSAA,
    )
    draw.line(
        [(cx + top_half_w, top_y), (cx + bot_half_w, bot_y)],
        fill=(226, 162, 104, 180),
        width=3 * SSAA,
    )

    # 4. Верхняя крышка-корона
    cap_poly = [
        (cx - top_half_w - 8 * SSAA, top_y - 18 * SSAA),
        (cx + top_half_w + 8 * SSAA, top_y - 18 * SSAA),
        (cx + top_half_w + side_top_w + 6 * SSAA, top_y - 10 * SSAA),
        (cx + top_half_w + 4 * SSAA, top_y + 4 * SSAA),
        (cx - top_half_w - 4 * SSAA, top_y + 4 * SSAA),
    ]
    _draw_linear_gradient_poly(canvas, cap_poly, (152, 92, 48), (82, 46, 22))
    draw.line(
        [(cx - top_half_w - 8 * SSAA, top_y - 18 * SSAA), (cx + top_half_w + 8 * SSAA, top_y - 18 * SSAA)],
        fill=(224, 166, 112, 210),
        width=2 * SSAA,
    )

    # 5. Внутренняя углублённая ниша под маятник
    well_top_y = 112 * SSAA
    well_bot_y = 532 * SSAA
    well_top_w = 34 * SSAA
    well_bot_w = 88 * SSAA
    well_poly = [
        (cx - well_top_w, well_top_y),
        (cx + well_top_w, well_top_y),
        (cx + well_bot_w, well_bot_y),
        (cx - well_bot_w, well_bot_y),
    ]
    _draw_linear_gradient_poly(canvas, well_poly, (22, 14, 10), (42, 26, 18))

    # Фаска вокруг ниши
    draw.line(
        [(cx - well_top_w, well_top_y), (cx - well_bot_w, well_bot_y), (cx + well_bot_w, well_bot_y)],
        fill=(196, 134, 82, 190),
        width=3 * SSAA,
    )
    draw.line(
        [(cx - well_top_w, well_top_y), (cx + well_top_w, well_top_y), (cx + well_bot_w, well_bot_y)],
        fill=(36, 18, 8, 230),
        width=4 * SSAA,
    )

    # 6. Центральная шкала темпа (серебристо-графитовая пластина с делениями)
    scale_top_y = 132 * SSAA
    scale_bot_y = 492 * SSAA
    scale_w = 18 * SSAA
    draw.rounded_rectangle(
        [cx - scale_w, scale_top_y, cx + scale_w, scale_bot_y],
        radius=4 * SSAA,
        fill=(56, 60, 66, 255),
        outline=(150, 156, 164, 210),
        width=2 * SSAA,
    )
    num_ticks = 15
    for i in range(num_ticks):
        ty = scale_top_y + 16 * SSAA + i * ((scale_bot_y - scale_top_y - 32 * SSAA) / (num_ticks - 1))
        is_major = (i % 2 == 0)
        tw = 11 * SSAA if is_major else 6 * SSAA
        col = (232, 236, 240, 230) if is_major else (168, 174, 182, 180)
        draw.line([(cx - tw, ty), (cx - 3 * SSAA, ty)], fill=col, width=2 * SSAA)
        draw.line([(cx + 3 * SSAA, ty), (cx + tw, ty)], fill=col, width=2 * SSAA)

    # 7. Нижний плинтус / цоколь корпуса и латунная табличка с короной
    plinth_top_y = 546 * SSAA
    plinth_poly = [
        (cx - 122 * SSAA, plinth_top_y),
        (cx + 122 * SSAA, plinth_top_y),
        (cx + bot_half_w + 4 * SSAA, bot_y),
        (cx - bot_half_w - 4 * SSAA, bot_y),
    ]
    _draw_linear_gradient_poly(canvas, plinth_poly, (148, 88, 46), (92, 50, 24))
    canvas = _add_wood_grain(canvas, plinth_poly, seed=303)
    draw = ImageDraw.Draw(canvas)
    draw.line(
        [(cx - 122 * SSAA, plinth_top_y), (cx + 122 * SSAA, plinth_top_y)],
        fill=(222, 160, 106, 220),
        width=3 * SSAA,
    )

    # Латунный шильдик с логотипом-короной
    badge_w, badge_h = 34 * SSAA, 26 * SSAA
    bx1, by1 = cx - badge_w // 2, 650 * SSAA
    bx2, by2 = cx + badge_w // 2, by1 + badge_h
    draw.rounded_rectangle(
        [bx1, by1, bx2, by2],
        radius=4 * SSAA,
        fill=(218, 178, 88, 255),
        outline=(118, 86, 32, 255),
        width=2 * SSAA,
    )
    crown_pts = [
        (bx1 + 6 * SSAA, by2 - 6 * SSAA),
        (bx1 + 6 * SSAA, by1 + 8 * SSAA),
        (cx - 5 * SSAA, by1 + 14 * SSAA),
        (cx, by1 + 6 * SSAA),
        (cx + 5 * SSAA, by1 + 14 * SSAA),
        (bx2 - 6 * SSAA, by1 + 8 * SSAA),
        (bx2 - 6 * SSAA, by2 - 6 * SSAA),
    ]
    draw.polygon(crown_pts, fill=(92, 64, 20, 255))

    # Ножки снизу
    for fx in (cx - 136 * SSAA, cx + 112 * SSAA):
        draw.rounded_rectangle(
            [fx, bot_y - 2 * SSAA, fx + 28 * SSAA, bot_y + 10 * SSAA],
            radius=3 * SSAA,
            fill=(42, 24, 12, 255),
        )

    # Плотно обрезаем пустые верхние и нижние поля вокруг корпуса, чтобы метроном заполнял карточку на максимум
    crop_box = (80 * SSAA, 20 * SSAA, 570 * SSAA, 782 * SSAA)
    cropped = canvas.crop(crop_box)

    out_w = 490
    out_h = 762
    final_canvas = cropped.resize((out_w, out_h), Image.Resampling.LANCZOS)

    pivot_x_px = (288 - 4 - 80)
    pivot_y_px = (514 - 20)
    scale_top_px = (148 - 20)
    scale_bot_px = (472 - 20)
    rod_len_px = 452

    meta = {
        "pivot": [round(pivot_x_px / out_w, 4), round(1.0 - pivot_y_px / out_h, 4)],
        "scale_y_range": [
            round(1.0 - scale_bot_px / out_h, 4),
            round(1.0 - scale_top_px / out_h, 4),
        ],
        "rod_length_norm": round(rod_len_px / out_h, 4),
    }

    return final_canvas, meta


def save_classic_graphite_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    img, meta = generate_graphite_metronome()

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64_str = base64.b64encode(buf.getvalue()).decode("utf-8")

    out_path = os.path.join(OUTPUT_DIR, "classic_graphite.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""Автоматически сгенерированный корпус метронома в стиле графитового блока."""\n\n')
        f.write(f"IMAGE_SIZE = {img.size}\n")
        f.write(f"PIVOT_NORM = {meta['pivot']}\n")
        f.write(f"SCALE_Y_RANGE_NORM = {meta['scale_y_range']}\n")
        f.write(f"ROD_LENGTH_NORM = {meta['rod_length_norm']}\n\n")
        f.write(f'BODY_PNG_BASE64 = "{b64_str}"\n')

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import classic_graphite\n")

    print(f"[OK] Сгенерирован графитовый метроном: {out_path}")


if __name__ == "__main__":
    save_classic_graphite_assets()