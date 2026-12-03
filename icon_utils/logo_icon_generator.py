# icon_utils/logo_icon_generator.py
import io
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter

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
    """Окрашивает маску в объёмный шлифованный металл (хром или неоновый изумруд) с фаской."""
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
    shifted_down.paste(mask, (0, 10))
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
                    bg = src.crop((left, top, left + side, top + side)).resize(
                        (S, S), Image.Resampling.LANCZOS
                    )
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


def _draw_detailed_guitar_mask(S, cx, cy, scale=1.52, angle=-45):
    """Рисует крупную диагональную маску акустической гитары по центру иконки."""
    W, T = 255, 0
    g = Image.new("L", (S, S), 0)
    gd = ImageDraw.Draw(g)

    def sc(v):
        return int(round(v * scale))

    oy = cy + sc(95)

    gd.ellipse([cx - sc(245), oy + sc(20), cx + sc(245), oy + sc(455)], fill=W)
    gd.ellipse([cx - sc(188), oy - sc(178), cx + sc(188), oy + sc(168)], fill=W)
    gd.rectangle([cx - sc(165), oy - sc(20), cx + sc(165), oy + sc(195)], fill=W)
    gd.ellipse([cx - sc(315), oy - sc(46), cx - sc(148), oy + sc(122)], fill=T)
    gd.ellipse([cx + sc(148), oy - sc(46), cx + sc(315), oy + sc(122)], fill=T)

    gd.rectangle([cx - sc(34), oy - sc(510), cx + sc(34), oy - sc(150)], fill=W)
    gd.rounded_rectangle(
        [cx - sc(56), oy - sc(640), cx + sc(56), oy - sc(492)], radius=sc(22), fill=W
    )
    for peg_y in (oy - sc(606), oy - sc(562), oy - sc(518)):
        gd.rounded_rectangle(
            [cx - sc(90), peg_y - sc(10), cx - sc(50), peg_y + sc(10)], radius=sc(7), fill=W
        )
        gd.rounded_rectangle(
            [cx + sc(50), peg_y - sc(10), cx + sc(90), peg_y + sc(10)], radius=sc(7), fill=W
        )

    gd.ellipse([cx - sc(76), oy - sc(68), cx + sc(76), oy + sc(76)], fill=T)
    gd.ellipse([cx - sc(54), oy - sc(46), cx + sc(54), oy + sc(54)], fill=W)
    gd.ellipse([cx - sc(38), oy - sc(30), cx + sc(38), oy + sc(38)], fill=T)
    gd.rounded_rectangle(
        [cx - sc(112), oy + sc(248), cx + sc(112), oy + sc(292)], radius=sc(14), fill=T
    )

    for sx_off in (-16, -5, 5, 16):
        gd.line([(cx + sc(sx_off), oy - sc(495)), (cx + sc(sx_off), oy - sc(82))], fill=T, width=5)

    return g.rotate(angle, resample=Image.BICUBIC, center=(cx, cy))


