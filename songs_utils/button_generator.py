# songs_utils/button_generator.py
import base64
import io
import math
import os
import random
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "songs")


def _add_brushed_metal_grain(img, x1, y1, x2, y2, strength=4):
    """Деликатная горизонтальная шлифовка алюминия (как в metronome_utils)."""
    rng = random.Random(42)
    grain = Image.new("RGBA", img.size, (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(grain)
    for y in range(max(0, y1), min(img.height, y2 + 1)):
        delta = rng.randint(-strength, strength)
        if delta > 0:
            g_draw.line([(x1, y), (x2, y)], fill=(255, 255, 255, delta))
        elif delta < 0:
            g_draw.line([(x1, y), (x2, y)], fill=(0, 0, 0, -delta))
    return Image.alpha_composite(img, grain)


def generate_panel_png(light_theme=False, with_dividers=True):
    """
    Генерирует HD-текстуру вертикальной рэковой консоли (180x880):
    - Внешняя металлическая плита (Faceplate) с двойной фаской
    - Винты под крест в верхнем и нижнем «ушах» плиты
    - Единая глубокая чёрная шахта (Recessed Bay) под все 5 слотов
    - Опциональные горизонтальные рёбра-разделители между 5 слотами
    """
    W, H = 180, 880
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    pad_l = 8
    pad_tb = 8
    x1, y1 = pad_l, pad_tb
    x2, y2 = W + 40, H - pad_tb  # правый край уходит за границу экрана
    radius = 34

    # 1. Металлическая плита корпуса (Faceplate)
    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    p_draw = ImageDraw.Draw(plate)
    for x in range(x1, W):
        t = (x - x1) / max(1, (W - x1))
        if light_theme:
            v = int(228 - 34 * t)
            col = (v, v + 2, v + 4, 248)
        else:
            if t < 0.14:
                k = t / 0.14
                v = int(78 - 26 * k)
            elif t < 0.86:
                k = (t - 0.14) / 0.72
                v = int(52 - 22 * k)
            else:
                k = (t - 0.86) / 0.14
                v = int(30 - 10 * k)
            col = (v, v + 2, v + 4, 248)
        p_draw.line([(x, y1), (x, y2)], fill=col)

    plate = _add_brushed_metal_grain(plate, x1, y1, W - 1, y2, strength=4)

    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=255)
    canvas.paste(plate, (0, 0), mask)

    # 2. Двойная внешняя фаска плиты
    bevel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bv_draw = ImageDraw.Draw(bevel)
    bv_draw.rounded_rectangle(
        [x1, y1, x2, y2],
        radius=radius,
        outline=(255, 255, 255, 190 if light_theme else 85),
        width=2,
    )
    bv_draw.rounded_rectangle(
        [x1 + 2, y1 + 2, x2 - 2, y2 - 2],
        radius=radius - 2,
        outline=(0, 0, 0, 60 if light_theme else 170),
        width=2,
    )
    canvas.paste(Image.alpha_composite(canvas, bevel), (0, 0), mask)

    # 3. Единая утопленная центральная ниша под кнопки / фейдеры (Recessed Bay)
    bay_x1, bay_y1 = x1 + 16, y1 + 48
    bay_x2, bay_y2 = W - 14, y2 - 48
    bay_r = 24

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [bay_x1 - 2, bay_y1 - 1, bay_x2 + 2, bay_y2 + 3],
        radius=bay_r + 2,
        outline=(255, 255, 255, 160 if light_theme else 48),
        width=2,
    )

    bay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    b_draw = ImageDraw.Draw(bay)
    bay_fill = (165, 172, 178, 255) if light_theme else (12, 14, 17, 255)
    b_draw.rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=bay_fill)

    bay_sh = Image.new("RGBA", (W, H), (0, 0, 0, 130 if light_theme else 235))
    ImageDraw.Draw(bay_sh).rounded_rectangle(
        [bay_x1 + 5, bay_y1 + 7, bay_x2 - 2, bay_y2 + 6], radius=bay_r, fill=(0, 0, 0, 0)
    )
    bay.alpha_composite(bay_sh.filter(ImageFilter.GaussianBlur(radius=6)))

    bay_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(bay_mask).rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=255)
    canvas.paste(bay, (0, 0), bay_mask)

    # 4. Тонкие горизонтальные рёбра-разделители между 5 слотами внутри шахты
    if with_dividers:
        bay_h = bay_y2 - bay_y1
        for i in (1, 2, 3, 4):
            dy = int(bay_y1 + bay_h * (i / 5.0))
            draw.line(
                [(bay_x1 + 14, dy), (bay_x2 - 14, dy)],
                fill=(135, 142, 148, 160) if light_theme else (38, 42, 48, 190),
                width=2,
            )
            draw.line(
                [(bay_x1 + 14, dy + 2), (bay_x2 - 14, dy + 2)],
                fill=(255, 255, 255, 90) if light_theme else (0, 0, 0, 180),
                width=2,
            )

    # 5. Четыре аппаратных винта под крест в верхнем и нижнем «ушах» плиты
    screw_r = 10
    screw_positions = [
        (x1 + 26, y1 + 24),
        (W - 24, y1 + 24),
        (x1 + 26, y2 - 24),
        (W - 24, y2 - 24),
    ]
    for sx, sy in screw_positions:
        draw.ellipse(
            [sx - screw_r - 2, sy - screw_r - 2, sx + screw_r + 2, sy + screw_r + 2],
            fill=(110, 116, 122, 220) if light_theme else (8, 10, 12, 240),
        )
        draw.ellipse(
            [sx - screw_r, sy - screw_r, sx + screw_r, sy + screw_r],
            fill=(195, 202, 208, 255) if light_theme else (88, 94, 102, 255),
            outline=(245, 248, 250, 200) if light_theme else (150, 158, 168, 160),
            width=1,
        )
        slot_col = (85, 90, 96, 230) if light_theme else (22, 25, 28, 240)
        draw.line([(sx - 5, sy), (sx + 5, sy)], fill=slot_col, width=2)
        draw.line([(sx, sy - 5), (sx, sy + 5)], fill=slot_col, width=2)

    return canvas


