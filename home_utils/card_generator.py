# home_utils/card_generator.py
import base64
import io
import os
import random
from PIL import Image, ImageChops, ImageDraw, ImageFilter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "home")


def _add_brushed_metal_grain(img, x1, y1, x2, y2, strength=4, step=1):
    """Деликатная горизонтальная шлифовка металла."""
    rng = random.Random(42)
    grain = Image.new("RGBA", img.size, (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(grain)
    for y in range(y1, y2 + 1, step):
        delta = rng.randint(-strength, strength)
        if delta > 0:
            g_draw.line([(x1, y), (x2, y + step - 1)], fill=(255, 255, 255, delta), width=step)
        elif delta < 0:
            g_draw.line([(x1, y), (x2, y + step - 1)], fill=(0, 0, 0, -delta), width=step)
    return Image.alpha_composite(img, grain)


def _draw_phillips_screw(draw, sx, sy, screw_r=8, theme_mode="dark", k=1):
    """Рисует гладкий аппаратный винт под крест с масштабированием k."""
    is_light = theme_mode == "light"
    is_green = theme_mode == "green"

    rim_col = (110, 116, 122, 225) if is_light else ((18, 22, 26, 240) if is_green else (8, 10, 12, 245))
    body_col = (182, 192, 198, 255) if is_light else ((112, 122, 130, 255) if is_green else (88, 94, 102, 255))
    hi_col = (248, 250, 252, 215) if is_light else ((195, 206, 214, 190) if is_green else (150, 158, 168, 165))
    slot_col = (64, 72, 78, 240) if is_light else ((26, 30, 34, 245) if is_green else (22, 25, 28, 245))

    r_out = screw_r + 2 * k
    draw.ellipse([sx - r_out, sy - r_out, sx + r_out, sy + r_out], fill=rim_col)
    draw.ellipse(
        [sx - screw_r, sy - screw_r, sx + screw_r, sy + screw_r],
        fill=body_col,
        outline=hi_col,
        width=max(1, int(1.2 * k)),
    )
    half = max(3, int(screw_r * 0.52))
    slot_w = max(2, int(2 * k))
    draw.line([(sx - half, sy), (sx + half, sy)], fill=slot_col, width=slot_w)
    draw.line([(sx, sy - half), (sx, sy + half)], fill=slot_col, width=slot_w)


def generate_home_rack_frame_png(theme_mode="dark", ss=4):
    """
    Генерирует HD-текстуру студийной рэковой рамки со сглаживанием 4x SSAA:
    - theme_mode='dark': тёмный графитовый металл
    - theme_mode='light': светлый матовый алюминий
    - theme_mode='green': благородный тёмно-стальной шлифованный металлик
    """
    W0, H0 = 360, 440
    W, H = W0 * ss, H0 * ss
    k = ss

    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    x1, y1 = 2 * k, 2 * k
    x2, y2 = W - 2 * k, H - 2 * k
    radius = 38 * k

    is_light = theme_mode == "light"
    is_green = theme_mode == "green"

    # 1. Металлическая плита корпуса (Faceplate)
    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    p_draw = ImageDraw.Draw(plate)
    for y in range(y1, y2 + 1):
        t = (y - y1) / max(1, (y2 - y1))
        if is_light:
            v = int(230 - 34 * t)
            col = (v, v + 2, v + 4, 255)
        elif is_green:
            # Благородный тёмно-стальной металлик (gunmetal) с мягким переливом
            if t < 0.08:
                p = t / 0.08
                v = int(134 - 22 * p)
            elif t < 0.52:
                p = (t - 0.08) / 0.44
                v = int(112 - 28 * p)
            elif t < 0.92:
                p = (t - 0.52) / 0.40
                v = int(84 - 22 * p)
            else:
                p = (t - 0.92) / 0.08
                v = int(62 + 12 * p)
            col = (v, v + 4, v + 8, 255)
        else:
            if t < 0.08:
                p = t / 0.08
                v = int(80 - 26 * p)
            elif t < 0.92:
                p = (t - 0.08) / 0.84
                v = int(54 - 24 * p)
            else:
                p = (t - 0.92) / 0.08
                v = int(30 - 10 * p)
            col = (v, v + 2, v + 5, 255)
        p_draw.line([(x1, y), (x2, y)], fill=col)

    plate = _add_brushed_metal_grain(plate, x1, y1, x2, y2, strength=4, step=k)

    outer_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(outer_mask).rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=255)
    canvas.paste(plate, (0, 0), outer_mask)

    # 2. Внешняя двойная фаска металлической плиты
    bevel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bv_draw = ImageDraw.Draw(bevel)
    bv_draw.rounded_rectangle(
        [x1, y1, x2, y2],
        radius=radius,
        outline=(255, 255, 255, 215 if is_light else (140 if is_green else 90)),
        width=max(2, int(2 * k)),
    )
    bv_draw.rounded_rectangle(
        [x1 + 2 * k, y1 + 2 * k, x2 - 2 * k, y2 - 2 * k],
        radius=radius - 2 * k,
        outline=(0, 0, 0, 60 if is_light else (145 if is_green else 175)),
        width=max(2, int(2 * k)),
    )
    canvas = Image.alpha_composite(canvas, bevel)
    r_ch, g_ch, b_ch, a_ch = canvas.split()
    canvas = Image.merge("RGBA", (r_ch, g_ch, b_ch, ImageChops.multiply(a_ch, outer_mask)))

    # 3. Утопленная центральная ниша с широкими боковыми полями под винты
    side_ear_w = 34 * k
    top_bot_h = 16 * k
    bay_x1, bay_y1 = x1 + side_ear_w, y1 + top_bot_h
    bay_x2, bay_y2 = x2 - side_ear_w, y2 - top_bot_h
    bay_r = 24 * k

    draw = ImageDraw.Draw(canvas)
    # Светлый блик по нижней и боковой кромке выреза
    draw.rounded_rectangle(
        [bay_x1 - 3 * k, bay_y1 - 2 * k, bay_x2 + 3 * k, bay_y2 + 3 * k],
        radius=bay_r + 3 * k,
        outline=(255, 255, 255, 195 if is_light else (95 if is_green else 52)),
        width=max(2, int(2 * k)),
    )
    # Тёмная внутренняя фаска выреза
    draw.rounded_rectangle(
        [bay_x1 - 2 * k, bay_y1 - 2 * k, bay_x2 + 2 * k, bay_y2 + 2 * k],
        radius=bay_r + 2 * k,
        outline=(115, 122, 128, 220) if is_light else ((18, 22, 26, 240) if is_green else (8, 10, 13, 245)),
        width=max(3, int(2.6 * k)),
    )

    # Вырезаем прозрачное окно под цветную карточку
    cut_mask = Image.new("L", (W, H), 255)
    ImageDraw.Draw(cut_mask).rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=0)
    r_ch, g_ch, b_ch, a_ch = canvas.split()
    a_ch = ImageChops.multiply(a_ch, cut_mask)
    canvas = Image.merge("RGBA", (r_ch, g_ch, b_ch, a_ch))

    # Мягкая внутренняя тень по периметру ниши поверх цветной заливки
    inner_sh = Image.new("RGBA", (W, H), (0, 0, 0, 105 if is_light else (155 if is_green else 185)))
    ImageDraw.Draw(inner_sh).rounded_rectangle(
        [bay_x1 + 4 * k, bay_y1 + 7 * k, bay_x2 - 3 * k, bay_y2 - 2 * k],
        radius=bay_r,
        fill=(0, 0, 0, 0),
    )
    inner_sh = inner_sh.filter(ImageFilter.GaussianBlur(radius=6 * k))

    bay_only_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(bay_only_mask).rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=255)
    sh_clipped = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh_clipped.paste(inner_sh, (0, 0), bay_only_mask)
    canvas = Image.alpha_composite(canvas, sh_clipped)

    # 4. Четыре аппаратных винта под крест
    draw = ImageDraw.Draw(canvas)
    screw_x_offset = x1 + side_ear_w // 2 + 1 * k
    screw_y_offset = y1 + 28 * k
    screw_positions = [
        (screw_x_offset, screw_y_offset),
        (W - screw_x_offset, screw_y_offset),
        (screw_x_offset, H - screw_y_offset),
        (W - screw_x_offset, H - screw_y_offset),
    ]
    for sx, sy in screw_positions:
        _draw_phillips_screw(draw, sx, sy, screw_r=8 * k, theme_mode=theme_mode, k=k)

    # Финальное сглаживание 4x -> 1x (LANCZOS)
    final_img = canvas.resize((W0, H0), Image.Resampling.LANCZOS)

    meta = {
        "bay_box_norm": [
            round((bay_x1 / k) / W0, 4),
            round(1.0 - (bay_y2 / k) / H0, 4),
            round(((bay_x2 - bay_x1) / k) / W0, 4),
            round(((bay_y2 - bay_y1) / k) / H0, 4),
        ],
        "bay_radius_norm": round((bay_r / k) / H0, 4),
    }
    return final_img, meta


def save_home_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    frame_dark, frame_meta = generate_home_rack_frame_png(theme_mode="dark", ss=4)
    frame_light, _ = generate_home_rack_frame_png(theme_mode="light", ss=4)
    frame_green, _ = generate_home_rack_frame_png(theme_mode="green", ss=4)

    def to_b64(img):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    out_path = os.path.join(OUTPUT_DIR, "home_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""HD-текстуры студийных рэковых рамок с винтами для главного экрана."""\n\n')
        f.write(f"FRAME_SIZE = {frame_dark.size}\n")
        f.write(f"FRAME_META = {repr(frame_meta)}\n\n")
        f.write(f'FRAME_DARK_B64 = "{to_b64(frame_dark)}"\n')
        f.write(f'FRAME_LIGHT_B64 = "{to_b64(frame_light)}"\n')
        f.write(f'FRAME_GREEN_B64 = "{to_b64(frame_green)}"\n')

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import home_assets, logo_assets\n")

    print(f"[OK] Сгенерированы сглаженные рэковые рамки (4x SSAA): {out_path}")


if __name__ == "__main__":
    save_home_assets()
