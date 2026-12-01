# icon_utils/logo_icon_generator.py
import io
import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

ICON_OUT_PATH = os.path.join(BASE_DIR, "android_res", "drawable", "icon.png")

try:
    from data import load_asset_as_bytes
    HAS_ASSETS = True
except ImportError:
    HAS_ASSETS = False

    def load_asset_as_bytes(name):
        return None


def _add_brushed_metal_grain(img, strength=5):
    """Горизонтальная шлифовка алюминия."""
    w, h = img.size
    rng = random.Random(512)
    grain = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(grain)
    for y in range(h):
        delta = rng.randint(-strength, strength)
        if delta > 0:
            g_draw.line([(0, y), (w - 1, y)], fill=(255, 255, 255, delta))
        elif delta < 0:
            g_draw.line([(0, y), (w - 1, y)], fill=(0, 0, 0, -delta))
    return Image.alpha_composite(img, grain)


def _stylize_metal_from_mask(mask, mode="chrome"):
    """Окрашивает маску в объёмный шлифованный металл (хром, тёмный титан или неоновый изумруд) с фаской."""
    W, H = mask.size
    metal = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    m_draw = ImageDraw.Draw(metal)

    for y in range(H):
        t = y / max(1, H - 1)
        if mode == "emerald":
            k = abs(t - 0.46) * 1.8
            r = int(52 - 22 * k)
            g = int(250 - 65 * k)
            b = int(134 - 44 * k)
            col = (r, g, b, 255)
        elif mode == "dark_titanium":
            v = int(96 - 48 * t)
            col = (v, v + 4, v + 6, 255)
        else:
            if t < 0.34:
                v = int(254 - 34 * (t / 0.34))
            elif t < 0.54:
                v = int(220 - 84 * ((t - 0.34) / 0.20))
            elif t < 0.78:
                v = int(136 + 68 * ((t - 0.54) / 0.24))
            else:
                v = int(204 - 42 * ((t - 0.78) / 0.22))
            col = (v, v + 2, v + 5, 255)
        m_draw.line([(0, y), (W - 1, y)], fill=col)

    metal = _add_brushed_metal_grain(metal, strength=5)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.paste(metal, (0, 0), mask)

    shifted_down = Image.new("L", (W, H), 0)
    shifted_down.paste(mask, (0, 9))
    top_rim = ImageChops.subtract(mask, shifted_down)

    rim_layer = Image.new("RGBA", (W, H), (255, 255, 255, 225))
    rim_comp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rim_comp.paste(rim_layer, (0, 0), top_rim)
    return Image.alpha_composite(out, rim_comp)


def _load_green_theme_background(S):
    """Загружает фирменный зелёный фон из background_jpg с обрезкой в квадрат и виньеткой."""
    bg = None
    if HAS_ASSETS:
        for name in ("background_jpg", "background", "bg", "BACKGROUND_JPG"):
            try:
                raw = load_asset_as_bytes(name)
                if raw:
                    src = Image.open(io.BytesIO(raw)).convert("RGBA")
                    sw, sh = src.size
                    side = min(sw, sh)
                    left = (sw - side) // 2
                    top = (sh - side) // 2
                    bg = src.crop((left, top, left + side, top + side)).resize((S, S), Image.LANCZOS)
                    bg = ImageEnhance.Contrast(bg).enhance(1.12)
                    bg = ImageEnhance.Color(bg).enhance(1.15)
                    break
            except Exception:
                pass

    if bg is None:
        bg = Image.new("RGBA", (S, S), (10, 46, 30, 255))
        draw = ImageDraw.Draw(bg)
        for y in range(S):
            t = y / max(1, S - 1)
            r = int(12 + 18 * (1 - abs(t - 0.45)))
            g = int(52 + 48 * (1 - abs(t - 0.45)))
            b = int(34 + 30 * (1 - abs(t - 0.45)))
            draw.line([(0, y), (S, y)], fill=(r, g, b, 255))
        bg = _add_brushed_metal_grain(bg, strength=6)

    vig = Image.new("L", (S, S), 0)
    vd = ImageDraw.Draw(vig)
    cx, cy = S // 2, S // 2
    for step in range(40, 0, -1):
        rad = int(S * 0.36 + (S * 0.38) * (step / 40.0))
        alpha = int(175 * (step / 40.0) ** 1.6)
        vd.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=alpha)
    vig_layer = Image.new("RGBA", (S, S), (3, 12, 8, 255))
    bg.paste(vig_layer, (0, 0), vig)
    return bg