def generate_button_well_png(light_theme=False):
    """Генерирует посадочную шахту триггер-пэда (идентично metronome_utils)."""
    W, H = 260, 240
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    pad_x, pad_y = 18, 16
    x1, y1 = pad_x, pad_y
    x2, y2 = W - pad_x, H - pad_y
    radius = 34

    outer_col = (140, 148, 155, 235) if light_theme else (6, 8, 10, 245)
    draw.rounded_rectangle(
        [x1 - 2, y1 - 2, x2 + 2, y2 + 2],
        radius=radius + 2,
        fill=outer_col,
    )

    well = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    w_draw = ImageDraw.Draw(well)
    base_fill = (175, 182, 188, 255) if light_theme else (12, 14, 18, 255)
    w_draw.rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=base_fill)

    sh = Image.new("RGBA", (W, H), (0, 0, 0, 140 if light_theme else 245))
    ImageDraw.Draw(sh).rounded_rectangle(
        [x1 + 5, y1 + 8, x2 - 2, y2 + 6], radius=radius, fill=(0, 0, 0, 0)
    )
    well.alpha_composite(sh.filter(ImageFilter.GaussianBlur(radius=6)))

    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=255)
    canvas.paste(well, (0, 0), mask)

    return canvas


def generate_keycap_png(pressed=False, light_theme=False):
    """Генерирует корпус пэда с утопленным пазом световода по периметру (как в метрономе)."""
    W, H = 260, 240
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    inset_x = 30 if pressed else 26
    inset_y = 28 if pressed else 22
    offset_y = 3 if pressed else -2

    kx1, ky1 = inset_x, inset_y + offset_y
    kx2, ky2 = W - inset_x, H - inset_y + offset_y
    radius = 26

    body = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    b_draw = ImageDraw.Draw(body)
    for y in range(ky1, ky2 + 1):
        t = (y - ky1) / max(1, (ky2 - ky1))
        if light_theme:
            v = int(205 - 25 * t) if pressed else int(242 - 42 * t)
            col = (v, v + 2, v + 4, 255)
        else:
            if pressed:
                v = int(66 - 26 * t)
            else:
                if t < 0.14:
                    k = t / 0.14
                    v = int(190 - 72 * k)
                elif t < 0.85:
                    k = (t - 0.14) / 0.71
                    v = int(118 - 74 * k)
                else:
                    k = (t - 0.85) / 0.15
                    v = int(44 - 18 * k)
            col = (v, v + 2, v + 5, 255)
        b_draw.line([(kx1, y), (kx2, y)], fill=col)

    body = _add_brushed_metal_grain(body, kx1, ky1, kx2, ky2, strength=4)

    cx = W * 0.5
    half_w = (kx2 - kx1) * 0.5
    side_shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ss_draw = ImageDraw.Draw(side_shade)
    for x in range(kx1, kx2 + 1):
        nx = abs((x - cx) / max(1.0, half_w))
        if nx > 0.76:
            a = int((35 if light_theme else 60) * ((nx - 0.76) / 0.24))
            ss_draw.line([(x, ky1), (x, ky2)], fill=(0, 0, 0, a))
    body.alpha_composite(side_shade)

    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle([kx1, ky1, kx2, ky2], radius=radius, fill=255)
    canvas.paste(body, (0, 0), mask)

    bevel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bv_draw = ImageDraw.Draw(bevel)
    edge_col = (255, 255, 255, 210) if light_theme else (225, 232, 240, 105 if pressed else 175)
    bv_draw.rounded_rectangle(
        [kx1, ky1, kx2, ky2],
        radius=radius,
        outline=edge_col,
        width=2,
    )
    canvas.paste(Image.alpha_composite(canvas, bevel), (0, 0), mask)

    rim_pad = 12
    rx1, ry1 = kx1 + rim_pad, ky1 + rim_pad
    rx2, ry2 = kx2 - rim_pad, ky2 - rim_pad
    rim_r = max(8, radius - rim_pad)

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [rx1, ry1, rx2, ry2],
        radius=rim_r,
        outline=(90, 96, 102, 180) if light_theme else (12, 14, 18, 220),
        width=5,
    )

    meta = {
        "rim_box_norm": [
            round(rx1 / W, 4),
            round(1.0 - ry2 / H, 4),
            round((rx2 - rx1) / W, 4),
            round((ry2 - ry1) / H, 4),
        ],
        "rim_radius_norm": round(rim_r / H, 4),
        "center_y_norm": round(1.0 - ((ky1 + ky2) * 0.5) / H, 4),
    }
    return canvas, meta