def _draw_diagonal_word_mask(S, text, center_x, center_y, cw=152, ch=240, gap=22, angle=45):
    """Рисует крупную геометрическую 3D-надпись в фирменном стиле со скосами по диагонали."""
    mask = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(mask)
    W = 255
    stroke = int(cw * 0.28)
    c = int(stroke * 0.72)

    n = len(text)
    total_w = n * cw + (n - 1) * gap
    start_x = center_x - total_w // 2
    y0 = center_y - ch // 2
    y1 = center_y + ch // 2
    mid = center_y

    for i, ch_sym in enumerate(text):
        x0 = start_x + i * (cw + gap)
        x1 = x0 + cw
        xm = (x0 + x1) // 2

        if ch_sym == "G":
            d.polygon(
                [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y0 + stroke),
                 (x0 + stroke, y0 + stroke), (x0 + c, y0)], fill=W)
            d.polygon(
                [(x0, y0 + c), (x0 + stroke, y0 + stroke), (x0 + stroke, y1 - stroke),
                 (x0, y1 - c)], fill=W)
            d.polygon(
                [(x0 + c, y1), (x0 + stroke, y1 - stroke), (x1 - stroke, y1 - stroke),
                 (x1 - c, y1)], fill=W)
            d.polygon(
                [(x1 - stroke, mid), (x1, mid), (x1, y1 - c), (x1 - c, y1),
                 (x1 - stroke, y1 - stroke)], fill=W)
            d.polygon(
                [(x0 + int(cw * 0.44), mid - stroke // 2), (x1, mid - stroke // 2),
                 (x1, mid + stroke // 2), (x0 + int(cw * 0.44), mid + stroke // 2)], fill=W)
        elif ch_sym == "U":
            d.polygon(
                [(x0, y0), (x0 + stroke, y0), (x0 + stroke, y1 - stroke),
                 (x0, y1 - c)], fill=W)
            d.polygon(
                [(x1 - stroke, y0), (x1, y0), (x1, y1 - c),
                 (x1 - stroke, y1 - stroke)], fill=W)
            d.polygon(
                [(x0 + c, y1), (x0 + stroke, y1 - stroke), (x1 - stroke, y1 - stroke),
                 (x1 - c, y1)], fill=W)
        elif ch_sym == "I":
            d.rectangle([xm - stroke // 2, y0, xm + stroke // 2, y1], fill=W)
        elif ch_sym == "T":
            d.polygon(
                [(x0, y0), (x1, y0), (x1 - c // 2, y0 + stroke), (x0 + c // 2, y0 + stroke)],
                fill=W)
            d.rectangle([xm - stroke // 2, y0 + stroke, xm + stroke // 2, y1], fill=W)
        elif ch_sym == "A":
            d.polygon(
                [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1), (x1 - stroke, y1),
                 (x1 - stroke, y0 + stroke), (x0 + stroke, y0 + stroke), (x0 + stroke, y1),
                 (x0, y1), (x0, y0 + c)], fill=W)
            d.rectangle([x0 + stroke, mid - stroke // 2, x1 - stroke, mid + stroke // 2], fill=W)
        elif ch_sym == "R":
            d.rectangle([x0, y0, x0 + stroke, y1], fill=W)
            d.polygon(
                [(x0 + stroke, y0), (x1 - c, y0), (x1, y0 + c), (x1, mid - c), (x1 - c, mid),
                 (x0 + stroke, mid), (x0 + stroke, mid - stroke), (x1 - stroke, mid - stroke),
                 (x1 - stroke, y0 + stroke), (x0 + stroke, y0 + stroke)], fill=W)
            d.polygon(
                [(xm - stroke // 3, mid), (xm + int(stroke * 0.8), mid), (x1, y1),
                 (x1 - int(stroke * 1.15), y1)], fill=W)
        elif ch_sym == "F":
            d.rectangle([x0, y0, x0 + stroke, y1], fill=W)
            d.polygon(
                [(x0 + stroke, y0), (x1, y0), (x1 - c // 2, y0 + stroke),
                 (x0 + stroke, y0 + stroke)], fill=W)
            d.polygon(
                [(x0 + stroke, mid - stroke // 2), (x1 - c, mid - stroke // 2),
                 (x1 - c, mid + stroke // 2), (x0 + stroke, mid + stroke // 2)], fill=W)
        elif ch_sym == "N":
            d.rectangle([x0, y0, x0 + stroke, y1], fill=W)
            d.rectangle([x1 - stroke, y0, x1, y1], fill=W)
            d.polygon(
                [(x0, y0), (x0 + int(stroke * 1.05), y0), (x1, y1),
                 (x1 - int(stroke * 1.05), y1)], fill=W)
        elif ch_sym == "S":
            d.polygon(
                [(x0 + c, y0), (x1, y0), (x1 - c // 2, y0 + stroke),
                 (x0 + stroke, y0 + stroke), (x0 + stroke, mid - stroke // 2),
                 (x1 - c, mid - stroke // 2), (x1, mid + c // 2), (x1, y1 - c),
                 (x1 - c, y1), (x0, y1), (x0 + c // 2, y1 - stroke),
                 (x1 - stroke, y1 - stroke), (x1 - stroke, mid + stroke // 2),
                 (x0 + c, mid + stroke // 2), (x0, mid - c // 2), (x0, y0 + c)], fill=W)

    return mask.rotate(angle, resample=Image.BICUBIC, center=(center_x, center_y))


def _render_3d_metal_layer(canvas, mask, mode="chrome", extrude_depth=22, halo_color=None):
    """Накладывает 3D-экструзию, тень и шлифованную металлическую поверхность."""
    S = canvas.size[0]
    if halo_color:
        halo = mask.filter(ImageFilter.GaussianBlur(radius=24))
        canvas.paste(Image.new("RGBA", (S, S), halo_color), (0, 0), halo)

    shadow = mask.filter(ImageFilter.GaussianBlur(radius=22))
    canvas.paste(Image.new("RGBA", (S, S), (2, 10, 6, 225)), (14, 22), shadow)

    for depth in range(extrude_depth, 0, -2):
        ext_layer = Image.new("RGBA", (S, S), (6, 16, 12, 240))
        shifted = Image.new("L", (S, S), 0)
        shifted.paste(mask, (int(depth * 0.45), depth))
        tmp = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        tmp.paste(ext_layer, (0, 0), shifted)
        canvas = Image.alpha_composite(canvas, tmp)

    metal = _stylize_metal_from_mask(mask, mode=mode)
    return Image.alpha_composite(canvas, metal)


def generate_app_logo_icon(size=512, out_path=ICON_OUT_PATH):
    """Генерирует иконку 512x512: гитара по диагонали, сверху левее крупно GUITAR, снизу правее FANS."""
    SS = 4
    S = size * SS  # 2048x2048
    cx, cy = S // 2, S // 2

    # 1. Фирменный зелёный фон из background_jpg со скруглённой маской
    bg = _load_green_theme_background(S)
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    outer_pad = 32
    outer_r = 435
    outer_mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(outer_mask).rounded_rectangle(
        [outer_pad, outer_pad, S - outer_pad, S - outer_pad], radius=outer_r, fill=255
    )
    canvas.paste(bg, (0, 0), outer_mask)

    # 2. ТОЛСТАЯ МЕТАЛЛИЧЕСКАЯ РАМКА В ЦВЕТ ГИТАРЫ (CHROME)
    bezel_mask = Image.new("L", (S, S), 0)
    bd = ImageDraw.Draw(bezel_mask)
    bd.rounded_rectangle(
        [outer_pad, outer_pad, S - outer_pad, S - outer_pad], radius=outer_r, fill=255
    )
    inner_pad = 168
    inner_r = 325
    bd.rounded_rectangle(
        [inner_pad, inner_pad, S - inner_pad, S - inner_pad], radius=inner_r, fill=0
    )

    bezel_shadow = bezel_mask.filter(ImageFilter.GaussianBlur(radius=26))
    canvas.paste(Image.new("RGBA", (S, S), (2, 10, 6, 215)), (0, 14), bezel_shadow)

    bezel_metal = _stylize_metal_from_mask(bezel_mask, mode="chrome")
    canvas = Image.alpha_composite(canvas, bezel_metal)

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [outer_pad + 3, outer_pad + 3, S - outer_pad - 3, S - outer_pad - 3],
        radius=outer_r - 3,
        outline=(255, 255, 255, 190),
        width=6,
    )
    draw.rounded_rectangle(
        [inner_pad - 3, inner_pad - 3, S - inner_pad + 3, S - inner_pad + 3],
        radius=inner_r + 3,
        outline=(20, 35, 28, 180),
        width=8,
    )
    draw.rounded_rectangle(
        [inner_pad - 9, inner_pad - 9, S - inner_pad + 9, S - inner_pad + 9],
        radius=inner_r + 9,
        outline=(255, 255, 255, 165),
        width=5,
    )

    # 3. КРУПНАЯ НАДПИСЬ «GUITAR» ВЫШЕ И ЛЕВЕЕ ГИТАРЫ (БЕЗ КАСАНИЯ)
    guitar_word_mask = _draw_diagonal_word_mask(
        S, "GUITAR", center_x=cx - 335, center_y=cy - 385, cw=152, ch=240, gap=22, angle=45
    )
    canvas = _render_3d_metal_layer(
        canvas, guitar_word_mask, mode="chrome", extrude_depth=22, halo_color=(210, 255, 230, 80)
    )

    # 4. КРУПНАЯ НАДПИСЬ «FANS» НИЖЕ И ПРАВЕЕ ГИТАРЫ (БЕЗ КАСАНИЯ)
    fans_word_mask = _draw_diagonal_word_mask(
        S, "FANS", center_x=cx + 380, center_y=cy + 375, cw=176, ch=275, gap=26, angle=45
    )
    canvas = _render_3d_metal_layer(
        canvas, fans_word_mask, mode="emerald", extrude_depth=24, halo_color=(46, 245, 128, 160)
    )

    # 5. КРУПНАЯ ДИАГОНАЛЬНАЯ ГИТАРА ПО ЦЕНТРУ
    guitar_mask = _draw_detailed_guitar_mask(S, cx, cy, scale=1.52, angle=-45)
    g_shadow = guitar_mask.filter(ImageFilter.GaussianBlur(radius=30))
    canvas.paste(Image.new("RGBA", (S, S), (2, 10, 6, 245)), (18, 28), g_shadow)
    guitar_metal = _stylize_metal_from_mask(guitar_mask, mode="chrome")
    canvas = Image.alpha_composite(canvas, guitar_metal)

    # 6. Финальный ресайз 2048x2048 -> 512x512 с Lanczos-сглаживанием и сохранение
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    final_icon = canvas.resize((size, size), Image.Resampling.LANCZOS)
    final_icon.save(out_path, format="PNG")
    print(f"[OK] Сгенерирована фирменная иконка приложения ({size}x{size}): {out_path}")
    return out_path


if __name__ == "__main__":
    generate_app_logo_icon(size=512)