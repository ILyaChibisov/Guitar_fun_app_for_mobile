# songs_alfa_utils/card_generator.py
import base64
import io
import os
import random
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "songs_alfa")


def _add_brushed_metal_grain(img, x1, y1, x2, y2, strength=4):
    """Деликатная горизонтальная шлифовка алюминия."""
    rng = random.Random(512)
    grain = Image.new("RGBA", img.size, (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(grain)
    for y in range(y1, y2 + 1):
        delta = rng.randint(-strength, strength)
        if delta > 0:
            g_draw.line([(x1, y), (x2, y)], fill=(255, 255, 255, delta))
        elif delta < 0:
            g_draw.line([(x1, y), (x2, y)], fill=(0, 0, 0, -delta))
    return Image.alpha_composite(img, grain)


def _draw_screw(draw, sx, sy, r=8, light_theme=False):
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


def generate_rack_card_png(W=960, H=148, light_theme=False, green_theme=False):
    """Генерирует 4x SSAA студийную рэковую рамку карточки (стойка 54px, без вшитых винтов)."""
    SS = 4
    SW, SH = W * SS, H * SS

    canvas = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))

    pad = 6 * SS
    x1, y1 = pad, pad
    x2, y2 = SW - pad, SH - pad
    radius = (24 if H <= 130 else 28) * SS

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

    # Единая боковая стойка 54px (x1 + 48 = 54)
    bay_x1 = x1 + 48 * SS
    bay_x2 = x2 - 48 * SS
    top_bot_h = (11 if H <= 130 else 13) * SS
    bay_y1 = y1 + top_bot_h
    bay_y2 = y2 - top_bot_h
    bay_r = (17 if H <= 130 else 20) * SS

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


