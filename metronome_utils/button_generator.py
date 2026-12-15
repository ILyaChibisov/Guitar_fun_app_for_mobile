import base64
import io
import math
import os
import random
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "metronome")


def _add_brushed_metal_grain(img, x1, y1, x2, y2, strength=3):
    """Деликатная горизонтальная шлифовка алюминия."""
    rng = random.Random(42)
    grain = Image.new("RGBA", img.size, (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(grain)
    for y in range(y1, y2 + 1):
        delta = rng.randint(-strength, strength)
        if delta > 0:
            g_draw.line([(x1, y), (x2, y)], fill=(255, 255, 255, delta))
        elif delta < 0:
            g_draw.line([(x1, y), (x2, y)], fill=(0, 0, 0, -delta))
    return Image.alpha_composite(img, grain)


def _draw_screw_hi(draw, sx, sy, r, light_theme=False):
    """Аккуратный студийный винт под крест (в координатах 4x SSAA)."""
    # Углубление под шляпку
    draw.ellipse(
        [sx - r - 4, sy - r - 4, sx + r + 4, sy + r + 4],
        fill=(115, 122, 128, 220) if light_theme else (10, 12, 15, 240),
    )
    # Шляпка винта
    draw.ellipse(
        [sx - r, sy - r, sx + r, sy + r],
        fill=(196, 203, 210, 255) if light_theme else (82, 88, 96, 255),
        outline=(245, 248, 250, 210) if light_theme else (145, 153, 163, 170),
        width=3,
    )
    # Крестовой шлиц
    slot_col = (80, 86, 92, 240) if light_theme else (18, 20, 24, 245)
    arm = int(r * 0.52)
    w_slot = max(4, int(r * 0.22))
    draw.line([(sx - arm, sy), (sx + arm, sy)], fill=slot_col, width=w_slot)
    draw.line([(sx, sy - arm), (sx, sy + arm)], fill=slot_col, width=w_slot)


def _build_metal_plate(W, H, x1, y1, x2, y2, radius, light_theme=False, SS=4):
    """Строит чистую металлическую плиту с мягким градиентом и тонкой фаской без белых ореолов."""
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    plate = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    p_draw = ImageDraw.Draw(plate)

    for y in range(y1, y2 + 1):
        t = max(0.0, min(1.0, (y - y1) / max(1, (y2 - y1))))
        if light_theme:
            v = int(228 - 30 * t)
            col = (v, v + 2, v + 4, 255)
        else:
            if t < 0.08:
                k = t / 0.08
                v = int(72 - 22 * k)
            elif t < 0.92:
                k = (t - 0.08) / 0.84
                v = int(50 - 20 * k)
            else:
                k = (t - 0.92) / 0.08
                v = int(30 - 8 * k)
            col = (v, v + 2, v + 4, 255)
        p_draw.line([(x1, y), (x2, y)], fill=col)

    plate = _add_brushed_metal_grain(plate, x1, y1, x2, y2, strength=3)

    # Тонкая аккуратная фаска внутри контура (без засвета по внешнему краю)
    bv = ImageDraw.Draw(plate)
    bv.rounded_rectangle(
        [x1 + SS, y1 + SS, x2 - SS, y2 - SS],
        radius=radius - SS,
        outline=(255, 255, 255, 170 if light_theme else 65),
        width=SS,
    )
    bv.rounded_rectangle(
        [x1 + 2 * SS, y1 + 2 * SS, x2 - 2 * SS, y2 - 2 * SS],
        radius=radius - 2 * SS,
        outline=(0, 0, 0, 60 if light_theme else 160),
        width=SS,
    )

    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=255)
    canvas.paste(plate, (0, 0), mask)
    return canvas



def generate_panel_png(light_theme=False):
    """Генерирует HD-текстуру студийной рэковой панели под 4 триггер-пэда (960x180, 4x SSAA)."""
    OUT_W, OUT_H = 960, 180
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS

    pad = 6 * SS
    x1, y1 = pad, pad
    x2, y2 = W - pad, H - pad
    radius = 32 * SS

    canvas = _build_metal_plate(W, H, x1, y1, x2, y2, radius, light_theme=light_theme, SS=SS)
    draw = ImageDraw.Draw(canvas)

    bay_x1, bay_y1 = x1 + 48 * SS, y1 + 16 * SS
    bay_x2, bay_y2 = x2 - 48 * SS, y2 - 16 * SS
    bay_r = 22 * SS

    draw.rounded_rectangle(
        [bay_x1 - 2 * SS, bay_y1 - 2 * SS, bay_x2 + 2 * SS, bay_y2 + 2 * SS],
        radius=bay_r + 2 * SS,
        outline=(255, 255, 255, 180 if light_theme else 55),
        width=2 * SS,
    )

    bay_fill = (165, 172, 178, 255) if light_theme else (12, 14, 17, 255)
    bay = Image.new("RGBA", (W, H), bay_fill)
    bay_sh = Image.new("RGBA", (W, H), (0, 0, 0, 125 if light_theme else 235))
    ImageDraw.Draw(bay_sh).rounded_rectangle(
        [bay_x1 + 4 * SS, bay_y1 + 7 * SS, bay_x2 - 4 * SS, bay_y2 + 6 * SS],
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

    bay_w = bay_x2 - bay_x1
    div_top = bay_y1 + 14 * SS
    div_bot = bay_y2 - 14 * SS
    for i in (1, 2, 3):
        dx = int(round(bay_x1 + bay_w * (i / 4.0)))
        draw.line(
            [(dx - SS, div_top), (dx - SS, div_bot)],
            fill=(135, 142, 148, 165) if light_theme else (38, 42, 48, 195),
            width=2 * SS,
        )
        draw.line(
            [(dx + SS, div_top), (dx + SS, div_bot)],
            fill=(255, 255, 255, 95) if light_theme else (0, 0, 0, 185),
            width=2 * SS,
        )

    return canvas.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS)


def _get_well_rgb(theme="dark"):
    """Возвращает цвет гнезда кнопки точно в тон ниши текущей темы (без чёрного канта)."""
    if theme == "light":
        return (182, 188, 194)
    elif theme == "green":
        return (20, 25, 27)
    return (15, 17, 21)

def generate_button_well_png(light_theme=False, theme=None):
    """Генерирует гнездо под клавишу точно в тон ниши без тёмного канта (260x180, 4x SSAA)."""
    if theme is None:
        theme = "light" if light_theme else "dark"

    OUT_W, OUT_H = 260, 180
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS

    pad_x, pad_y = 10 * SS, 8 * SS
    x1, y1 = pad_x, pad_y
    x2, y2 = W - pad_x, H - pad_y
    radius = 28 * SS

    well_rgb = _get_well_rgb(theme)
    well = Image.new("RGBA", (W, H), (*well_rgb, 255))

    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=255)
    well.putalpha(mask)
    return well.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS)

