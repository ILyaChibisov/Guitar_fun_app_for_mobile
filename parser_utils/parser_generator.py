# parser_utils/parser_generator.py
import base64
import io
import os
from PIL import Image, ImageDraw, ImageFilter

from metronome_utils.button_generator import (
    generate_button_well_png,
    generate_icon_png,
    generate_keycap_png,
)
from metronome_utils.fader_generator import _add_brushed_metal_grain

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "parser")


def _draw_screw(draw, sx, sy, r=8, light_theme=False):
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


def _create_base_plate(W, H, radius, light_theme):
    pad = 4
    x1, y1 = pad, pad
    x2, y2 = W - pad, H - pad
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    p_draw = ImageDraw.Draw(plate)
    for y in range(y1, y2 + 1):
        t = (y - y1) / max(1, (y2 - y1))
        if light_theme:
            v = int(228 - 32 * t)
            col = (v, v + 2, v + 4, 252)
        else:
            if t < 0.08:
                v = int(78 - 26 * (t / 0.08))
            elif t < 0.92:
                v = int(52 - 22 * ((t - 0.08) / 0.84))
            else:
                v = int(30 - 10 * ((t - 0.92) / 0.08))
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
    return canvas, (x1, y1, x2, y2)


def _draw_recessed_bay(canvas, rect, bay_r, theme, dividers=0, is_pad_bay=False):
    W, H = canvas.size
    bx1, by1, bx2, by2 = rect
    light_theme = theme == "light"
    green_theme = theme == "green"

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [bx1 - 2, by1 - 1, bx2 + 2, by2 + 3],
        radius=bay_r + 2,
        outline=(255, 255, 255, 160 if light_theme else 48),
        width=2,
    )

    bay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    b_draw = ImageDraw.Draw(bay)
    if light_theme:
        bay_fill = (172, 179, 185, 255) if is_pad_bay else (228, 233, 236, 255)
        shadow_alpha = 125
    elif green_theme:
        bay_fill = (14, 17, 19, 252) if is_pad_bay else (22, 26, 29, 248)
        shadow_alpha = 225
    else:
        bay_fill = (12, 14, 17, 255)
        shadow_alpha = 238

    b_draw.rounded_rectangle([bx1, by1, bx2, by2], radius=bay_r, fill=bay_fill)
    bay_sh = Image.new("RGBA", (W, H), (0, 0, 0, shadow_alpha))
    ImageDraw.Draw(bay_sh).rounded_rectangle(
        [bx1 + 3, by1 + 6, bx2 - 2, by2 + 5], radius=bay_r, fill=(0, 0, 0, 0)
    )
    bay.alpha_composite(bay_sh.filter(ImageFilter.GaussianBlur(radius=6)))

    bay_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(bay_mask).rounded_rectangle([bx1, by1, bx2, by2], radius=bay_r, fill=255)
    canvas.paste(bay, (0, 0), bay_mask)

    if dividers > 0:
        draw = ImageDraw.Draw(canvas)
        bay_w = bx2 - bx1
        for i in range(1, dividers + 1):
            dx = int(bx1 + bay_w * (i / (dividers + 1)))
            if is_pad_bay:
                draw.line(
                    [(dx, by1 + 14), (dx, by2 - 14)],
                    fill=(135, 142, 148, 160) if light_theme else (38, 42, 48, 190),
                    width=2,
                )
                draw.line(
                    [(dx + 2, by1 + 14), (dx + 2, by2 - 14)],
                    fill=(255, 255, 255, 90) if light_theme else (0, 0, 0, 180),
                    width=2,
                )
            else:
                draw.line([(dx - 2, by1 + 4), (dx - 2, by2 - 4)], fill=(0, 0, 0, 175), width=2)
                draw.line(
                    [(dx, by1 + 4), (dx, by2 - 4)],
                    fill=(70, 76, 82, 245) if not light_theme else (185, 192, 198, 245),
                    width=2,
                )
                draw.line(
                    [(dx + 2, by1 + 4), (dx + 2, by2 - 4)],
                    fill=(255, 255, 255, 45 if not light_theme else 140),
                    width=1,
                )