def generate_vinyl_note_icon_png():
    """Генерирует 4x SSAA металлическую иконку ретро-микрофона с решёткой, ромбом и боковыми осями."""
    OUT = 192
    SS = 4
    S = OUT * SS  # 768x768
    W = (255, 255, 255, 255)
    T = (0, 0, 0, 0)

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    cx = S // 2  # 384

    # 1. Капсюль микрофона (прямоугольник с крупным скруглением)
    cap_half_w = 152
    cap_top = 48
    cap_bot = 528
    d.rounded_rectangle(
        [cx - cap_half_w, cap_top, cx + cap_half_w, cap_bot],
        radius=96,
        fill=W,
    )

    # 2. Четыре вертикальные прорези сверху и снизу капсюля
    slot_w = 22
    slot_offsets = [-84, -28, 28, 84]
    for dx in slot_offsets:
        sx = cx + dx
        # Верхние вертикальные прорези
        d.rounded_rectangle(
            [sx - slot_w // 2, cap_top - 10, sx + slot_w // 2, cap_top + 78],
            radius=slot_w // 2,
            fill=T,
        )
        # Нижние вертикальные прорези
        d.rounded_rectangle(
            [sx - slot_w // 2, cap_bot - 78, sx + slot_w // 2, cap_bot + 10],
            radius=slot_w // 2,
            fill=T,
        )

    # 3. Три ряда горизонтальных прорезей со скошенными внутренними гранями вокруг центрального ромба
    row_ys = [184, 288, 392]  # верхний, средний (на уровне ромба) и нижний ряды
    bar_h = 24
    for idx, ry in enumerate(row_ys):
        y1 = ry - bar_h // 2
        y2 = ry + bar_h // 2
        # В среднем ряду прорези короче, чтобы оставить место под ромб
        inner_gap = 68 if idx == 1 else 36
        chamfer = 14

        # Левая прорезь со скосом к центру
        lx_out = cx - cap_half_w - 10
        lx_in = cx - inner_gap
        d.polygon([
            (lx_out, y1),
            (lx_in - chamfer, y1),
            (lx_in, (y1 + y2) // 2),
            (lx_in - chamfer, y2),
            (lx_out, y2),
        ], fill=T)

        # Правая прорезь со скосом к центру
        rx_out = cx + cap_half_w + 10
        rx_in = cx + inner_gap
        d.polygon([
            (rx_out, y1),
            (rx_in + chamfer, y1),
            (rx_in, (y1 + y2) // 2),
            (rx_in + chamfer, y2),
            (rx_out, y2),
        ], fill=T)

    # 4. Центральный ромб (на уровне среднего ряда)
    diam_r = 34
    diam_cy = 288
    d.polygon([
        (cx, diam_cy - diam_r),
        (cx + diam_r, diam_cy),
        (cx, diam_cy + diam_r),
        (cx - diam_r, diam_cy),
    ], fill=T)

    # 5. Боковые оси крепления (между капсюлем и U-дугой)
    pivot_y = 266
    axle_h = 28
    holder_r = 224
    holder_thick = 34
    lx_arm = cx - holder_r + holder_thick // 2
    rx_arm = cx + holder_r - holder_thick // 2

    d.rectangle([lx_arm, pivot_y - axle_h // 2, cx - cap_half_w + 4, pivot_y + axle_h // 2], fill=W)
    d.rectangle([cx + cap_half_w - 4, pivot_y - axle_h // 2, rx_arm, pivot_y + axle_h // 2], fill=W)

    # 6. U-образный держатель с плоским низом и скруглёнными углами (как на референсе)
    arm_top = 248
    u_bot = 638
    arm_half = holder_thick // 2

    # Вертикальные стойки
    d.rectangle([lx_arm - arm_half, arm_top, lx_arm + arm_half, u_bot - 96], fill=W)
    d.ellipse([lx_arm - arm_half, arm_top - arm_half, lx_arm + arm_half, arm_top + arm_half], fill=W)

    d.rectangle([rx_arm - arm_half, arm_top, rx_arm + arm_half, u_bot - 96], fill=W)
    d.ellipse([rx_arm - arm_half, arm_top - arm_half, rx_arm + arm_half, arm_top + arm_half], fill=W)

    # Нижняя U-образная скоба (скруглённые нижние углы + прямая перекладина)
    corner_r = 104
    # Левый нижний угол
    d.pieslice(
        [lx_arm - arm_half, u_bot - corner_r * 2, lx_arm - arm_half + corner_r * 2, u_bot],
        start=90,
        end=180,
        fill=W,
    )
    d.pieslice(
        [lx_arm + arm_half, u_bot - corner_r * 2 + holder_thick, lx_arm - arm_half + corner_r * 2 - holder_thick, u_bot - holder_thick],
        start=90,
        end=180,
        fill=T,
    )
    # Правый нижний угол
    d.pieslice(
        [rx_arm + arm_half - corner_r * 2, u_bot - corner_r * 2, rx_arm + arm_half, u_bot],
        start=0,
        end=90,
        fill=W,
    )
    d.pieslice(
        [rx_arm + arm_half - corner_r * 2 + holder_thick, u_bot - corner_r * 2 + holder_thick, rx_arm - arm_half, u_bot - holder_thick],
        start=0,
        end=90,
        fill=T,
    )
    # Горизонтальная перемычка снизу
    d.rectangle(
        [lx_arm - arm_half + corner_r - 2, u_bot - holder_thick, rx_arm + arm_half - corner_r + 2, u_bot],
        fill=W,
    )

    # 7. Цилиндрическая муфта крепления снизу (как на картинке)
    stem_half_w = 46
    d.rounded_rectangle(
        [cx - stem_half_w, u_bot - 4, cx + stem_half_w, 712],
        radius=10,
        fill=W,
    )

    # 8. Шлифованный студийный металл и световые блики
    mask_hi = canvas.split()[3]
    metal_dark = _stylize_metallic_sprite(mask_hi, light_theme=False).resize((OUT, OUT), Image.LANCZOS)
    metal_light = _stylize_metallic_sprite(mask_hi, light_theme=True).resize((OUT, OUT), Image.LANCZOS)
    glow_mask = canvas.resize((OUT, OUT), Image.LANCZOS)
    return metal_dark, metal_light, glow_mask




def generate_search_guitar_icon_png():
    """Генерирует 4x SSAA металлическую иконку гитары с нотками (для найденных песен)."""
    OUT = 192
    SS = 4
    S = OUT * SS
    cx, cy = S // 2, S // 2
    W = (255, 255, 255, 255)
    T = (0, 0, 0, 0)

    g = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(g)

    gd.ellipse([cx - 148, cy + 16, cx + 148, cy + 284], fill=W)
    gd.ellipse([cx - 114, cy - 108, cx + 114, cy + 106], fill=W)
    gd.rectangle([cx - 100, cy - 12, cx + 100, cy + 122], fill=W)
    gd.ellipse([cx - 190, cy - 28, cx - 90, cy + 76], fill=T)
    gd.ellipse([cx + 90, cy - 28, cx + 190, cy + 76], fill=T)

    gd.rectangle([cx - 22, cy - 302, cx + 22, cy - 92], fill=W)
    gd.rounded_rectangle([cx - 36, cy - 380, cx + 36, cy - 288], radius=14, fill=W)
    for peg_y in (cy - 360, cy - 332, cy - 304):
        gd.rounded_rectangle([cx - 56, peg_y - 7, cx - 32, peg_y + 7], radius=4, fill=W)
        gd.rounded_rectangle([cx + 32, peg_y - 7, cx + 56, peg_y + 7], radius=4, fill=W)

    gd.ellipse([cx - 46, cy - 40, cx + 46, cy + 48], fill=T)
    gd.ellipse([cx - 32, cy - 26, cx + 32, cy + 34], fill=W)
    gd.ellipse([cx - 22, cy - 16, cx + 22, cy + 24], fill=T)
    gd.rounded_rectangle([cx - 68, cy + 150, cx + 68, cy + 178], radius=9, fill=T)

    canvas = g.rotate(-42, resample=Image.BICUBIC, center=(cx - 10, cy + 10))
    d = ImageDraw.Draw(canvas)

    n1x, n1y = cx - 235, cy - 135
    d.ellipse([n1x - 28, n1y - 20, n1x + 28, n1y + 20], fill=W)
    d.ellipse([n1x + 56 - 28, n1y - 14 - 20, n1x + 56 + 28, n1y - 14 + 20], fill=W)
    d.rounded_rectangle([n1x + 12, n1y - 98, n1x + 28, n1y + 4], radius=6, fill=W)
    d.rounded_rectangle([n1x + 68, n1y - 112, n1x + 84, n1y - 10], radius=6, fill=W)
    d.polygon([(n1x + 12, n1y - 102), (n1x + 84, n1y - 118), (n1x + 84, n1y - 90), (n1x + 12, n1y - 74)], fill=W)

    n2x, n2y = cx + 145, cy + 235
    d.ellipse([n2x - 28, n2y - 20, n2x + 28, n2y + 20], fill=W)
    d.ellipse([n2x + 58 - 28, n2y + 12 - 20, n2x + 58 + 28, n2y + 12 + 20], fill=W)
    d.rounded_rectangle([n2x + 12, n2y - 98, n2x + 28, n2y + 4], radius=6, fill=W)
    d.rounded_rectangle([n2x + 70, n2y - 86, n2x + 86, n2y + 16], radius=6, fill=W)
    d.polygon([(n2x + 12, n2y - 102), (n2x + 86, n2y - 90), (n2x + 86, n2y - 62), (n2x + 12, n2y - 74)], fill=W)

    mask_hi = canvas.split()[3]
    metal_dark = _stylize_metallic_sprite(mask_hi, light_theme=False).resize((OUT, OUT), Image.LANCZOS)
    metal_light = _stylize_metallic_sprite(mask_hi, light_theme=True).resize((OUT, OUT), Image.LANCZOS)
    glow_mask = canvas.resize((OUT, OUT), Image.LANCZOS)
    return metal_dark, metal_light, glow_mask


def save_songs_alfa_card_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # 1. Компактные карточки исполнителей (H=122)
    art_dark, art_meta = generate_rack_card_png(W=960, H=122, light_theme=False, green_theme=False)
    art_green, _ = generate_rack_card_png(W=960, H=122, light_theme=False, green_theme=True)
    art_light, _ = generate_rack_card_png(W=960, H=122, light_theme=True, green_theme=False)

    # 2. Полноразмерные карточки песен в поиске (H=148, как в избранном)
    song_dark, song_meta = generate_rack_card_png(W=960, H=148, light_theme=False, green_theme=False)
    song_green, _ = generate_rack_card_png(W=960, H=148, light_theme=False, green_theme=True)
    song_light, _ = generate_rack_card_png(W=960, H=148, light_theme=True, green_theme=False)

    vinyl_dark, vinyl_light, vinyl_mask = generate_vinyl_note_icon_png()
    guitar_dark, guitar_light, guitar_mask = generate_search_guitar_icon_png()

    def to_b64(img):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    out_path = os.path.join(OUTPUT_DIR, "card_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""HD-текстуры карточек исполнителей и результатов поиска."""\n\n')
        f.write(f"ARTIST_CARD_META = {repr(art_meta)}\n")
        f.write(f"SONG_CARD_META = {repr(song_meta)}\n\n")
        f.write(f'ARTIST_CARD_DARK_B64 = "{to_b64(art_dark)}"\n')
        f.write(f'ARTIST_CARD_GREEN_B64 = "{to_b64(art_green)}"\n')
        f.write(f'ARTIST_CARD_LIGHT_B64 = "{to_b64(art_light)}"\n\n')
        f.write(f'SONG_CARD_DARK_B64 = "{to_b64(song_dark)}"\n')
        f.write(f'SONG_CARD_GREEN_B64 = "{to_b64(song_green)}"\n')
        f.write(f'SONG_CARD_LIGHT_B64 = "{to_b64(song_light)}"\n\n')
        f.write(f'VINYL_DARK_B64 = "{to_b64(vinyl_dark)}"\n')
        f.write(f'VINYL_LIGHT_B64 = "{to_b64(vinyl_light)}"\n')
        f.write(f'VINYL_MASK_B64 = "{to_b64(vinyl_mask)}"\n\n')
        f.write(f'GUITAR_DARK_B64 = "{to_b64(guitar_dark)}"\n')
        f.write(f'GUITAR_LIGHT_B64 = "{to_b64(guitar_light)}"\n')
        f.write(f'GUITAR_MASK_B64 = "{to_b64(guitar_mask)}"\n')

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import menu_assets, card_assets\n")

    print(f"[OK] Сгенерированы карточки и иконки для songs_alfa: {out_path}")


if __name__ == "__main__":
    save_songs_alfa_card_assets()