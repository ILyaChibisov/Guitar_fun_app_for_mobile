# promo_utils/promo_generator.py
import base64
import io
import os
import random
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "promo")


def _add_brushed_metal_grain(img, x1, y1, x2, y2, strength=4):
    """Горизонтальная шлифовка алюминия."""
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


def generate_promo_panel_png(theme="dark"):
    """Генерирует 4x SSAA студийную рэковую панель 960x520 (стойка 54px, без вшитых винтов и рамок)."""
    OUT_W, OUT_H = 960, 520
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS

    light_theme = theme == "light"
    green_theme = theme == "green"
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    pad = 6 * SS
    x1, y1 = pad, pad
    x2, y2 = W - pad, H - pad
    radius = 32 * SS

    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    p_draw = ImageDraw.Draw(plate)
    for y in range(y1, y2 + 1):
        t = (y - y1) / max(1, (y2 - y1))
        if light_theme:
            v = int(234 - 32 * t)
            col = (v, v + 2, v + 5, 254)
        else:
            if t < 0.08:
                v = int(78 - 24 * (t / 0.08))
            elif t < 0.92:
                v = int(54 - 22 * ((t - 0.08) / 0.84))
            else:
                v = int(32 - 10 * ((t - 0.92) / 0.08))
            col = (v, v + 2, v + 4, 254)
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
        outline=(255, 255, 255, 200 if light_theme else 85),
        width=2 * SS,
    )
    bv_draw.rounded_rectangle(
        [x1 + 2 * SS, y1 + 2 * SS, x2 - 2 * SS, y2 - 2 * SS],
        radius=radius - 2 * SS,
        outline=(0, 0, 0, 55 if light_theme else 175),
        width=2 * SS,
    )
    canvas.paste(Image.alpha_composite(canvas, bevel), (0, 0), mask)

    # Единая боковая стойка 54px (x1 + 48 = 54), вертикальные поля по 26px
    bay_x1, bay_y1 = x1 + 48 * SS, y1 + 20 * SS
    bay_x2, bay_y2 = x2 - 48 * SS, y2 - 20 * SS
    bay_r = 22 * SS

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [bay_x1 - 2 * SS, bay_y1 - 2 * SS, bay_x2 + 2 * SS, bay_y2 + 2 * SS],
        radius=bay_r + 2 * SS,
        outline=(255, 255, 255, 165 if light_theme else 48),
        width=2 * SS,
    )

    bay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    b_draw = ImageDraw.Draw(bay)
    if light_theme:
        bay_fill = (226, 231, 236, 255)
        shadow_alpha = 105
    elif green_theme:
        bay_fill = (20, 25, 27, 255)
        shadow_alpha = 220
    else:
        bay_fill = (15, 18, 22, 255)
        shadow_alpha = 235

    b_draw.rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=bay_fill)
    bay_sh = Image.new("RGBA", (W, H), (0, 0, 0, shadow_alpha))
    ImageDraw.Draw(bay_sh).rounded_rectangle(
        [bay_x1 + 4 * SS, bay_y1 + 8 * SS, bay_x2 - 2 * SS, bay_y2 + 6 * SS],
        radius=bay_r,
        fill=(0, 0, 0, 0),
    )
    bay.alpha_composite(bay_sh.filter(ImageFilter.GaussianBlur(radius=7 * SS)))
    ImageDraw.Draw(bay).rounded_rectangle(
        [bay_x1, bay_y1, bay_x2, bay_y2],
        radius=bay_r,
        outline=(115, 122, 128, 220) if light_theme else (6, 8, 10, 240),
        width=2 * SS,
    )

    bay_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(bay_mask).rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=255)
    canvas.paste(bay, (0, 0), bay_mask)

    return canvas.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS)


def generate_promo_input_well_png(theme="dark"):
    """Генерирует 4x SSAA утопленную шахту ввода 860x108."""
    OUT_W, OUT_H = 860, 108
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS

    light_theme = theme == "light"
    green_theme = theme == "green"
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [0, 0, W - 1, H - 1],
        radius=20 * SS,
        fill=(185, 192, 198, 255) if light_theme else (44, 48, 54, 255),
        outline=(255, 255, 255, 190) if light_theme else (92, 98, 108, 140),
        width=2 * SS,
    )

    ix1, iy1, ix2, iy2 = 4 * SS, 4 * SS, W - 5 * SS, H - 5 * SS
    ir = 17 * SS
    well = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    w_draw = ImageDraw.Draw(well)
    if light_theme:
        well_fill = (218, 224, 226, 255)
        sh_alpha = 115
    elif green_theme:
        well_fill = (10, 15, 13, 255)
        sh_alpha = 245
    else:
        well_fill = (9, 11, 14, 255)
        sh_alpha = 245

    w_draw.rounded_rectangle([ix1, iy1, ix2, iy2], radius=ir, fill=well_fill)

    well_sh = Image.new("RGBA", (W, H), (0, 0, 0, sh_alpha))
    ImageDraw.Draw(well_sh).rounded_rectangle(
        [ix1 + 3 * SS, iy1 + 7 * SS, ix2 - 2 * SS, iy2 + 6 * SS],
        radius=ir,
        fill=(0, 0, 0, 0),
    )
    well.alpha_composite(well_sh.filter(ImageFilter.GaussianBlur(radius=6 * SS)))

    w_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(w_mask).rounded_rectangle([ix1, iy1, ix2, iy2], radius=ir, fill=255)
    canvas.paste(well, (0, 0), w_mask)

    return canvas.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS)


def save_promo_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    dark_img = generate_promo_panel_png(theme="dark")
    green_img = generate_promo_panel_png(theme="green")
    light_img = generate_promo_panel_png(theme="light")

    in_dark = generate_promo_input_well_png(theme="dark")
    in_green = generate_promo_input_well_png(theme="green")
    in_light = generate_promo_input_well_png(theme="light")

    def to_b64(img):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    out_path = os.path.join(OUTPUT_DIR, "promo_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""HD-текстуры студийной панели и поля ввода промокода."""\n\n')
        f.write('PANEL_RATIO = "960x520_v2"\n')
        f.write(f'PANEL_DARK_B64 = "{to_b64(dark_img)}"\n')
        f.write(f'PANEL_GREEN_B64 = "{to_b64(green_img)}"\n')
        f.write(f'PANEL_LIGHT_B64 = "{to_b64(light_img)}"\n\n')
        f.write(f'INPUT_DARK_B64 = "{to_b64(in_dark)}"\n')
        f.write(f'INPUT_GREEN_B64 = "{to_b64(in_green)}"\n')
        f.write(f'INPUT_LIGHT_B64 = "{to_b64(in_light)}"\n')

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import promo_assets\n")

    print(f"[OK] Сгенерированы 4x SSAA ассеты промокода: {out_path}")


if __name__ == "__main__":
    save_promo_assets()