def generate_triple_rack_box_png(theme="dark"):
    """
    Объединённая студийная рэковая стойка (960x616) с тремя нишами:
      1) Настройки (поддомен + диапазон букв): y = 18..296 (высота 278)
      2) Триггер-пэды управления: y = 312..442 (высота 130)
      3) Единое LED-табло статистики (4 секции): y = 458..598 (высота 140)
    """
    W, H = 960, 616
    light_theme = theme == "light"
    canvas, (x1, y1, x2, y2) = _create_base_plate(W, H, radius=30, light_theme=light_theme)

    bay_pad_x = 38
    bx1, bx2 = x1 + bay_pad_x, x2 - bay_pad_x
    bay_r = 20

    bay_specs = [
        ((bx1, 18, bx2, 296), 0, False),
        ((bx1, 312, bx2, 442), 1, True),
        ((bx1, 458, bx2, 598), 3, False),
    ]

    bays_norm = []
    for rect, divs, is_pad in bay_specs:
        _draw_recessed_bay(canvas, rect, bay_r=bay_r, theme=theme, dividers=divs, is_pad_bay=is_pad)
        rx1, ry1, rx2, ry2 = rect
        bays_norm.append([
            round(rx1 / W, 4),
            round(1.0 - ry2 / H, 4),
            round((rx2 - rx1) / W, 4),
            round((ry2 - ry1) / H, 4),
        ])

    draw = ImageDraw.Draw(canvas)
    screw_x_l = x1 + bay_pad_x // 2
    screw_x_r = x2 - bay_pad_x // 2
    for sx, sy in [
        (screw_x_l, y1 + 24),
        (screw_x_r, y1 + 24),
        (screw_x_l, y2 - 24),
        (screw_x_r, y2 - 24),
    ]:
        _draw_screw(draw, sx, sy, r=8, light_theme=light_theme)

    meta = {
        "bays_norm": bays_norm,
        "bay_radius_norm": round(bay_r / H, 4),
    }
    return canvas, meta


def generate_double_rack_box_png(theme="dark"):
    """
    Двойная студийная рэковая стойка (960x324) для парсеров без выбора диапазона (AccordPro / Akkordus):
      1) Триггер-пэды управления (4 кнопки): y = 18..154 (высота 136)
      2) Единое LED-табло статистики (4 секции с 3 перегородками): y = 168..306 (высота 138)
    """
    W, H = 960, 324
    light_theme = theme == "light"
    canvas, (x1, y1, x2, y2) = _create_base_plate(W, H, radius=30, light_theme=light_theme)

    bay_pad_x = 38
    bx1, bx2 = x1 + bay_pad_x, x2 - bay_pad_x
    bay_r = 20

    bay_specs = [
        ((bx1, 18, bx2, 154), 0, True),
        ((bx1, 168, bx2, 306), 3, False),
    ]

    bays_norm = []
    for rect, divs, is_pad in bay_specs:
        _draw_recessed_bay(canvas, rect, bay_r=bay_r, theme=theme, dividers=divs, is_pad_bay=is_pad)
        rx1, ry1, rx2, ry2 = rect
        bays_norm.append([
            round(rx1 / W, 4),
            round(1.0 - ry2 / H, 4),
            round((rx2 - rx1) / W, 4),
            round((ry2 - ry1) / H, 4),
        ])

    draw = ImageDraw.Draw(canvas)
    screw_x_l = x1 + bay_pad_x // 2
    screw_x_r = x2 - bay_pad_x // 2
    for sx, sy in [
        (screw_x_l, y1 + 24),
        (screw_x_r, y1 + 24),
        (screw_x_l, y2 - 24),
        (screw_x_r, y2 - 24),
    ]:
        _draw_screw(draw, sx, sy, r=8, light_theme=light_theme)

    meta = {
        "bays_norm": bays_norm,
        "bay_radius_norm": round(bay_r / H, 4),
    }
    return canvas, meta



