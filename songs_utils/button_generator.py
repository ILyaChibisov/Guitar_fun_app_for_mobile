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
    """Деликатная горизонтальная шлифовка алюминия."""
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


def generate_panel_png(theme="dark", with_dividers=True):
    """
    Генерирует 4x SSAA текстуру вертикальной рэковой консоли (180x880, без вшитых винтов):
    - Внешняя металлическая плита (Faceplate) с двойной фаской
    - Единая глубокая утопленная шахта (Recessed Bay) под все 5 слотов
    - Опциональные горизонтальные рёбра-разделители между 5 слотами
    """
    OUT_W, OUT_H = 180, 880
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS

    light_theme = (theme == "light")
    green_theme = (theme == "green")

    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    pad_l = 8 * SS
    pad_tb = 8 * SS
    x1, y1 = pad_l, pad_tb
    x2, y2 = W + 40 * SS, H - pad_tb
    radius = 34 * SS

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
        width=2 * SS,
    )
    bv_draw.rounded_rectangle(
        [x1 + 2 * SS, y1 + 2 * SS, x2 - 2 * SS, y2 - 2 * SS],
        radius=radius - 2 * SS,
        outline=(0, 0, 0, 60 if light_theme else 170),
        width=2 * SS,
    )
    canvas.paste(Image.alpha_composite(canvas, bevel), (0, 0), mask)

    # 3. Единая утопленная центральная ниша под кнопки / фейдеры (Recessed Bay)
    bay_x1, bay_y1 = x1 + 16 * SS, y1 + 48 * SS
    bay_x2, bay_y2 = W - 14 * SS, y2 - 48 * SS
    bay_r = 24 * SS

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [bay_x1 - 2 * SS, bay_y1 - 1 * SS, bay_x2 + 2 * SS, bay_y2 + 3 * SS],
        radius=bay_r + 2 * SS,
        outline=(255, 255, 255, 160 if light_theme else 48),
        width=2 * SS,
    )

    if light_theme:
        bay_fill = (182, 188, 194, 255)
        shadow_alpha = 120
    elif green_theme:
        bay_fill = (20, 25, 27, 255)
        shadow_alpha = 225
    else:
        bay_fill = (14, 16, 20, 255)
        shadow_alpha = 238

    bay = Image.new("RGBA", (W, H), bay_fill)
    bay_sh = Image.new("RGBA", (W, H), (0, 0, 0, shadow_alpha))
    ImageDraw.Draw(bay_sh).rounded_rectangle(
        [bay_x1 + 5 * SS, bay_y1 + 7 * SS, bay_x2 - 2 * SS, bay_y2 + 6 * SS],
        radius=bay_r,
        fill=(0, 0, 0, 0),
    )
    bay.alpha_composite(bay_sh.filter(ImageFilter.GaussianBlur(radius=6 * SS)))
    ImageDraw.Draw(bay).rounded_rectangle(
        [bay_x1, bay_y1, bay_x2, bay_y2],
        radius=bay_r,
        outline=(115, 122, 128, 220) if light_theme else (6, 8, 10, 240),
        width=2 * SS,
    )

    bay_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(bay_mask).rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=255)
    canvas.paste(bay, (0, 0), bay_mask)

    # 4. Тонкие горизонтальные рёбра-разделители между 5 слотами внутри шахты
    if with_dividers:
        draw = ImageDraw.Draw(canvas)
        bay_h = bay_y2 - bay_y1
        for i in (1, 2, 3, 4):
            dy = int(bay_y1 + bay_h * (i / 5.0))
            draw.line(
                [(bay_x1 + 14 * SS, dy), (bay_x2 - 14 * SS, dy)],
                fill=(135, 142, 148, 160) if light_theme else (38, 42, 48, 190),
                width=2 * SS,
            )
            draw.line(
                [(bay_x1 + 14 * SS, dy + 2 * SS), (bay_x2 - 14 * SS, dy + 2 * SS)],
                fill=(255, 255, 255, 90) if light_theme else (0, 0, 0, 180),
                width=2 * SS,
            )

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