def generate_keycap_png(pressed=False, light_theme=False, theme=None):
    """Генерирует объёмную клавишу 260x180 с посадкой в тон ниши без чёрного канта (4x SSAA)."""
    if theme is None:
        theme = "light" if light_theme else "dark"
    is_light = (theme == "light")

    OUT_W, OUT_H = 260, 180
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS

    wx1, wy1 = 10 * SS, 8 * SS
    wx2, wy2 = W - 10 * SS, H - 8 * SS
    w_radius = 28 * SS

    border_w = (9 if pressed else 7) * SS
    offset_y = (2 if pressed else 0) * SS

    kx1 = wx1 + border_w
    ky1 = wy1 + border_w + offset_y
    kx2 = wx2 - border_w
    ky2 = wy2 - border_w + offset_y
    radius = max(10 * SS, w_radius - border_w)

    well_rgb = _get_well_rgb(theme)
    base = Image.new("RGBA", (W, H), (*well_rgb, 255))

    # Мягкая контактная тень строго под самой клавишей (не доходит до внешнего края гнезда!)
    shadow_pad = 3 * SS
    key_shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(key_shadow).rounded_rectangle(
        [kx1 - shadow_pad, ky1 - shadow_pad + 2 * SS, kx2 + shadow_pad, ky2 + shadow_pad + 3 * SS],
        radius=radius + shadow_pad,
        fill=(0, 0, 0, 70 if is_light else 135),
    )
    base.alpha_composite(key_shadow.filter(ImageFilter.GaussianBlur(radius=3 * SS)))

    # Тело клавиши с металлическим градиентом
    body = Image.new("RGBA", (W, H), (*well_rgb, 255))
    b_draw = ImageDraw.Draw(body)
    for y in range(ky1, ky2 + 1):
        t = (y - ky1) / max(1, (ky2 - ky1))
        if is_light:
            v = int((202 - 24 * t) if pressed else (242 - 42 * t))
            col = (v, v + 2, v + 4, 255)
        else:
            if pressed:
                v = int(62 - 24 * t)
            else:
                if t < 0.14:
                    k = t / 0.14
                    v = int(172 - 58 * k)
                elif t < 0.85:
                    k = (t - 0.14) / 0.71
                    v = int(114 - 70 * k)
                else:
                    k = (t - 0.85) / 0.15
                    v = int(44 - 18 * k)
            col = (v, v + 2, v + 5, 255)
        b_draw.line([(kx1, y), (kx2, y)], fill=col)

    body = _add_brushed_metal_grain(body, kx1, ky1, kx2, ky2, strength=3)

    cx = W * 0.5
    half_w = (kx2 - kx1) * 0.5
    side_shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ss_draw = ImageDraw.Draw(side_shade)
    for x in range(kx1, kx2 + 1):
        nx = abs((x - cx) / max(1.0, half_w))
        if nx > 0.72:
            a = int((50 if is_light else 95) * ((nx - 0.72) / 0.28))
            ss_draw.line([(x, ky1), (x, ky2)], fill=(0, 0, 0, a))
    body.alpha_composite(side_shade)

    top_hl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    th_draw = ImageDraw.Draw(top_hl)
    th_draw.rounded_rectangle(
        [kx1 + 2 * SS, ky1 + SS, kx2 - 2 * SS, ky1 + 10 * SS],
        radius=radius - 2 * SS,
        outline=(255, 255, 255, 130 if is_light else (45 if pressed else 85)),
        width=SS,
    )
    body.alpha_composite(top_hl.filter(ImageFilter.GaussianBlur(radius=SS)))

    key_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(key_mask).rounded_rectangle([kx1, ky1, kx2, ky2], radius=radius, fill=255)
    base.paste(body, (0, 0), key_mask)

    rim_pad = 11 * SS
    rx1, ry1 = kx1 + rim_pad, ky1 + rim_pad
    rx2, ry2 = kx2 - rim_pad, ky2 - rim_pad
    rim_r = max(6 * SS, radius - rim_pad)

    draw = ImageDraw.Draw(base)
    draw.rounded_rectangle(
        [rx1, ry1, rx2, ry2],
        radius=rim_r,
        outline=(90, 96, 102, 185) if is_light else (18, 21, 25, 210),
        width=4 * SS,
    )

    outer_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(outer_mask).rounded_rectangle([wx1, wy1, wx2, wy2], radius=w_radius, fill=255)
    base.putalpha(outer_mask)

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
    """Генерирует крупные и чёткие иконки 192x192 через 4x суперсэмплинг (768x768 -> 192x192)."""
    OUT = 192
    SS = 4
    S = OUT * SS
    cx, cy = S // 2, S // 2
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    W = (255, 255, 255, 255)
    T = (0, 0, 0, 0)
    if icon_name == "play":
        d.polygon(
            [
                (cx - 126, cy - 172),
                (cx - 126, cy + 172),
                (cx + 176, cy),
            ],
            fill=W,
        )
    elif icon_name == "stop":
        r = 148
        d.rounded_rectangle([cx - r, cy - r, cx + r, cy + r], radius=38, fill=W)
    elif icon_name == "reset":
        r_out = 172
        r_in = 120
        d.ellipse([cx - r_out, cy - r_out, cx + r_out, cy + r_out], fill=W)
        d.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], fill=T)
        d.pieslice(
            [cx - r_out - 16, cy - r_out - 16, cx + r_out + 16, cy + r_out + 16],
            start=-52,
            end=22,
            fill=T,
        )
        r_mid = (r_out + r_in) * 0.5
        thick = (r_out - r_in) * 0.5
        end_rad = math.radians(22)
        ex = cx + r_mid * math.cos(end_rad)
        ey = cy + r_mid * math.sin(end_rad)
        d.ellipse([ex - thick, ey - thick, ex + thick, ey + thick], fill=W)
        tip_rad = math.radians(-52)
        bx = cx + r_mid * math.cos(tip_rad)
        by = cy + r_mid * math.sin(tip_rad)
        tx, ty = -math.sin(tip_rad), math.cos(tip_rad)
        nx, ny = math.cos(tip_rad), math.sin(tip_rad)
        p1 = (bx + tx * 82, by + ty * 82)
        p2 = (bx - tx * 34 + nx * 68, by - ty * 34 + ny * 68)
        p3 = (bx - tx * 34 - nx * 68, by - ty * 34 - ny * 68)
        d.polygon([p1, p2, p3], fill=W)
    elif icon_name == "accent":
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
    elif icon_name == "accent_off":
        base_note = generate_icon_png("accent").resize((S, S), Image.LANCZOS)
        img.alpha_composite(base_note)
        d.line([(cx - 160, cy + 160), (cx + 160, cy - 160)], fill=T, width=66)
        d.line([(cx - 150, cy + 150), (cx + 150, cy - 150)], fill=W, width=36)
        for px, py in [(cx - 150, cy + 150), (cx + 150, cy - 150)]:
            d.ellipse([px - 18, py - 18, px + 18, py + 18], fill=W)
    elif icon_name == "tone":
        d.rounded_rectangle([cx - 172, cy - 64, cx - 94, cy + 64], radius=18, fill=W)
        d.polygon(
            [
                (cx - 112, cy - 64),
                (cx - 10, cy - 144),
                (cx - 10, cy + 144),
                (cx - 112, cy + 64),
            ],
            fill=W,
        )
        for r_arc in (98, 164):
            arc_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
            ad = ImageDraw.Draw(arc_layer)
            thick = 36
            ad.pieslice(
                [cx - 20 - r_arc, cy - r_arc, cx - 20 + r_arc, cy + r_arc],
                start=-44,
                end=44,
                fill=W,
            )
            r_in = r_arc - thick
            ad.pieslice(
                [cx - 20 - r_in - 3, cy - r_in - 3, cx - 20 + r_in + 3, cy + r_in + 3],
                start=-50,
                end=50,
                fill=T,
            )
            r_m = r_arc - thick * 0.5
            cap_r = thick * 0.5
            for deg in (-44, 44):
                rad = math.radians(deg)
                px = (cx - 20) + r_m * math.cos(rad)
                py = cy + r_m * math.sin(rad)
                ad.ellipse([px - cap_r, py - cap_r, px + cap_r, py + cap_r], fill=W)
            img.alpha_composite(arc_layer)
    return img.resize((OUT, OUT), Image.LANCZOS)