def generate_rack_box_png(W, H, theme="dark", bay_pad_x=38, bay_pad_y=14, radius=28, dividers=0):
    """Генерирует одиночную рэковую панель с винтами и утопленной нишей (для карточки песни)."""
    light_theme = theme == "light"
    canvas, (x1, y1, x2, y2) = _create_base_plate(W, H, radius=radius, light_theme=light_theme)

    bay_x1, bay_y1 = x1 + bay_pad_x, y1 + bay_pad_y
    bay_x2, bay_y2 = x2 - bay_pad_x, y2 - bay_pad_y
    bay_r = max(14, radius - 10)

    _draw_recessed_bay(canvas, (bay_x1, bay_y1, bay_x2, bay_y2), bay_r=bay_r, theme=theme, dividers=dividers)

    draw = ImageDraw.Draw(canvas)
    screw_x_l = x1 + bay_pad_x // 2
    screw_x_r = x2 - bay_pad_x // 2
    screw_y_t = y1 + max(22, bay_pad_y + 10)
    screw_y_b = y2 - max(22, bay_pad_y + 10)
    for sx, sy in [
        (screw_x_l, screw_y_t),
        (screw_x_r, screw_y_t),
        (screw_x_l, screw_y_b),
        (screw_x_r, screw_y_b),
    ]:
        _draw_screw(draw, sx, sy, r=8, light_theme=light_theme)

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


def _draw_metallic_guitar_layer(S, cx, cy, angle_deg=40):
    """Рисует детализированную металлизированную гитару в высоком разрешении (4x SSAA)."""
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    sil = Image.new("L", (S, S), 0)
    sd = ImageDraw.Draw(sil)

    sd.ellipse([cx - 116, cy + 16, cx + 116, cy + 226], fill=255)
    sd.ellipse([cx - 88, cy - 88, cx + 88, cy + 84], fill=255)
    sd.polygon(
        [
            (cx - 86, cy - 10),
            (cx + 86, cy - 10),
            (cx + 112, cy + 100),
            (cx - 112, cy + 100),
        ],
        fill=255,
    )
    sd.rectangle([cx - 21, cy - 238, cx + 21, cy - 68], fill=255)
    sd.rounded_rectangle([cx - 32, cy - 306, cx + 32, cy - 232], radius=10, fill=255)
    for py in (cy - 288, cy - 266, cy - 244):
        sd.rounded_rectangle([cx - 48, py - 6, cx - 28, py + 6], radius=3, fill=255)
        sd.rounded_rectangle([cx + 28, py - 6, cx + 48, py + 6], radius=3, fill=255)

    metal = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    md = ImageDraw.Draw(metal)
    for y in range(cy - 315, cy + 235):
        t = (y - (cy - 315)) / 550.0
        if t < 0.25:
            v = int(238 - 42 * (t / 0.25))
        elif t < 0.55:
            v = int(196 + 38 * ((t - 0.25) / 0.30))
        elif t < 0.85:
            v = int(234 - 78 * ((t - 0.55) / 0.30))
        else:
            v = int(156 - 30 * ((t - 0.85) / 0.15))
        md.line([(0, y), (S, y)], fill=(v, v + 4, v + 10, 255))
    metal = _add_brushed_metal_grain(metal, cx - 130, cy - 315, cx + 130, cy + 235, strength=5)
    layer.paste(metal, (0, 0), sil)

    hi_mask = Image.new("L", (S, S), 0)
    hd = ImageDraw.Draw(hi_mask)
    hd.ellipse([cx - 108, cy + 22, cx + 102, cy + 218], fill=255)
    hd.ellipse([cx - 98, cy + 32, cx + 106, cy + 220], fill=0)
    hd.ellipse([cx - 80, cy - 82, cx + 76, cy + 78], fill=255)
    hd.ellipse([cx - 70, cy - 72, cx + 80, cy + 80], fill=0)
    layer.paste(Image.new("RGBA", (S, S), (255, 255, 255, 195)), (0, 0), hi_mask)

    d = ImageDraw.Draw(layer)
    DARK_STEEL = (28, 32, 38, 255)
    MID_STEEL = (68, 74, 84, 255)
    CHROME = (242, 246, 252, 255)

    d.rectangle([cx - 17, cy - 232, cx + 17, cy - 34], fill=DARK_STEEL)
    for fy in range(cy - 216, cy - 36, 22):
        d.line([(cx - 16, fy), (cx + 16, fy)], fill=(175, 182, 192, 220), width=3)

    d.rounded_rectangle([cx - 26, cy - 300, cx + 26, cy - 234], radius=7, fill=MID_STEEL, outline=DARK_STEEL, width=3)
    for py in (cy - 288, cy - 266, cy - 244):
        d.ellipse([cx - 16, py - 4, cx - 8, py + 4], fill=CHROME)
        d.ellipse([cx + 8, py - 4, cx + 16, py + 4], fill=CHROME)

    d.ellipse([cx - 42, cy - 22, cx + 42, cy + 62], fill=CHROME)
    d.ellipse([cx - 35, cy - 15, cx + 35, cy + 55], fill=(18, 22, 26, 255))

    d.rounded_rectangle([cx - 44, cy + 122, cx + 44, cy + 144], radius=5, fill=DARK_STEEL)
    d.line([(cx - 36, cy + 130), (cx + 36, cy + 130)], fill=CHROME, width=4)

    for sx in (cx - 10, cx - 4, cx + 4, cx + 10):
        d.line([(sx, cy - 280), (sx, cy + 130)], fill=(230, 236, 244, 150), width=2)

    rot = layer.rotate(-angle_deg, resample=Image.BICUBIC, center=(cx, cy))
    alpha = rot.split()[3]

    shadow = Image.new("RGBA", (S, S), (0, 0, 0, 165))
    shadow_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    shadow_layer.paste(shadow, (8, 14), alpha)
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=8))

    outline_mask = alpha.filter(ImageFilter.MaxFilter(11))
    out_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    out_layer.paste(Image.new("RGBA", (S, S), (14, 18, 22, 245)), (0, 0), outline_mask)

    res = Image.alpha_composite(shadow_layer, out_layer)
    res = Image.alpha_composite(res, rot)
    return res