def _draw_phillips_screw(draw, sx, sy, r):
    """Рисует студийный винт под крест."""
    draw.ellipse([sx - r - 6, sy - r - 6, sx + r + 6, sy + r + 6], fill=(6, 12, 10, 235))
    draw.ellipse(
        [sx - r, sy - r, sx + r, sy + r],
        fill=(112, 122, 128, 255),
        outline=(195, 206, 212, 195),
        width=4,
    )
    half = int(r * 0.54)
    draw.line([(sx - half, sy), (sx + half, sy)], fill=(20, 26, 28, 245), width=7)
    draw.line([(sx, sy - half), (sx, sy + half)], fill=(20, 26, 28, 245), width=7)


def _draw_detailed_guitar_mask(S, cx, cy, scale=0.82):
    """Рисует детализированную маску акустической гитары без перекрытий."""
    W, T = 255, 0
    g = Image.new("L", (S, S), 0)
    gd = ImageDraw.Draw(g)

    def sc(v):
        return int(round(v * scale))

    gd.ellipse([cx - sc(245), cy + sc(20), cx + sc(245), cy + sc(455)], fill=W)
    gd.ellipse([cx - sc(188), cy - sc(178), cx + sc(188), cy + sc(168)], fill=W)
    gd.rectangle([cx - sc(165), cy - sc(20), cx + sc(165), cy + sc(195)], fill=W)
    gd.ellipse([cx - sc(315), cy - sc(46), cx - sc(148), cy + sc(122)], fill=T)
    gd.ellipse([cx + sc(148), cy - sc(46), cx + sc(315), cy + sc(122)], fill=T)

    gd.rectangle([cx - sc(34), cy - sc(510), cx + sc(34), cy - sc(150)], fill=W)
    gd.rounded_rectangle([cx - sc(56), cy - sc(640), cx + sc(56), cy - sc(492)], radius=sc(22), fill=W)
    for peg_y in (cy - sc(606), cy - sc(562), cy - sc(518)):
        gd.rounded_rectangle([cx - sc(90), peg_y - sc(10), cx - sc(50), peg_y + sc(10)], radius=sc(7), fill=W)
        gd.rounded_rectangle([cx + sc(50), peg_y - sc(10), cx + sc(90), peg_y + sc(10)], radius=sc(7), fill=W)

    gd.ellipse([cx - sc(76), cy - sc(68), cx + sc(76), cy + sc(76)], fill=T)
    gd.ellipse([cx - sc(54), cy - sc(46), cx + sc(54), cy + sc(54)], fill=W)
    gd.ellipse([cx - sc(38), cy - sc(30), cx + sc(38), cy + sc(38)], fill=T)
    gd.rounded_rectangle([cx - sc(112), cy + sc(248), cx + sc(112), cy + sc(292)], radius=sc(14), fill=T)

    for sx_off in (-16, -5, 5, 16):
        gd.line([(cx + sc(sx_off), cy - sc(495)), (cx + sc(sx_off), cy - sc(82))], fill=T, width=3)

    return g.rotate(-36, resample=Image.BICUBIC, center=(cx, cy))