def generate_led_strip_png(light_theme=False):
    """Генерирует узкую рэковую планку 960x104 для светодиодных индикаторов (4x SSAA)."""
    OUT_W, OUT_H = 960, 104
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS
    pad = 6 * SS
    x1, y1 = pad, pad
    x2, y2 = W - pad, H - pad
    radius = 24 * SS
    canvas = _build_metal_plate(W, H, x1, y1, x2, y2, radius, light_theme=light_theme, SS=SS)
    draw = ImageDraw.Draw(canvas)
    bay_x1, bay_y1 = x1 + 48 * SS, y1 + 12 * SS
    bay_x2, bay_y2 = x2 - 48 * SS, y2 - 12 * SS
    bay_r = 16 * SS
    draw.rounded_rectangle(
        [bay_x1 - 2 * SS, bay_y1 - 2 * SS, bay_x2 + 2 * SS, bay_y2 + 2 * SS],
        radius=bay_r + 2 * SS,
        outline=(255, 255, 255, 175 if light_theme else 55),
        width=2 * SS,
    )
    bay_fill = (165, 172, 178, 255) if light_theme else (12, 14, 17, 255)
    bay = Image.new("RGBA", (W, H), (*bay_fill[:3], 255))
    bay_sh = Image.new("RGBA", (W, H), (0, 0, 0, 125 if light_theme else 235))
    ImageDraw.Draw(bay_sh).rounded_rectangle(
        [bay_x1 + 3 * SS, bay_y1 + 5 * SS, bay_x2 - 3 * SS, bay_y2 + 4 * SS],
        radius=bay_r,
        fill=(0, 0, 0, 0),
    )
    bay.alpha_composite(bay_sh.filter(ImageFilter.GaussianBlur(radius=5 * SS)))
    bay_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(bay_mask).rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=255)
    canvas.paste(bay, (0, 0), bay_mask)
    screw_r = 7 * SS
    for sx, sy in [
        (x1 + 24 * SS, y1 + 18 * SS),
        (x2 - 24 * SS, y1 + 18 * SS),
        (x1 + 24 * SS, y2 - 18 * SS),
        (x2 - 24 * SS, y2 - 18 * SS),
    ]:
        _draw_screw_hi(draw, sx, sy, screw_r, light_theme=light_theme)
    return canvas.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS)