def generate_guitar_smile_png():
    """Генерирует 4x SSAA объёмную металлизированную гитару для левой части карточки песни."""
    OUT = 160
    SS = 4
    S = OUT * SS
    cx, cy = S // 2, S // 2 + 12
    img = _draw_metallic_guitar_layer(S, cx, cy, angle_deg=42)
    return img.resize((OUT, OUT), Image.Resampling.LANCZOS)


def generate_status_badge_smile_png(kind="new"):
    """
    Генерирует 4x SSAA цветные объёмные бейджи статуса в едином студийном стиле:
    - 'new' (Новая песня): зелёный скруглённый квадрат с галочкой
    - 'dup' (Повтор): жёлто-янтарный треугольник с восклицательным знаком
    - 'err' (Ошибка): красный скруглённый квадрат с крестиком
    """
    OUT = 144
    SS = 4
    S = OUT * SS
    cx, cy = S // 2, S // 2
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    INK = (16, 20, 24, 255)

    def _apply_vertical_bevel(shape_mask, c_top, c_bot, rim_hi, rim_sh):
        grad = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        gd = ImageDraw.Draw(grad)
        for y in range(60, S - 60):
            t = (y - 60) / float(S - 120)
            r = int(c_top[0] + (c_bot[0] - c_top[0]) * t)
            g = int(c_top[1] + (c_bot[1] - c_top[1]) * t)
            b = int(c_top[2] + (c_bot[2] - c_top[2]) * t)
            gd.line([(0, y), (S, y)], fill=(r, g, b, 255))

        sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        sh.paste(Image.new("RGBA", (S, S), (0, 0, 0, 155)), (0, 12), shape_mask)
        sh = sh.filter(ImageFilter.GaussianBlur(radius=9))
        img.alpha_composite(sh)

        outer = shape_mask.filter(ImageFilter.MaxFilter(15))
        out_rgba = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        out_rgba.paste(Image.new("RGBA", (S, S), INK), (0, 0), outer)
        img.alpha_composite(out_rgba)

        body = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        body.paste(grad, (0, 0), shape_mask)

        inner1 = shape_mask.filter(ImageFilter.MinFilter(7))
        inner2 = shape_mask.filter(ImageFilter.MinFilter(17))
        rim_mask = Image.new("L", (S, S), 0)
        rim_mask.paste(inner1, (0, 0))
        rim_mask.paste(0, (0, 0), inner2)

        rim_grad = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        rgd = ImageDraw.Draw(rim_grad)
        for y in range(60, S - 60):
            t = (y - 60) / float(S - 120)
            col = rim_hi if t < 0.52 else rim_sh
            rgd.line([(0, y), (S, y)], fill=col)
        body.paste(rim_grad, (0, 0), rim_mask)
        img.alpha_composite(body)

    if kind == "new":
        mask = Image.new("L", (S, S), 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            [cx - 196, cy - 196, cx + 196, cy + 196], radius=78, fill=255
        )
        _apply_vertical_bevel(
            mask,
            c_top=(68, 224, 126),
            c_bot=(24, 162, 78),
            rim_hi=(165, 255, 198, 195),
            rim_sh=(14, 108, 50, 175),
        )
        d = ImageDraw.Draw(img)
        pts = [(cx - 96, cy + 8), (cx - 24, cy + 84), (cx + 106, cy - 78)]
        d.line([(x, y + 8) for x, y in pts], fill=(12, 84, 40, 210), width=42, joint="curve")
        d.line(pts, fill=(248, 255, 250, 255), width=36, joint="curve")

    elif kind == "dup":
        tri = Image.new("L", (S, S), 0)
        td = ImageDraw.Draw(tri)
        poly = [(cx, cy - 192), (cx + 212, cy + 174), (cx - 212, cy + 174)]
        td.polygon(poly, fill=255)
        tri = tri.filter(ImageFilter.GaussianBlur(radius=14))
        tri = tri.point(lambda p: 255 if p > 128 else 0)
        _apply_vertical_bevel(
            tri,
            c_top=(255, 214, 48),
            c_bot=(226, 152, 16),
            rim_hi=(255, 244, 160, 210),
            rim_sh=(162, 102, 8, 180),
        )
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([cx - 20, cy - 64, cx + 20, cy + 56], radius=16, fill=(24, 24, 26, 255))
        d.ellipse([cx - 22, cy + 78, cx + 22, cy + 122], fill=(24, 24, 26, 255))

    else:
        mask = Image.new("L", (S, S), 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            [cx - 196, cy - 196, cx + 196, cy + 196], radius=78, fill=255
        )
        _apply_vertical_bevel(
            mask,
            c_top=(248, 76, 76),
            c_bot=(186, 32, 36),
            rim_hi=(255, 168, 168, 195),
            rim_sh=(122, 16, 20, 180),
        )
        d = ImageDraw.Draw(img)
        off = 82
        d.line([(cx - off, cy - off + 8), (cx + off, cy + off + 8)], fill=(116, 16, 20, 215), width=40)
        d.line([(cx + off, cy - off + 8), (cx - off, cy + off + 8)], fill=(116, 16, 20, 215), width=40)
        d.line([(cx - off, cy - off), (cx + off, cy + off)], fill=(252, 252, 254, 255), width=34)
        d.line([(cx + off, cy - off), (cx - off, cy + off)], fill=(252, 252, 254, 255), width=34)

    return img.resize((OUT, OUT), Image.Resampling.LANCZOS)


