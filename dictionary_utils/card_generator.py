# dictionary_utils/card_generator.py
import base64
import io
import os
import random
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "dictionary")


def _add_brushed_metal_grain(img, x1, y1, x2, y2, strength=4):
    """Деликатная горизонтальная шлифовка алюминия."""
    rng = random.Random(712)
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


def generate_term_card_png(W=960, H=122, light_theme=False, green_theme=False):
    """Генерирует компактную рэковую рамку карточки термина (H=122, идентично артистам)."""
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    x1, y1 = 2, 2
    x2, y2 = W - 2, H - 2
    radius = 24

    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    p_draw = ImageDraw.Draw(plate)
    for y in range(y1, y2 + 1):
        t = (y - y1) / max(1, (y2 - y1))
        if light_theme:
            v = int(234 - 30 * t)
            col = (v, v + 2, v + 4, 252)
        else:
            if t < 0.14:
                k = t / 0.14
                v = int(78 - 25 * k)
            elif t < 0.88:
                k = (t - 0.14) / 0.74
                v = int(53 - 23 * k)
            else:
                k = (t - 0.88) / 0.12
                v = int(30 - 8 * k)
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
        outline=(255, 255, 255, 200 if light_theme else 90),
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
    top_bot_h = 11
    bay_x1, bay_y1 = x1 + side_ear_w, y1 + top_bot_h
    bay_x2, bay_y2 = x2 - side_ear_w, y2 - top_bot_h
    bay_r = 17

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
        bay_fill = (196, 202, 208, 255)
        shadow_alpha = 110
    elif green_theme:
        bay_fill = (25, 29, 32, 246)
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
        (screw_x, y1 + 23),
        (W - screw_x, y1 + 23),
        (screw_x, y2 - 23),
        (W - screw_x, y2 - 23),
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


def _stylize_metallic_sprite(alpha_mask, light_theme=False):
    """Окрашивает маску иконки в объёмный шлифованный хром/титан с верхней фаской."""
    W, H = alpha_mask.size
    metal = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    m_draw = ImageDraw.Draw(metal)

    for y in range(H):
        t = y / max(1, H - 1)
        if light_theme:
            if t < 0.35:
                v = int(126 - 46 * (t / 0.35))
            elif t < 0.65:
                v = int(80 - 40 * ((t - 0.35) / 0.30))
            else:
                v = int(40 + 42 * ((t - 0.65) / 0.35))
        else:
            if t < 0.34:
                v = int(254 - 34 * (t / 0.34))
            elif t < 0.54:
                v = int(220 - 84 * ((t - 0.34) / 0.20))
            elif t < 0.78:
                v = int(136 + 70 * ((t - 0.54) / 0.24))
            else:
                v = int(206 - 42 * ((t - 0.78) / 0.22))
        m_draw.line([(0, y), (W, y)], fill=(v, v + 2, v + 5, 255))

    metal = _add_brushed_metal_grain(metal, 0, 0, W - 1, H - 1, strength=6)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.paste(metal, (0, 0), alpha_mask)

    shifted_down = Image.new("L", (W, H), 0)
    shifted_down.paste(alpha_mask, (0, 7))
    top_rim = Image.new("L", (W, H), 0)
    p_orig = alpha_mask.load()
    p_down = shifted_down.load()
    p_rim = top_rim.load()
    for y in range(H):
        for x in range(W):
            diff = p_orig[x, y] - p_down[x, y]
            if diff > 0:
                p_rim[x, y] = min(255, int(diff * 0.88))

    rim_layer = Image.new("RGBA", (W, H), (255, 255, 255, 225))
    out_with_rim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out_with_rim.paste(rim_layer, (0, 0), top_rim)
    return Image.alpha_composite(out, out_with_rim)