def generate_pendulum_dual_card_png(theme_id="dark"):
    """Спаренная рэковая карточка (960x560, 4x SSAA) без вшитых винтов."""
    light_theme = (theme_id == "light")
    green_theme = (theme_id == "green")

    OUT_W, OUT_H = 960, 560
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS

    pad = 6 * SS
    x1, y1 = pad, pad
    x2, y2 = W - pad, H - pad
    radius = 32 * SS

    canvas = _build_metal_plate(W, H, x1, y1, x2, y2, radius, light_theme=light_theme, SS=SS)
    draw = ImageDraw.Draw(canvas)

    if light_theme:
        bay_fill = (182, 188, 194, 255)
        shadow_alpha = 115
    elif green_theme:
        bay_fill = (20, 25, 27, 255)
        shadow_alpha = 220
    else:
        bay_fill = (15, 17, 21, 255)
        shadow_alpha = 235

    bx1, bx2 = x1 + 48 * SS, x2 - 48 * SS
    bays = [
        (bx1, 26 * SS, bx2, 444 * SS, 22 * SS),
        (bx1, 460 * SS, bx2, 534 * SS, 18 * SS),
    ]
    for rx1, ry1, rx2, ry2, bay_r in bays:
        draw.rounded_rectangle(
            [rx1 - 2 * SS, ry1 - 2 * SS, rx2 + 2 * SS, ry2 + 2 * SS],
            radius=bay_r + 2 * SS,
            outline=(255, 255, 255, 180 if light_theme else 55),
            width=2 * SS,
        )

        bay = Image.new("RGBA", (W, H), bay_fill)
        bay_sh = Image.new("RGBA", (W, H), (0, 0, 0, shadow_alpha))
        ImageDraw.Draw(bay_sh).rounded_rectangle(
            [rx1 + 4 * SS, ry1 + 6 * SS, rx2 - 4 * SS, ry2 + 5 * SS],
            radius=bay_r,
            fill=(0, 0, 0, 0),
        )
        bay.alpha_composite(bay_sh.filter(ImageFilter.GaussianBlur(radius=6 * SS)))
        ImageDraw.Draw(bay).rounded_rectangle(
            [rx1, ry1, rx2, ry2],
            radius=bay_r,
            outline=(115, 122, 128, 220) if light_theme else (6, 8, 10, 240),
            width=2 * SS,
        )

        bay_mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(bay_mask).rounded_rectangle([rx1, ry1, rx2, ry2], radius=bay_r, fill=255)
        canvas.paste(bay, (0, 0), bay_mask)

    return canvas.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS)