def save_parser_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    triple_dark, triple_meta = generate_triple_rack_box_png(theme="dark")
    triple_green, _ = generate_triple_rack_box_png(theme="green")
    triple_light, _ = generate_triple_rack_box_png(theme="light")

    double_dark, double_meta = generate_double_rack_box_png(theme="dark")
    double_green, _ = generate_double_rack_box_png(theme="green")
    double_light, _ = generate_double_rack_box_png(theme="light")

    song_dark, song_meta = generate_rack_box_png(960, 148, theme="dark", dividers=0)
    song_green, _ = generate_rack_box_png(960, 148, theme="green", dividers=0)
    song_light, _ = generate_rack_box_png(960, 148, theme="light", dividers=0)

    well_dark = generate_button_well_png(light_theme=False)
    up_dark, up_meta = generate_keycap_png(pressed=False, light_theme=False)
    down_dark, down_meta = generate_keycap_png(pressed=True, light_theme=False)
    well_light = generate_button_well_png(light_theme=True)
    up_light, _ = generate_keycap_png(pressed=False, light_theme=True)
    down_light, _ = generate_keycap_png(pressed=True, light_theme=True)

    play_ico = generate_icon_png("play")
    stop_ico = generate_icon_png("stop")

    smile_img = generate_guitar_smile_png()
    badge_new = generate_status_badge_smile_png("new")
    badge_dup = generate_status_badge_smile_png("dup")
    badge_err = generate_status_badge_smile_png("err")

    def to_b64(img):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    out_path = os.path.join(OUTPUT_DIR, "parser_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""HD-текстуры стоек парсеров, триггер-пэдов и смайлов."""\n\n')
        f.write(f"TRIPLE_META = {repr(triple_meta)}\n")
        f.write(f"DOUBLE_META = {repr(double_meta)}\n")
        f.write(f"SONG_META = {repr(song_meta)}\n")
        f.write(f"PAD_SIZE = {well_dark.size}\n")
        f.write(f"PAD_UP_META = {repr(up_meta)}\n")
        f.write(f"PAD_DOWN_META = {repr(down_meta)}\n\n")
        f.write(f'TRIPLE_DARK_B64 = "{to_b64(triple_dark)}"\n')
        f.write(f'TRIPLE_GREEN_B64 = "{to_b64(triple_green)}"\n')
        f.write(f'TRIPLE_LIGHT_B64 = "{to_b64(triple_light)}"\n\n')
        f.write(f'DOUBLE_DARK_B64 = "{to_b64(double_dark)}"\n')
        f.write(f'DOUBLE_GREEN_B64 = "{to_b64(double_green)}"\n')
        f.write(f'DOUBLE_LIGHT_B64 = "{to_b64(double_light)}"\n\n')
        f.write(f'SONG_DARK_B64 = "{to_b64(song_dark)}"\n')
        f.write(f'SONG_GREEN_B64 = "{to_b64(song_green)}"\n')
        f.write(f'SONG_LIGHT_B64 = "{to_b64(song_light)}"\n\n')
        f.write(f'WELL_DARK_B64 = "{to_b64(well_dark)}"\n')
        f.write(f'KEY_UP_DARK_B64 = "{to_b64(up_dark)}"\n')
        f.write(f'KEY_DOWN_DARK_B64 = "{to_b64(down_dark)}"\n\n')
        f.write(f'WELL_LIGHT_B64 = "{to_b64(well_light)}"\n')
        f.write(f'KEY_UP_LIGHT_B64 = "{to_b64(up_light)}"\n')
        f.write(f'KEY_DOWN_LIGHT_B64 = "{to_b64(down_light)}"\n\n')
        f.write(f'PLAY_ICON_B64 = "{to_b64(play_ico)}"\n')
        f.write(f'STOP_ICON_B64 = "{to_b64(stop_ico)}"\n\n')
        f.write(f'SMILE_ICON_B64 = "{to_b64(smile_img)}"\n')
        f.write(f'BADGE_NEW_B64 = "{to_b64(badge_new)}"\n')
        f.write(f'BADGE_DUP_B64 = "{to_b64(badge_dup)}"\n')
        f.write(f'BADGE_ERR_B64 = "{to_b64(badge_err)}"\n')

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import parser_assets\n")

    print(f"[OK] Сгенерированы объединённые ассеты парсеров: {out_path}")


if __name__ == "__main__":
    save_parser_assets()