def _draw_compact_gf_masks(S, center_x, center_y, cw=128, ch=166):
    """Рисует компактную 3D-монограмму GF рядом с гитарой (не перекрывая её)."""
    g_mask = Image.new("L", (S, S), 0)
    f_mask = Image.new("L", (S, S), 0)
    dg = ImageDraw.Draw(g_mask)
    df = ImageDraw.Draw(f_mask)

    W = 255
    stroke = int(cw * 0.25)
    c = int(stroke * 0.72)
    gap = int(cw * 0.20)

    total_w = cw * 2 + gap
    gx0 = center_x - total_w // 2
    gx1 = gx0 + cw
    gy0 = center_y - ch // 2
    gy1 = gy0 + ch
    g_mid = gy0 + ch // 2

    dg.polygon([(gx0 + c, gy0), (gx1 - c, gy0), (gx1, gy0 + c), (gx1, gy0 + stroke), (gx0 + stroke, gy0 + stroke), (gx0 + c, gy0)], fill=W)
    dg.polygon([(gx0, gy0 + c), (gx0 + stroke, gy0 + stroke), (gx0 + stroke, gy1 - stroke), (gx0, gy1 - c)], fill=W)
    dg.polygon([(gx0 + c, gy1), (gx0 + stroke, gy1 - stroke), (gx1 - stroke, gy1 - stroke), (gx1 - c, gy1)], fill=W)
    dg.polygon([(gx1 - stroke, g_mid), (gx1, g_mid), (gx1, gy1 - c), (gx1 - c, gy1), (gx1 - stroke, gy1 - stroke)], fill=W)
    dg.polygon([(gx0 + int(cw * 0.44), g_mid - stroke // 2), (gx1, g_mid - stroke // 2), (gx1, g_mid + stroke // 2), (gx0 + int(cw * 0.44), g_mid + stroke // 2)], fill=W)

    fx0 = gx1 + gap
    fx1 = fx0 + cw
    fy0 = gy0
    fy1 = gy1
    f_mid = g_mid

    df.polygon([(fx0, fy0), (fx0 + stroke, fy0), (fx0 + stroke, fy1), (fx0, fy1)], fill=W)
    df.polygon([(fx0 + stroke, fy0), (fx1, fy0), (fx1 - c // 2, fy0 + stroke), (fx0 + stroke, fy0 + stroke)], fill=W)
    df.polygon([(fx0 + stroke, f_mid - stroke // 2), (fx1 - c, f_mid - stroke // 2), (fx1 - c, f_mid + stroke // 2), (fx0 + stroke, f_mid + stroke // 2)], fill=W)

    return g_mask, f_mask


def _load_bold_font(px_size):
    """Загружает жирный шрифт для круговых надписей."""
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/seguisb.ttf",
        "C:/Windows/Fonts/calibrib.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, px_size)
            except Exception:
                pass
    return ImageFont.load_default()


def _draw_curved_ring_text(
    canvas,
    text,
    cx,
    cy,
    ring_r,
    font_px=82,
    arc="bottom",
    start_deg=144.0,
    end_deg=36.0,
    fill_rgba=(242, 252, 246, 255),
):
    """Рисует объёмную надпись по нижней или верхней дуге кольца слева направо."""
    font = _load_bold_font(font_px)
    n = len(text)
    step_deg = (end_deg - start_deg) / max(1, n - 1)

    for idx, ch in enumerate(text):
        if ch == " ":
            continue

        ang_deg = start_deg + idx * step_deg
        ang_rad = math.radians(ang_deg)

        px = cx + ring_r * math.cos(ang_rad)
        py = cy + ring_r * math.sin(ang_rad)

        # Для нижней дуги низ букв смотрит наружу (90 - ang_deg),
        # для верхней дуги верх букв смотрит наружу (-90 - ang_deg)
        rot_deg = (90.0 - ang_deg) if arc == "bottom" else (-90.0 - ang_deg)

        tile_s = int(font_px * 1.9)
        tile = Image.new("RGBA", (tile_s, tile_s), (0, 0, 0, 0))
        td = ImageDraw.Draw(tile)

        if ch == "•":
            r_dot = max(10, int(font_px * 0.17))
            dc = tile_s // 2
            td.ellipse([dc - r_dot + 2, dc - r_dot + 3, dc + r_dot + 2, dc + r_dot + 3], fill=(6, 12, 10, 235))
            td.ellipse([dc - r_dot, dc - r_dot, dc + r_dot, dc + r_dot], fill=(72, 252, 146, 255))
        else:
            bbox = td.textbbox((0, 0), ch, font=font)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
            tx = (tile_s - tw) // 2 - bbox[0]
            ty = (tile_s - th) // 2 - bbox[1]
            td.text((tx + 4, ty + 5), ch, font=font, fill=(6, 12, 10, 235))
            td.text((tx, ty), ch, font=font, fill=fill_rgba)
        rot_tile = tile.rotate(rot_deg, resample=Image.BICUBIC, expand=False)
        canvas.alpha_composite(rot_tile, (int(px - tile_s // 2), int(py - tile_s // 2)))


def generate_app_logo_icon(size=512, out_path=ICON_OUT_PATH):
    """Генерирует фирменную иконку 512x512 с гитарой, PLAY • TUNE • FEEL сверху и GUITARFANS снизу."""
    SS = 4
    S = size * SS  # 2048x2048
    cx, cy = S // 2, S // 2

    # 1. Фирменный зелёный фон из background_jpg со скруглённой маской
    bg = _load_green_theme_background(S)
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    outer_pad = 36
    outer_r = 430
    outer_mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(outer_mask).rounded_rectangle(
        [outer_pad, outer_pad, S - outer_pad, S - outer_pad], radius=outer_r, fill=255
    )
    canvas.paste(bg, (0, 0), outer_mask)

    # 2. Внешний студийный металлический обод корпуса
    bezel_mask = Image.new("L", (S, S), 0)
    bd = ImageDraw.Draw(bezel_mask)
    bd.rounded_rectangle([outer_pad, outer_pad, S - outer_pad, S - outer_pad], radius=outer_r, fill=255)
    inner_pad = 124
    inner_r = 360
    bd.rounded_rectangle([inner_pad, inner_pad, S - inner_pad, S - inner_pad], radius=inner_r, fill=0)

    bezel_metal = _stylize_metal_from_mask(bezel_mask, mode="dark_titanium")
    canvas = Image.alpha_composite(canvas, bezel_metal)

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [outer_pad + 4, outer_pad + 4, S - outer_pad - 4, S - outer_pad - 4],
        radius=outer_r - 4,
        outline=(210, 245, 225, 130),
        width=6,
    )
    draw.rounded_rectangle(
        [inner_pad - 4, inner_pad - 4, S - inner_pad + 4, S - inner_pad + 4],
        radius=inner_r + 4,
        outline=(56, 245, 132, 210),
        width=8,
    )

    # 4 аппаратных винта по углам внешней рамы
    screw_offset = 182
    for sx, sy in [
        (screw_offset, screw_offset),
        (S - screw_offset, screw_offset),
        (screw_offset, S - screw_offset),
        (S - screw_offset, S - screw_offset),
    ]:
        _draw_phillips_screw(draw, sx, sy, r=28)

    # 3. ТОЛСТОЕ МЕТАЛЛИЧЕСКОЕ КОЛЬЦО-МЕДАЛЬОН В ЦЕНТРЕ
    r_ring_out = 740
    r_ring_in = 576
    r_ring_mid = (r_ring_out + r_ring_in) // 2
    ring_mask = Image.new("L", (S, S), 0)
    rm_draw = ImageDraw.Draw(ring_mask)
    rm_draw.ellipse([cx - r_ring_out, cy - r_ring_out, cx + r_ring_out, cy + r_ring_out], fill=255)
    rm_draw.ellipse([cx - r_ring_in, cy - r_ring_in, cx + r_ring_in, cy + r_ring_in], fill=0)

    ring_shadow = ring_mask.filter(ImageFilter.GaussianBlur(radius=22))
    canvas.paste(Image.new("RGBA", (S, S), (2, 10, 6, 210)), (0, 14), ring_shadow)
    ring_metal = _stylize_metal_from_mask(ring_mask, mode="dark_titanium")
    canvas = Image.alpha_composite(canvas, ring_metal)

    draw = ImageDraw.Draw(canvas)
    draw.ellipse(
        [cx - r_ring_out, cy - r_ring_out, cx + r_ring_out, cy + r_ring_out],
        outline=(56, 245, 132, 225),
        width=9,
    )
    draw.ellipse(
        [cx - r_ring_in, cy - r_ring_in, cx + r_ring_in, cy + r_ring_in],
        outline=(56, 245, 132, 225),
        width=9,
    )

    # Две симметричные неоновые заклёпки-разделители по бокам кольца (слева 180° и справа 0°)
    for deg in (180.0, 0.0):
        ang = math.radians(deg)
        mx = cx + r_ring_mid * math.cos(ang)
        my = cy + r_ring_mid * math.sin(ang)
        draw.ellipse([mx - 18, my - 18, mx + 18, my + 18], fill=(6, 14, 10, 235))
        draw.ellipse([mx - 13, my - 13, mx + 13, my + 13], fill=(68, 250, 142, 245))

    # 4. ВЕРХНИЙ СЛОГАН «PLAY • TUNE • FEEL» ПО ВЕРХНЕЙ ДУГЕ СЛЕВА НАПРАВО (-154° .. -26°)
    _draw_curved_ring_text(
        canvas,
        "PLAY • TUNE • FEEL",
        cx,
        cy,
        r_ring_mid,
        font_px=70,
        arc="top",
        start_deg=-154.0,
        end_deg=-26.0,
        fill_rgba=(215, 252, 230, 255),
    )

    # 5. НИЖНЯЯ НАДПИСЬ «GUITARFANS» ПО НИЖНЕЙ ДУГЕ СЛЕВА НАПРАВО (144° .. 36°)
    _draw_curved_ring_text(
        canvas,
        "GUITARFANS",
        cx,
        cy,
        r_ring_mid + 2,
        font_px=86,
        arc="bottom",
        start_deg=144.0,
        end_deg=36.0,
        fill_rgba=(242, 252, 246, 255),
    )

    # 6. ЧИСТАЯ 3D-МЕТАЛЛИЧЕСКАЯ ГИТАРА В ЦЕНТРЕ (без перекрытия буквами)
    guitar_mask = _draw_detailed_guitar_mask(S, cx - 56, cy - 34, scale=0.80)
    g_shadow = guitar_mask.filter(ImageFilter.GaussianBlur(radius=22))
    canvas.paste(Image.new("RGBA", (S, S), (2, 10, 6, 220)), (16, 24), g_shadow)
    guitar_metal = _stylize_metal_from_mask(guitar_mask, mode="chrome")
    canvas = Image.alpha_composite(canvas, guitar_metal)

    # 7. КОМПАКТНАЯ 3D-МОНОГРАММА «GF» СПРАВА ОТ ДЕКИ ГИТАРЫ (не перекрывает гитару)
    g_let_mask, f_let_mask = _draw_compact_gf_masks(S, cx + 235, cy + 165, cw=118, ch=154)
    gf_combined = ImageChops.lighter(g_let_mask, f_let_mask)
    gf_halo = gf_combined.filter(ImageFilter.GaussianBlur(radius=18))
    canvas.paste(Image.new("RGBA", (S, S), (46, 245, 128, 165)), (0, 0), gf_halo)

    for depth in range(18, 0, -2):
        ext_layer = Image.new("RGBA", (S, S), (6, 16, 12, 245))
        shifted = Image.new("L", (S, S), 0)
        shifted.paste(gf_combined, (int(depth * 0.45), depth))
        tmp = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        tmp.paste(ext_layer, (0, 0), shifted)
        canvas = Image.alpha_composite(canvas, tmp)

    canvas = Image.alpha_composite(canvas, _stylize_metal_from_mask(g_let_mask, mode="chrome"))
    canvas = Image.alpha_composite(canvas, _stylize_metal_from_mask(f_let_mask, mode="emerald"))

    # 8. Финальный ресайз 2048x2048 -> 512x512 с Lanczos-сглаживанием и сохранение
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    final_icon = canvas.resize((size, size), Image.LANCZOS)
    final_icon.save(out_path, format="PNG")
    print(f"[OK] Сгенерирована фирменная иконка приложения ({size}x{size}): {out_path}")
    return out_path


if __name__ == "__main__":
    generate_app_logo_icon(size=512)