def generate_button_well_png(theme="dark"):
    """Генерирует 4x SSAA посадочную шахту триггер-пэда (идентично аккордам и метроному)."""
    OUT_W, OUT_H = 260, 240
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS
    light_theme = (theme == "light")
    green_theme = (theme == "green")

    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    pad_x, pad_y = 18 * SS, 16 * SS
    x1, y1 = pad_x, pad_y
    x2, y2 = W - pad_x, H - pad_y
    radius = 34 * SS

    outer_col = (140, 148, 155, 235) if light_theme else (6, 8, 10, 245)
    draw.rounded_rectangle(
        [x1 - 2 * SS, y1 - 2 * SS, x2 + 2 * SS, y2 + 2 * SS],
        radius=radius + 2 * SS,
        fill=outer_col,
    )

    well = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    w_draw = ImageDraw.Draw(well)
    if light_theme:
        base_fill = (175, 182, 188, 255)
        sh_alpha = 140
    elif green_theme:
        base_fill = (18, 22, 24, 255)
        sh_alpha = 230
    else:
        base_fill = (12, 14, 18, 255)
        sh_alpha = 245
    w_draw.rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=base_fill)

    sh = Image.new("RGBA", (W, H), (0, 0, 0, sh_alpha))
    ImageDraw.Draw(sh).rounded_rectangle(
        [x1 + 5 * SS, y1 + 8 * SS, x2 - 2 * SS, y2 + 6 * SS],
        radius=radius,
        fill=(0, 0, 0, 0),
    )
    well.alpha_composite(sh.filter(ImageFilter.GaussianBlur(radius=6 * SS)))

    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=255)
    canvas.paste(well, (0, 0), mask)

    return canvas.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS)


def generate_keycap_png(pressed=False, theme="dark"):
    """Генерирует 4x SSAA корпус пэда со световодом по периметру (1-в-1 как в аккордах и метрономе)."""
    OUT_W, OUT_H = 260, 240
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS
    light_theme = (theme == "light")
    green_theme = (theme == "green")

    inset_x = (24 if pressed else 20) * SS
    inset_y = (22 if pressed else 18) * SS
    offset_y = (3 if pressed else -1) * SS

    kx1, ky1 = inset_x, inset_y + offset_y
    kx2, ky2 = W - inset_x, H - inset_y + offset_y
    radius = 28 * SS

    edge_rgb = (205, 210, 215) if light_theme else ((52, 56, 62) if green_theme else (46, 50, 56))
    base = Image.new("RGBA", (W, H), (*edge_rgb, 0))

    body = Image.new("RGBA", (W, H), (*edge_rgb, 255))
    b_draw = ImageDraw.Draw(body)
    for y in range(ky1, ky2 + 1):
        t = (y - ky1) / max(1, (ky2 - ky1))
        if light_theme:
            v = int(202 - 24 * t) if pressed else int(242 - 40 * t)
            col = (v, v + 2, v + 4, 255)
        elif green_theme:
            if pressed:
                v = int(68 - 26 * t)
            else:
                if t < 0.14:
                    k = t / 0.14
                    v = int(176 - 62 * k)
                elif t < 0.85:
                    k = (t - 0.14) / 0.71
                    v = int(114 - 66 * k)
                else:
                    k = (t - 0.85) / 0.15
                    v = int(48 - 18 * k)
            col = (v, v + 3, v + 6, 255)
        else:
            if pressed:
                v = int(62 - 24 * t)
            else:
                if t < 0.14:
                    k = t / 0.14
                    v = int(164 - 60 * k)
                elif t < 0.85:
                    k = (t - 0.14) / 0.71
                    v = int(104 - 64 * k)
                else:
                    k = (t - 0.85) / 0.15
                    v = int(40 - 18 * k)
            col = (v, v + 2, v + 5, 255)
        b_draw.line([(kx1, y), (kx2, y)], fill=col)

    body = _add_brushed_metal_grain(body, kx1, ky1, kx2, ky2, strength=4)

    top_hl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    th_draw = ImageDraw.Draw(top_hl)
    th_draw.rounded_rectangle(
        [kx1 + 2 * SS, ky1 + SS, kx2 - 2 * SS, ky1 + 10 * SS],
        radius=max(6 * SS, radius - 2 * SS),
        outline=(255, 255, 255, 130 if light_theme else (45 if pressed else 85)),
        width=SS,
    )
    body.alpha_composite(top_hl.filter(ImageFilter.GaussianBlur(radius=SS)))

    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle([kx1, ky1, kx2, ky2], radius=radius, fill=255)
    base.paste(body, (0, 0), mask)

    rim_pad = 12 * SS
    rx1, ry1 = kx1 + rim_pad, ky1 + rim_pad
    rx2, ry2 = kx2 - rim_pad, ky2 - rim_pad
    rim_r = max(8 * SS, radius - rim_pad)
    draw = ImageDraw.Draw(base)
    draw.rounded_rectangle(
        [rx1, ry1, rx2, ry2],
        radius=rim_r,
        outline=(86, 92, 98, 190) if light_theme else (14, 16, 20, 230),
        width=4 * SS,
    )
    base.putalpha(mask)
    meta = {
        "rim_box_norm": [
            round((rx1 / SS) / OUT_W, 4),
            round(1.0 - (ry2 / SS) / OUT_H, 4),
            round(((rx2 - rx1) / SS) / OUT_W, 4),
            round(((ry2 - ry1) / SS) / OUT_H, 4),
        ],
        "rim_radius_norm": round((rim_r / SS) / OUT_H, 4),
        "center_y_norm": round(1.0 - (((ky1 + ky2) * 0.5) / SS) / OUT_H, 4),
    }
    return base.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS), meta