def generate_counter_panel_png(light_theme=False):
    """Генерирует компактную студийную консоль счётчика (4x SSAA)."""
    OUT_W, OUT_H = 360, 96
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS
    x1, y1 = 2 * SS, 2 * SS
    x2, y2 = W - 2 * SS, H - 2 * SS
    radius = 22 * SS
    canvas = _build_metal_plate(W, H, x1, y1, x2, y2, radius, light_theme=light_theme, SS=SS)
    draw = ImageDraw.Draw(canvas)
    bay_x1, bay_y1 = x1 + 34 * SS, y1 + 10 * SS
    bay_x2, bay_y2 = x2 - 34 * SS, y2 - 10 * SS
    bay_r = 15 * SS
    draw.rounded_rectangle(
        [bay_x1 - 2 * SS, bay_y1 - 2 * SS, bay_x2 + 2 * SS, bay_y2 + 2 * SS],
        radius=bay_r + 2 * SS,
        outline=(255, 255, 255, 175 if light_theme else 55),
        width=2 * SS,
    )
    bay_fill = (172, 179, 185, 255) if light_theme else (12, 14, 18, 255)
    bay = Image.new("RGBA", (W, H), (*bay_fill[:3], 255))
    bay_sh = Image.new("RGBA", (W, H), (0, 0, 0, 125 if light_theme else 235))
    ImageDraw.Draw(bay_sh).rounded_rectangle(
        [bay_x1 + 3 * SS, bay_y1 + 5 * SS, bay_x2 - 3 * SS, bay_y2 + 4 * SS],
        radius=bay_r,
        fill=(0, 0, 0, 0),
    )
    bay.alpha_composite(bay_sh.filter(ImageFilter.GaussianBlur(radius=4 * SS)))
    bay_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(bay_mask).rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=255)
    canvas.paste(bay, (0, 0), bay_mask)
    gx1, gy1 = bay_x1 + 6 * SS, bay_y1 + 5 * SS
    gx2, gy2 = bay_x2 - 6 * SS, bay_y2 - 5 * SS
    gr = 11 * SS
    scr = Image.new("RGBA", (W, H), (8, 11, 10, 255))
    s_draw = ImageDraw.Draw(scr)
    s_draw.rounded_rectangle(
        [gx1 + 4 * SS, gy1 + 3 * SS, gx2 - 4 * SS, gy1 + int((gy2 - gy1) * 0.35)],
        radius=gr - 3 * SS,
        fill=(255, 255, 255, 14),
    )
    scr_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(scr_mask).rounded_rectangle([gx1, gy1, gx2, gy2], radius=gr, fill=255)
    canvas.paste(scr, (0, 0), scr_mask)
    for sx, sy in [
        (x1 + 17 * SS, y1 + 19 * SS),
        (x2 - 17 * SS, y1 + 19 * SS),
        (x1 + 17 * SS, y2 - 19 * SS),
        (x2 - 17 * SS, y2 - 19 * SS),
    ]:
        _draw_screw_hi(draw, sx, sy, 6 * SS, light_theme=light_theme)
    meta = {
        "glass_box_norm": [
            round((gx1 / SS) / OUT_W, 4),
            round(1.0 - (gy2 / SS) / OUT_H, 4),
            round(((gx2 - gx1) / SS) / OUT_W, 4),
            round(((gy2 - gy1) / SS) / OUT_H, 4),
        ],
        "glass_radius_norm": round((gr / SS) / OUT_H, 4),
    }
    return canvas.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS), meta


