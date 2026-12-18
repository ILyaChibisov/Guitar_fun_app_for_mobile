# dictionary_utils/card_generator.py
import base64
import io
import math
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


def generate_term_card_png(W=960, H=122, light_theme=False, green_theme=False):
    """Генерирует 4x SSAA рэковую рамку карточки термина (H=122, стойка 54px, без вшитых винтов)."""
    SS = 4
    SW, SH = W * SS, H * SS

    canvas = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))

    pad = 6 * SS
    x1, y1 = pad, pad
    x2, y2 = SW - pad, SH - pad
    radius = 24 * SS

    plate = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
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
    mask = Image.new("L", (SW, SH), 0)
    ImageDraw.Draw(mask).rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=255)
    canvas.paste(plate, (0, 0), mask)

    bevel = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    bv_draw = ImageDraw.Draw(bevel)
    bv_draw.rounded_rectangle(
        [x1, y1, x2, y2],
        radius=radius,
        outline=(255, 255, 255, 200 if light_theme else 90),
        width=2 * SS,
    )
    bv_draw.rounded_rectangle(
        [x1 + 2 * SS, y1 + 2 * SS, x2 - 2 * SS, y2 - 2 * SS],
        radius=radius - 2 * SS,
        outline=(0, 0, 0, 55 if light_theme else 175),
        width=2 * SS,
    )
    canvas.paste(Image.alpha_composite(canvas, bevel), (0, 0), mask)

    # Единая боковая стойка 54px (x1 + 48 = 54), как в песнях и избранном
    bay_x1 = x1 + 48 * SS
    bay_x2 = x2 - 48 * SS
    top_bot_h = 11 * SS
    bay_y1 = y1 + top_bot_h
    bay_y2 = y2 - top_bot_h
    bay_r = 17 * SS

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [bay_x1 - 2 * SS, bay_y1 - 2 * SS, bay_x2 + 2 * SS, bay_y2 + 2 * SS],
        radius=bay_r + 2 * SS,
        outline=(255, 255, 255, 165 if light_theme else 48),
        width=2 * SS,
    )

    if light_theme:
        bay_fill = (196, 202, 208, 255)
        shadow_alpha = 110
    elif green_theme:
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
        outline=(115, 122, 128, 220) if light_theme else (6, 8, 10, 240),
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


def _cubic_bezier(p0, p1, p2, p3, steps=90):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = (mt ** 3) * p0[0] + 3 * (mt ** 2) * t * p1[0] + 3 * mt * (t ** 2) * p2[0] + (t ** 3) * p3[0]
        y = (mt ** 3) * p0[1] + 3 * (mt ** 2) * t * p1[1] + 3 * mt * (t ** 2) * p2[1] + (t ** 3) * p3[1]
        pts.append((x, y))
    return pts


def _draw_variable_stroke(draw, pts, widths, fill):
    """Рисует гладкую каллиграфическую кривую переменной толщины."""
    n = len(pts)
    for i in range(n - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        w0 = widths[i]
        w1 = widths[i + 1]
        r0 = w0 * 0.5
        r1 = w1 * 0.5

        dx = x1 - x0
        dy = y1 - y0
        dist = math.hypot(dx, dy)
        if dist < 1e-4:
            draw.ellipse([x0 - r0, y0 - r0, x0 + r0, y0 + r0], fill=fill)
            continue

        nx = -dy / dist
        ny = dx / dist
        poly = [
            (x0 + nx * r0, y0 + ny * r0),
            (x1 + nx * r1, y1 + ny * r1),
            (x1 - nx * r1, y1 - ny * r1),
            (x0 - nx * r0, y0 - ny * r0),
        ]
        draw.polygon(poly, fill=fill)
        draw.ellipse([x0 - r0, y0 - r0, x0 + r0, y0 + r0], fill=fill)

    xe, ye = pts[-1]
    re = widths[-1] * 0.5
    draw.ellipse([xe - re, ye - re, xe + re, ye + re], fill=fill)


def generate_books_stack_icon_png():
    """Генерирует 4x SSAA металлическую иконку статьи (лист с загнутым уголком и строками)."""
    OUT = 192
    SS = 4
    S = OUT * SS  # 768x768

    # Маска формы иконки (белое — металл, чёрное — вырезы)
    mask_hi = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(mask_hi)

    # Координаты листа (плотный квадратно-вертикальный силуэт ~68%x80%)
    x1, y1 = 152, 84
    x2, y2 = 616, 684
    r = 44
    fold = 148  # размер загнутого правого верхнего угла

    # 1. Основное тело страницы
    d.rounded_rectangle([x1, y1, x2, y2], radius=r, fill=255)

    # 2. Срезаем правый верхний угол под загиб
    cut_poly = [
        (x2 - fold, y1 - 8),
        (x2 + 8, y1 - 8),
        (x2 + 8, y1 + fold),
    ]
    d.polygon(cut_poly, fill=0)

    # 3. Рисуем сам загнутый уголок с небольшим зазором (20px) от основного листа
    gap = 20
    fold_poly = [
        (x2 - fold + gap, y1 + gap * 0.4),
        (x2 - fold + gap, y1 + fold - gap),
        (x2 - gap * 0.4, y1 + fold - gap),
    ]
    d.polygon(fold_poly, fill=255)

    # 4. Прорезаем 4 аккуратные строки текста внутри листа (чтобы сквозь них был виден фон карточки)
    line_x1 = x1 + 78
    line_h = 34
    line_r = 17
    lines = [
        (y1 + 215, x2 - 140),  # верхняя строка короче из-за уголка
        (y1 + 305, x2 - 78),   # полная строка
        (y1 + 395, x2 - 78),   # полная строка
        (y1 + 485, x2 - 175),  # нижняя короткая строка
    ]
    for ly, lx2 in lines:
        d.rounded_rectangle([line_x1, ly, lx2, ly + line_h], radius=line_r, fill=0)

    metal_dark = _stylize_metallic_sprite(mask_hi, light_theme=False).resize((OUT, OUT), Image.Resampling.LANCZOS)
    metal_light = _stylize_metallic_sprite(mask_hi, light_theme=True).resize((OUT, OUT), Image.Resampling.LANCZOS)

    glow_mask = Image.new("RGBA", (S, S), (255, 255, 255, 0))
    glow_mask.putalpha(mask_hi)
    glow_mask = glow_mask.resize((OUT, OUT), Image.Resampling.LANCZOS)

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
        f.write('"""HD-текстуры карточек терминов словаря и металлического скрипичного ключа."""\n\n')
        f.write(f"TERM_CARD_META = {repr(card_meta)}\n\n")
        f.write(f'TERM_CARD_DARK_B64 = "{to_b64(card_dark)}"\n')
        f.write(f'TERM_CARD_GREEN_B64 = "{to_b64(card_green)}"\n')
        f.write(f'TERM_CARD_LIGHT_B64 = "{to_b64(card_light)}"\n\n')
        f.write(f'BOOKS_DARK_B64 = "{to_b64(books_dark)}"\n')
        f.write(f'BOOKS_LIGHT_B64 = "{to_b64(books_light)}"\n')
        f.write(f'BOOKS_MASK_B64 = "{to_b64(books_mask)}"\n')

    init_path = os.path.join(OUTPUT_DIR, "init.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import card_assets\n")

    print(f"[OK] Сгенерированы 4x SSAA карточки и иконка скрипичного ключа для словаря: {out_path}")


if __name__ == "__main__":
    save_dictionary_card_assets()