def generate_icon_png(icon_name):
    """Генерирует крупные чёткие иконки 192x192 через 4x суперсэмплинг."""
    OUT = 192
    SS = 4
    S = OUT * SS
    cx, cy = S // 2, S // 2

    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    W = (255, 255, 255, 255)
    T = (0, 0, 0, 0)

    if icon_name == "chords":
        gx1, gy1 = cx - 148, cy - 168
        gx2, gy2 = cx + 148, cy + 168
        d.rounded_rectangle([gx1 - 14, gy1 - 18, gx2 + 14, gy1 + 18], radius=10, fill=W)
        for i in range(4):
            sx = int(gx1 + i * (gx2 - gx1) / 3)
            d.rounded_rectangle([sx - 11, gy1, sx + 11, gy2], radius=6, fill=W)
        for j in range(1, 4):
            fy = int(gy1 + j * (gy2 - gy1) / 3)
            d.rounded_rectangle([gx1, fy - 9, gx2, fy + 9], radius=5, fill=W)
        r = 34
        pts = [
            (gx1 + (gx2 - gx1) / 3, gy1 + (gy2 - gy1) * 0.5),
            (gx1 + 2 * (gx2 - gx1) / 3, gy1 + (gy2 - gy1) * 0.5),
            (gx1, gy1 + (gy2 - gy1) * 0.17),
        ]
        for px, py in pts:
            d.ellipse([px - r, py - r, px + r, py + r], fill=W)

    elif icon_name == "tonality":
        hx = cx - 36
        d.line([(hx - 54, cy - 155), (hx - 36, cy + 155)], fill=W, width=36)
        d.line([(hx + 54, cy - 155), (hx + 72, cy + 155)], fill=W, width=36)
        d.line([(hx - 122, cy - 42), (hx + 140, cy - 72)], fill=W, width=34)
        d.line([(hx - 122, cy + 68), (hx + 140, cy + 38)], fill=W, width=34)
        ax = cx + 158
        d.polygon([(ax, cy - 165), (ax - 44, cy - 92), (ax + 44, cy - 92)], fill=W)
        d.polygon([(ax, cy + 165), (ax - 44, cy + 92), (ax + 44, cy + 92)], fill=W)

    elif icon_name == "scroll":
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
        d.rounded_rectangle([cx - 56, cy - 168, cx + 172, cy + 60], radius=34, outline=W, width=32)
        d.rounded_rectangle([cx - 172, cy - 60, cx + 56, cy + 168], radius=34, fill=W)

    elif icon_name in ("font", "zoom"):
        lcx, lcy = cx - 34, cy - 34
        r_out, r_in = 132, 92
        d.ellipse([lcx - r_out, lcy - r_out, lcx + r_out, lcy + r_out], fill=W)
        d.ellipse([lcx - r_in, lcy - r_in, lcx + r_in, lcy + r_in], fill=T)
        d.line([(lcx + 84, lcy + 84), (cx + 174, cy + 174)], fill=W, width=44)
        d.ellipse([cx + 174 - 22, cy + 174 - 22, cx + 174 + 22, cy + 174 + 22], fill=W)

    elif icon_name == "variant":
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
        r = 74
        d.ellipse([cx - 88 - r, cy - 72 - r, cx - 88 + r, cy - 72 + r], fill=W)
        d.ellipse([cx + 88 - r, cy + 72 - r, cx + 88 + r, cy + 72 + r], outline=W, width=28)
        d.ellipse([cx + 88 - 28, cy + 72 - 28, cx + 88 + 28, cy + 72 + 28], fill=W)

    elif icon_name == "mode_notes":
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

    panel_dark_div, panel_meta = generate_panel_png(theme="dark", with_dividers=True)
    panel_green_div, _ = generate_panel_png(theme="green", with_dividers=True)
    panel_light_div, _ = generate_panel_png(theme="light", with_dividers=True)
    panel_dark_open, _ = generate_panel_png(theme="dark", with_dividers=False)
    panel_green_open, _ = generate_panel_png(theme="green", with_dividers=False)
    panel_light_open, _ = generate_panel_png(theme="light", with_dividers=False)

    well_dark = generate_button_well_png(theme="dark")
    up_dark, up_meta = generate_keycap_png(pressed=False, theme="dark")
    down_dark, down_meta = generate_keycap_png(pressed=True, theme="dark")

    well_green = generate_button_well_png(theme="green")
    up_green, _ = generate_keycap_png(pressed=False, theme="green")
    down_green, _ = generate_keycap_png(pressed=True, theme="green")

    well_light = generate_button_well_png(theme="light")
    up_light, _ = generate_keycap_png(pressed=False, theme="light")
    down_light, _ = generate_keycap_png(pressed=True, theme="light")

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
        f.write('"""HD-текстуры рэковой консоли, триггер-пэдов (dark/green/light) и 4x SSAA иконок."""\n\n')
        f.write(f"PANEL_SIZE = {panel_dark_div.size}\n")
        f.write(f"PANEL_META = {repr(panel_meta)}\n")
        f.write(f"BUTTON_SIZE = {well_dark.size}\n")
        f.write(f"UP_META = {repr(up_meta)}\n")
        f.write(f"DOWN_META = {repr(down_meta)}\n\n")
        f.write(f'PANEL_DARK_B64 = "{to_b64(panel_dark_div)}"\n')
        f.write(f'PANEL_GREEN_B64 = "{to_b64(panel_green_div)}"\n')
        f.write(f'PANEL_LIGHT_B64 = "{to_b64(panel_light_div)}"\n')
        f.write(f'PANEL_DARK_OPEN_B64 = "{to_b64(panel_dark_open)}"\n')
        f.write(f'PANEL_GREEN_OPEN_B64 = "{to_b64(panel_green_open)}"\n')
        f.write(f'PANEL_LIGHT_OPEN_B64 = "{to_b64(panel_light_open)}"\n\n')
        f.write(f'WELL_DARK_B64 = "{to_b64(well_dark)}"\n')
        f.write(f'KEY_UP_DARK_B64 = "{to_b64(up_dark)}"\n')
        f.write(f'KEY_DOWN_DARK_B64 = "{to_b64(down_dark)}"\n\n')
        f.write(f'WELL_GREEN_B64 = "{to_b64(well_green)}"\n')
        f.write(f'KEY_UP_GREEN_B64 = "{to_b64(up_green)}"\n')
        f.write(f'KEY_DOWN_GREEN_B64 = "{to_b64(down_green)}"\n\n')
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

    print(f"[OK] Сгенерированы 4x SSAA текстуры консоли и триггер-пэдов для песни: {out_path}")


if __name__ == "__main__":
    save_panel_button_assets()