def generate_panel_rim_overlay_png(theme_id="dark"):
    """Генерирует сглаженную окантовку ниши панели кнопок (4x SSAA -> 960x180)."""
    OUT_W, OUT_H = 960, 180
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS

    pad = 6 * SS
    bay_x1 = pad + 48 * SS
    bay_y1 = pad + 16 * SS
    bay_x2 = W - pad - 48 * SS
    bay_y2 = H - pad - 16 * SS
    bay_r = 22 * SS

    if theme_id == "light":
        col = (20, 148, 76, 175)
        glow_col = (20, 148, 76, 42)
    elif theme_id == "dark":
        col = (255, 134, 12, 165)
        glow_col = (255, 134, 12, 42)
    else:
        col = (46, 235, 102, 165)
        glow_col = (46, 235, 102, 42)

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle(
        [bay_x1, bay_y1, bay_x2, bay_y2],
        radius=bay_r,
        outline=glow_col,
        width=6 * SS,
    )
    layer.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=3 * SS)))
    ImageDraw.Draw(layer).rounded_rectangle(
        [bay_x1, bay_y1, bay_x2, bay_y2],
        radius=bay_r,
        outline=col,
        width=int(2.2 * SS),
    )
    return layer.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS)


def generate_dual_card_rim_overlay_png(theme_id="dark"):
    """Генерирует сглаженную окантовку обеих ниш нижней карточки (4x SSAA -> 960x560)."""
    OUT_W, OUT_H = 960, 560
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS

    pad = 6 * SS
    bx1 = pad + 48 * SS
    bx2 = W - pad - 48 * SS
    bays = [
        (bx1, 26 * SS, bx2, 444 * SS, 22 * SS),
        (bx1, 460 * SS, bx2, 534 * SS, 18 * SS),
    ]

    if theme_id == "light":
        col = (20, 148, 76, 175)
        glow_col = (20, 148, 76, 42)
    elif theme_id == "dark":
        col = (255, 134, 12, 165)
        glow_col = (255, 134, 12, 42)
    else:
        col = (46, 235, 102, 165)
        glow_col = (46, 235, 102, 42)

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(glow)
    l_draw = ImageDraw.Draw(layer)

    for rx1, ry1, rx2, ry2, bay_r in bays:
        g_draw.rounded_rectangle(
            [rx1, ry1, rx2, ry2],
            radius=bay_r,
            outline=glow_col,
            width=6 * SS,
        )
        l_draw.rounded_rectangle(
            [rx1, ry1, rx2, ry2],
            radius=bay_r,
            outline=col,
            width=int(2.2 * SS),
        )

    layer = Image.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=3 * SS)), layer)
    return layer.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS)