def generate_icon_png(icon_name):
    """Генерирует крупные чёткие иконки 192x192 через 4x суперсэмплинг (768x768 -> 192x192)."""
    OUT = 192
    SS = 4
    S = OUT * SS
    cx, cy = S // 2, S // 2
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    W = (255, 255, 255, 255)
    T = (0, 0, 0, 0)

    if icon_name == "chords":
        # Сетка гитарного грифа (4 струны x 3 лада + точки аппликатуры)
        gx1, gy1 = cx - 148, cy - 168
        gx2, gy2 = cx + 148, cy + 168
        # Верхний порожек
        d.rounded_rectangle([gx1 - 14, gy1 - 18, gx2 + 14, gy1 + 18], radius=10, fill=W)
        # 4 струны
        for i in range(4):
            sx = int(gx1 + i * (gx2 - gx1) / 3)
            d.rounded_rectangle([sx - 11, gy1, sx + 11, gy2], radius=6, fill=W)
        # 3 лада
        for j in range(1, 4):
            fy = int(gy1 + j * (gy2 - gy1) / 3)
            d.rounded_rectangle([gx1, fy - 9, gx2, fy + 9], radius=5, fill=W)
        # Точки зажатых ладов
        r = 34
        pts = [
            (gx1 + (gx2 - gx1) / 3, gy1 + (gy2 - gy1) * 0.5),
            (gx1 + 2 * (gx2 - gx1) / 3, gy1 + (gy2 - gy1) * 0.5),
            (gx1, gy1 + (gy2 - gy1) * 0.17),
        ]
        for px, py in pts:
            d.ellipse([px - r, py - r, px + r, py + r], fill=W)

    elif icon_name == "tonality":
        # Крупный диез (#) и стрелки сдвига тональности справа
        hx = cx - 36
        # Вертикальные штрихи диеза
        d.line([(hx - 54, cy - 155), (hx - 36, cy + 155)], fill=W, width=36)
        d.line([(hx + 54, cy - 155), (hx + 72, cy + 155)], fill=W, width=36)
        # Горизонтальные перекладины
        d.line([(hx - 122, cy - 42), (hx + 140, cy - 72)], fill=W, width=34)
        d.line([(hx - 122, cy + 68), (hx + 140, cy + 38)], fill=W, width=34)
        # Стрелки вверх / вниз справа
        ax = cx + 158
        d.polygon([(ax, cy - 165), (ax - 44, cy - 92), (ax + 44, cy - 92)], fill=W)
        d.polygon([(ax, cy + 165), (ax - 44, cy + 92), (ax + 44, cy + 92)], fill=W)

    elif icon_name == "scroll":
        # Строки текста слева + массивная стрелка автоскролла вниз справа
        lx1 = cx - 180
        for idx, dy in enumerate((-126, -42, 42, 126)):
            lx2 = cx + 32 if idx < 3 else cx - 24
            d.rounded_rectangle([lx1, cy + dy - 18, lx2, cy + dy + 18], radius=14, fill=W)
        ax = cx + 124
        d.rounded_rectangle([ax - 20, cy - 155, ax + 20, cy + 60], radius=12, fill=W)
        d.polygon([
            (ax, cy + 168),
            (ax - 74, cy + 54),
            (ax + 74, cy + 54),
        ], fill=W)

    elif icon_name == "tabs":
        # Две объёмные вкладки вариантов песни
        d.rounded_rectangle([cx - 56, cy - 168, cx + 172, cy + 60], radius=34, outline=W, width=32)
        d.rounded_rectangle([cx - 172, cy - 60, cx + 56, cy + 168], radius=34, fill=W)

    elif icon_name in ("font", "zoom"):
        # Крупная лупа (размер шрифта / масштаб грифа)
        lcx, lcy = cx - 34, cy - 34
        r_out, r_in = 132, 92
        d.ellipse([lcx - r_out, lcy - r_out, lcx + r_out, lcy + r_out], fill=W)
        d.ellipse([lcx - r_in, lcy - r_in, lcx + r_in, lcy + r_in], fill=T)
        d.line([(lcx + 84, lcy + 84), (cx + 174, cy + 174)], fill=W, width=44)
        d.ellipse([cx + 174 - 22, cy + 174 - 22, cx + 174 + 22, cy + 174 + 22], fill=W)

    elif icon_name == "variant":
        # Две дуги перебора аппликатур (аналог reset в метрономе)
        r_out, r_in = 166, 118
        d.ellipse([cx - r_out, cy - r_out, cx + r_out, cy + r_out], fill=W)
        d.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], fill=T)
        d.pieslice([cx - r_out - 16, cy - r_out - 16, cx + r_out + 16, cy + r_out + 16], start=-45, end=25, fill=T)
        d.pieslice([cx - r_out - 16, cy - r_out - 16, cx + r_out + 16, cy + r_out + 16], start=135, end=205, fill=T)
        r_mid = (r_out + r_in) * 0.5
        for tip_deg in (-45, 135):
            rad = math.radians(tip_deg)
            bx = cx + r_mid * math.cos(rad)
            by = cy + r_mid * math.sin(rad)
            tx, ty = -math.sin(rad), math.cos(rad)
            nx, ny = math.cos(rad), math.sin(rad)
            p1 = (bx + tx * 76, by + ty * 76)
            p2 = (bx - tx * 30 + nx * 64, by - ty * 30 + ny * 64)
            p3 = (bx - tx * 30 - nx * 64, by - ty * 30 - ny * 64)
            d.polygon([p1, p2, p3], fill=W)

    elif icon_name == "mode":
        # Режим номеров пальцев: два крупных кружка аппликатуры
        r = 74
        d.ellipse([cx - 88 - r, cy - 72 - r, cx - 88 + r, cy - 72 + r], fill=W)
        d.ellipse([cx + 88 - r, cy + 72 - r, cx + 88 + r, cy + 72 + r], outline=W, width=28)
        d.ellipse([cx + 88 - 28, cy + 72 - 28, cx + 88 + 28, cy + 72 + 28], fill=W)

    elif icon_name == "mode_notes":
        # Восьмая нота (идентична accent в metronome_utils)
        head = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        hd = ImageDraw.Draw(head)
        hd.ellipse([cx - 84, cy - 58, cx + 84, cy + 58], fill=W)
        head = head.rotate(24, resample=Image.BICUBIC, center=(cx, cy))
        img.alpha_composite(head, (-52, 114))
        stem_x1 = cx + 4
        stem_x2 = cx + 48
        top_y = cy - 182
        bot_y = cy + 108
        d.rounded_rectangle([stem_x1, top_y, stem_x2, bot_y], radius=14, fill=W)
        d.polygon(
            [
                (stem_x1 + 8, top_y),
                (cx + 156, top_y + 66),
                (cx + 156, top_y + 122),
                (stem_x1 + 8, top_y + 56),
            ],
            fill=W,
        )

    elif icon_name in ("eye", "eye_off"):
        # Крупный глаз фиксации грифа
        box_top = [cx - 210, cy - 115, cx + 210, cy + 225]
        box_bot = [cx - 210, cy - 225, cx + 210, cy + 115]
        d.arc(box_top, start=205, end=335, fill=W, width=34)
        d.arc(box_bot, start=25, end=155, fill=W, width=34)
        r_p = 56
        d.ellipse([cx - r_p, cy - r_p, cx + r_p, cy + r_p], fill=W)
        if icon_name == "eye_off":
            d.line([(cx - 160, cy + 150), (cx + 160, cy - 150)], fill=T, width=66)
            d.line([(cx - 150, cy + 140), (cx + 150, cy - 140)], fill=W, width=36)
            for px, py in [(cx - 150, cy + 140), (cx + 150, cy - 140)]:
                d.ellipse([px - 18, py - 18, px + 18, py + 18], fill=W)

    elif icon_name == "play":
        d.polygon([(cx - 126, cy - 172), (cx - 126, cy + 172), (cx + 176, cy)], fill=W)

    elif icon_name == "stop":
        r = 148
        d.rounded_rectangle([cx - r, cy - r, cx + r, cy + r], radius=38, fill=W)

    elif icon_name == "back":
        # Мощная галочка подтверждения / возврата
        pts = [
            (cx - 168, cy + 10),
            (cx - 46, cy + 132),
            (cx + 176, cy - 126),
        ]
        d.line(pts, fill=W, width=44, joint="curve")
        for px, py in pts:
            d.ellipse([px - 22, py - 22, px + 22, py + 22], fill=W)

    return img.resize((OUT, OUT), Image.LANCZOS)