def generate_books_stack_icon_png():
    """Генерирует 4x SSAA металлическую иконку стопки из 3 книг с закладкой (как на образце)."""
    OUT = 192
    SS = 4
    S = OUT * SS
    W = (255, 255, 255, 255)
    T = (0, 0, 0, 0)

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    def draw_book(y_top, tilt_x=0, has_label=False, has_bookmark=False):
        bh = 168
        y_bot = y_top + bh
        x_spine = 148 + tilt_x
        x_right = 638 + tilt_x
        r_spine = bh // 2

        # 1. Внешний контур переплёта
        d.ellipse([x_spine - r_spine, y_top, x_spine + r_spine, y_bot], fill=W)
        d.rectangle([x_spine, y_top, x_right, y_bot], fill=W)

        # 2. Вырез страниц справа (U-образный срез обложки)
        cov_t = 24
        pg_x1 = x_spine + 16
        pg_y1 = y_top + cov_t
        pg_y2 = y_bot - cov_t
        pg_r = (pg_y2 - pg_y1) // 2
        d.ellipse([pg_x1 - pg_r, pg_y1, pg_x1 + pg_r, pg_y2], fill=T)
        d.rectangle([pg_x1, pg_y1, x_right + 10, pg_y2], fill=T)

        # 3. Линии страниц внутри книжного блока
        mid_y = (pg_y1 + pg_y2) // 2
        for off in (-18, 0, 18):
            ly = mid_y + off
            d.line([(pg_x1 - 12, ly), (x_right - 14, ly)], fill=W, width=9)

        # 4. Декоративные полоски на корешке слева
        d.arc(
            [x_spine - r_spine + 14, y_top + 10, x_spine + r_spine - 14, y_bot - 10],
            start=110, end=250, fill=T, width=12,
        )

        # 5. Табличка на верхней обложке
        if has_label:
            d.rounded_rectangle(
                [x_spine + 74, y_top - 48, x_right - 56, y_top - 10],
                radius=8, fill=W,
            )

        # 6. Закладка-флажок на средней книге
        if has_bookmark:
            bx = x_spine + 82
            by1 = mid_y - 4
            by2 = y_bot + 36
            d.rectangle([bx - 24, by1 - 8, bx + 24, by2 + 8], fill=T)
            d.polygon([
                (bx - 16, by1),
                (bx + 16, by1),
                (bx + 16, by2),
                (bx, by2 - 14),
                (bx - 16, by2),
            ], fill=W)

    # Рисуем 3 книги снизу вверх с лёгким перспективным сдвигом
    draw_book(y_top=510, tilt_x=18, has_label=False, has_bookmark=False)
    draw_book(y_top=332, tilt_x=0, has_label=False, has_bookmark=True)
    draw_book(y_top=154, tilt_x=-14, has_label=True, has_bookmark=False)

    # Верхняя перспективная крышка верхней книги
    d.polygon([
        (134, 154),
        (246, 86),
        (696, 86),
        (624, 154),
    ], fill=W)
    d.polygon([
        (274, 102),
        (628, 102),
        (596, 134),
        (242, 134),
    ], fill=T)

    mask_hi = canvas.split()[3]
    metal_dark = _stylize_metallic_sprite(mask_hi, light_theme=False).resize((OUT, OUT), Image.LANCZOS)
    metal_light = _stylize_metallic_sprite(mask_hi, light_theme=True).resize((OUT, OUT), Image.LANCZOS)
    glow_mask = canvas.resize((OUT, OUT), Image.LANCZOS)
    return metal_dark, metal_light, glow_mask


def save_dictionary_card_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    card_dark, card_meta = generate_term_card_png(W=960, H=122, light_theme=False, green_theme=False)
    card_green, _ = generate_term_card_png(W=960, H=122, light_theme=False, green_theme=True)
    card_light, _ = generate_term_card_png(W=960, H=122, light_theme=True, green_theme=False)
    books_dark, books_light, books_mask = generate_books_stack_icon_png()

    def to_b64(img):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    out_path = os.path.join(OUTPUT_DIR, "card_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""HD-текстуры карточек терминов словаря и металлической стопки книг."""\n\n')
        f.write(f"TERM_CARD_META = {repr(card_meta)}\n\n")
        f.write(f'TERM_CARD_DARK_B64 = "{to_b64(card_dark)}"\n')
        f.write(f'TERM_CARD_GREEN_B64 = "{to_b64(card_green)}"\n')
        f.write(f'TERM_CARD_LIGHT_B64 = "{to_b64(card_light)}"\n\n')
        f.write(f'BOOKS_DARK_B64 = "{to_b64(books_dark)}"\n')
        f.write(f'BOOKS_LIGHT_B64 = "{to_b64(books_light)}"\n')
        f.write(f'BOOKS_MASK_B64 = "{to_b64(books_mask)}"\n')

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import card_assets\n")

    print(f"[OK] Сгенерированы карточки и иконка книг для словаря: {out_path}")


if __name__ == "__main__":
    save_dictionary_card_assets()