def save_button_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    dual_dark = generate_pendulum_dual_card_png(theme_id="dark")
    dual_green = generate_pendulum_dual_card_png(theme_id="green")
    dual_light = generate_pendulum_dual_card_png(theme_id="light")

    dual_rim_dark = generate_dual_card_rim_overlay_png(theme_id="dark")
    dual_rim_green = generate_dual_card_rim_overlay_png(theme_id="green")
    dual_rim_light = generate_dual_card_rim_overlay_png(theme_id="light")

    cnt_dark, cnt_meta = generate_counter_panel_png(light_theme=False)
    cnt_light, _ = generate_counter_panel_png(light_theme=True)

    panel_dark = generate_panel_png(light_theme=False)
    panel_light = generate_panel_png(light_theme=True)

    panel_rim_dark = generate_panel_rim_overlay_png(theme_id="dark")
    panel_rim_green = generate_panel_rim_overlay_png(theme_id="green")
    panel_rim_light = generate_panel_rim_overlay_png(theme_id="light")

    led_strip_dark = generate_led_strip_png(light_theme=False)
    led_strip_light = generate_led_strip_png(light_theme=True)

    well_dark = generate_button_well_png(light_theme=False)
    up_dark, up_meta = generate_keycap_png(pressed=False, light_theme=False)
    down_dark, down_meta = generate_keycap_png(pressed=True, light_theme=False)

    well_light = generate_button_well_png(light_theme=True)
    up_light, _ = generate_keycap_png(pressed=False, light_theme=True)
    down_light, _ = generate_keycap_png(pressed=True, light_theme=True)

    well_green = generate_button_well_png(theme="green")
    up_green, _ = generate_keycap_png(pressed=False, theme="green")
    down_green, _ = generate_keycap_png(pressed=True, theme="green")

    icon_names = ["play", "stop", "reset", "accent", "accent_off", "tone"]
    icons_b64 = {name: generate_icon_png(name) for name in icon_names}

    def to_b64(img):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    out_path = os.path.join(OUTPUT_DIR, "button_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""HD-текстуры рэковой панели, триггер-пэдов (dark/light) и 4x SSAA иконок."""\n\n')
        f.write(f"PANEL_SIZE = {panel_dark.size}\n")
        f.write(f"BUTTON_SIZE = {well_dark.size}\n")
        f.write(f"UP_META = {repr(up_meta)}\n")
        f.write(f"DOWN_META = {repr(down_meta)}\n\n")

        f.write(f'LED_STRIP_DARK_B64 = "{to_b64(led_strip_dark)}"\n')
        f.write(f'LED_STRIP_LIGHT_B64 = "{to_b64(led_strip_light)}"\n\n')

        f.write(f"COUNTER_META = {repr(cnt_meta)}\n")
        f.write(f'COUNTER_DARK_B64 = "{to_b64(cnt_dark)}"\n')
        f.write(f'COUNTER_LIGHT_B64 = "{to_b64(cnt_light)}"\n\n')

        f.write(f'DUAL_CARD_DARK_B64 = "{to_b64(dual_dark)}"\n')
        f.write(f'DUAL_CARD_GREEN_B64 = "{to_b64(dual_green)}"\n')
        f.write(f'DUAL_CARD_LIGHT_B64 = "{to_b64(dual_light)}"\n\n')

        f.write(f'DUAL_RIM_DARK_B64 = "{to_b64(dual_rim_dark)}"\n')
        f.write(f'DUAL_RIM_GREEN_B64 = "{to_b64(dual_rim_green)}"\n')
        f.write(f'DUAL_RIM_LIGHT_B64 = "{to_b64(dual_rim_light)}"\n\n')

        f.write(f'PANEL_DARK_B64 = "{to_b64(panel_dark)}"\n')
        f.write(f'PANEL_LIGHT_B64 = "{to_b64(panel_light)}"\n\n')

        f.write(f'PANEL_RIM_DARK_B64 = "{to_b64(panel_rim_dark)}"\n')
        f.write(f'PANEL_RIM_GREEN_B64 = "{to_b64(panel_rim_green)}"\n')
        f.write(f'PANEL_RIM_LIGHT_B64 = "{to_b64(panel_rim_light)}"\n\n')

        f.write(f'WELL_DARK_B64 = "{to_b64(well_dark)}"\n')
        f.write(f'KEY_UP_DARK_B64 = "{to_b64(up_dark)}"\n')
        f.write(f'KEY_DOWN_DARK_B64 = "{to_b64(down_dark)}"\n\n')

        f.write(f'WELL_LIGHT_B64 = "{to_b64(well_light)}"\n')
        f.write(f'KEY_UP_LIGHT_B64 = "{to_b64(up_light)}"\n')
        f.write(f'KEY_DOWN_LIGHT_B64 = "{to_b64(down_light)}"\n\n')

        f.write(f'WELL_GREEN_B64 = "{to_b64(well_green)}"\n')
        f.write(f'KEY_UP_GREEN_B64 = "{to_b64(up_green)}"\n')
        f.write(f'KEY_DOWN_GREEN_B64 = "{to_b64(down_green)}"\n\n')


        f.write("ICONS_PNG_BASE64 = {\n")
        for name, img in icons_b64.items():
            f.write(f'    "{name}": "{to_b64(img)}",\n')
        f.write("}\n")

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import classic_graphite, fader_assets, button_assets\n")
    print(f"[OK] Сгенерированы 4x SSAA HD-текстуры рэковой панели и триггер-пэдов: {out_path}")



if __name__ == "__main__":
    save_button_assets()