def save_panel_button_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    panel_dark_div = generate_panel_png(light_theme=False, with_dividers=True)
    panel_light_div = generate_panel_png(light_theme=True, with_dividers=True)
    panel_dark_open = generate_panel_png(light_theme=False, with_dividers=False)
    panel_light_open = generate_panel_png(light_theme=True, with_dividers=False)

    well_dark = generate_button_well_png(light_theme=False)
    up_dark, up_meta = generate_keycap_png(pressed=False, light_theme=False)
    down_dark, down_meta = generate_keycap_png(pressed=True, light_theme=False)

    well_light = generate_button_well_png(light_theme=True)
    up_light, _ = generate_keycap_png(pressed=False, light_theme=True)
    down_light, _ = generate_keycap_png(pressed=True, light_theme=True)

    icon_names = [
        "chords", "tonality", "scroll", "tabs", "font", "zoom",
        "variant", "mode", "mode_notes", "eye", "eye_off",
        "play", "stop", "back",
    ]
    icons_b64 = {name: generate_icon_png(name) for name in icon_names}

    def to_b64(img):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    out_path = os.path.join(OUTPUT_DIR, "panel_button_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""HD-текстуры рэковой консоли, триггер-пэдов (dark/light) и 4x SSAA иконок."""\n\n')
        f.write(f"PANEL_SIZE = {panel_dark_div.size}\n")
        f.write(f"BUTTON_SIZE = {well_dark.size}\n")
        f.write(f"UP_META = {repr(up_meta)}\n")
        f.write(f"DOWN_META = {repr(down_meta)}\n\n")
        f.write(f'PANEL_DARK_B64 = "{to_b64(panel_dark_div)}"\n')
        f.write(f'PANEL_LIGHT_B64 = "{to_b64(panel_light_div)}"\n')
        f.write(f'PANEL_DARK_OPEN_B64 = "{to_b64(panel_dark_open)}"\n')
        f.write(f'PANEL_LIGHT_OPEN_B64 = "{to_b64(panel_light_open)}"\n\n')
        f.write(f'WELL_DARK_B64 = "{to_b64(well_dark)}"\n')
        f.write(f'KEY_UP_DARK_B64 = "{to_b64(up_dark)}"\n')
        f.write(f'KEY_DOWN_DARK_B64 = "{to_b64(down_dark)}"\n\n')
        f.write(f'WELL_LIGHT_B64 = "{to_b64(well_light)}"\n')
        f.write(f'KEY_UP_LIGHT_B64 = "{to_b64(up_light)}"\n')
        f.write(f'KEY_DOWN_LIGHT_B64 = "{to_b64(down_light)}"\n\n')
        f.write("ICONS_PNG_BASE64 = {\n")
        for name, img in icons_b64.items():
            f.write(f'    "{name}": "{to_b64(img)}",\n')
        f.write("}\n")

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import panel_fader_assets, panel_button_assets\n")

    print(f"[OK] Сгенерированы HD-текстуры консоли и триггер-пэдов для песни: {out_path}")


if __name__ == "__main__":
    save_panel_button_assets()