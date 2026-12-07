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


def _draw_screw(draw, sx, sy, r=9, light_theme=False):
    """Рисует аккуратный студийный винт под крест."""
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
    half = max(3, r // 2)
    draw.line([(sx - half, sy), (sx + half, sy)], fill=slot_col, width=2)
    draw.line([(sx, sy - half), (sx, sy + half)], fill=slot_col, width=2)


def generate_promo_panel_png(theme="dark"):
    """Генерирует ровную студийную рэковую панель 960x680 для экрана промокода."""
    W, H = 960, 680
    light_theme = theme == "light"
    green_theme = theme == "green"
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    pad = 8
    x1, y1 = pad, pad
    x2, y2 = W - pad, H - pad
    radius = 32

    # 1. Шлифованная металлическая плита
    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    p_draw = ImageDraw.Draw(plate)
    for y in range(y1, y2 + 1):
        t = (y - y1) / max(1, (y2 - y1))
        if light_theme:
            v = int(228 - 32 * t)
            col = (v, v + 2, v + 4, 252)
        else:
            if t < 0.08:
                v = int(78 - 24 * (t / 0.08))
            elif t < 0.92:
                v = int(54 - 22 * ((t - 0.08) / 0.84))
            else:
                v = int(32 - 10 * ((t - 0.92) / 0.08))
            col = (v, v + 2, v + 4, 252)
        p_draw.line([(x1, y), (x2, y)], fill=col)

    plate = _add_brushed_metal_grain(plate, x1, y1, x2, y2, strength=4)
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=255)
    canvas.paste(plate, (0, 0), mask)

    # 2. Двойная внешняя фаска
    bevel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bv_draw = ImageDraw.Draw(bevel)
    bv_draw.rounded_rectangle(
        [x1, y1, x2, y2],
        radius=radius,
        outline=(255, 255, 255, 195 if light_theme else 90),
        width=2,
    )
    bv_draw.rounded_rectangle(
        [x1 + 2, y1 + 2, x2 - 2, y2 - 2],
        radius=radius - 2,
        outline=(0, 0, 0, 60 if light_theme else 175),
        width=2,
    )
    canvas.paste(Image.alpha_composite(canvas, bevel), (0, 0), mask)

    # 3. Утопленная центральная ниша без сдвинутой двойной фаски
    bay_x1, bay_y1 = x1 + 42, y1 + 20
    bay_x2, bay_y2 = x2 - 42, y2 - 20
    bay_r = 22

    draw = ImageDraw.Draw(canvas)

    bay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    b_draw = ImageDraw.Draw(bay)
    if light_theme:
        bay_fill = (232, 236, 238, 255)
        shadow_alpha = 110
    elif green_theme:
        bay_fill = (18, 24, 22, 248)
        shadow_alpha = 225
    else:
        bay_fill = (14, 16, 20, 255)
        shadow_alpha = 240

    b_draw.rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=bay_fill)
    bay_sh = Image.new("RGBA", (W, H), (0, 0, 0, shadow_alpha))
    ImageDraw.Draw(bay_sh).rounded_rectangle(
        [bay_x1 + 4, bay_y1 + 8, bay_x2 - 2, bay_y2 + 6], radius=bay_r, fill=(0, 0, 0, 0)
    )
    bay.alpha_composite(bay_sh.filter(ImageFilter.GaussianBlur(radius=7)))

    bay_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(bay_mask).rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=255)
    canvas.paste(bay, (0, 0), bay_mask)

    # 4. Четыре винта строго по центру боковых стоек
    screw_r = 9
    for sx, sy in [
        (x1 + 21, y1 + 28),
        (x2 - 21, y1 + 28),
        (x1 + 21, y2 - 28),
        (x2 - 21, y2 - 28),
    ]:
        _draw_screw(draw, sx, sy, r=screw_r, light_theme=light_theme)

    return canvas


def generate_promo_rim_overlay_png(theme="dark"):
    """Генерирует идеально сглаженную окантовку внутренней ниши (4x SSAA -> 960x680)."""
    W, H = 960, 680
    SS = 4
    SW, SH = W * SS, H * SS

    pad = 8
    bay_x1 = (pad + 42) * SS
    bay_y1 = (pad + 20) * SS
    bay_x2 = (W - pad - 42) * SS
    bay_y2 = (H - pad - 20) * SS
    bay_r = 22 * SS

    if theme == "light":
        col = (20, 148, 76, 175)
        glow_col = (20, 148, 76, 45)
    elif theme == "dark":
        col = (255, 134, 12, 165)
        glow_col = (255, 134, 12, 42)
    else:
        col = (46, 235, 102, 165)
        glow_col = (46, 235, 102, 42)

    layer = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))

    # Мягкое неоновое свечение
    glow = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle(
        [bay_x1, bay_y1, bay_x2, bay_y2],
        radius=bay_r,
        outline=glow_col,
        width=6 * SS,
    )
    glow = glow.filter(ImageFilter.GaussianBlur(radius=3 * SS))
    layer.alpha_composite(glow)

    # Чёткая гладкая линия строго по периметру ниши
    ImageDraw.Draw(layer).rounded_rectangle(
        [bay_x1, bay_y1, bay_x2, bay_y2],
        radius=bay_r,
        outline=col,
        width=int(2.2 * SS),
    )

    return layer.resize((W, H), Image.Resampling.LANCZOS)


def generate_promo_input_well_png(theme="dark"):
    """Генерирует утопленную шахту ввода 860x108 в стиле StudioSearchBar из ChordsScreen."""
    W, H = 860, 108
    light_theme = theme == "light"
    green_theme = theme == "green"
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [0, 0, W - 1, H - 1],
        radius=20,
        fill=(185, 192, 198, 255) if light_theme else (44, 48, 54, 255),
        outline=(255, 255, 255, 190) if light_theme else (92, 98, 108, 140),
        width=2,
    )

    ix1, iy1, ix2, iy2 = 4, 4, W - 5, H - 5
    ir = 17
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
        [ix1 + 3, iy1 + 7, ix2 - 2, iy2 + 6], radius=ir, fill=(0, 0, 0, 0)
    )
    well.alpha_composite(well_sh.filter(ImageFilter.GaussianBlur(radius=6)))

    w_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(w_mask).rounded_rectangle([ix1, iy1, ix2, iy2], radius=ir, fill=255)
    canvas.paste(well, (0, 0), w_mask)

    return canvas


def save_promo_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    dark_img = generate_promo_panel_png(theme="dark")
    green_img = generate_promo_panel_png(theme="green")
    light_img = generate_promo_panel_png(theme="light")

    rim_dark = generate_promo_rim_overlay_png(theme="dark")
    rim_green = generate_promo_rim_overlay_png(theme="green")
    rim_light = generate_promo_rim_overlay_png(theme="light")

    in_dark = generate_promo_input_well_png(theme="dark")
    in_green = generate_promo_input_well_png(theme="green")
    in_light = generate_promo_input_well_png(theme="light")

    def to_b64(img):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    out_path = os.path.join(OUTPUT_DIR, "promo_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""HD-текстуры студийной панели, окантовки и поля ввода промокода."""\n\n')
        f.write(f'PANEL_DARK_B64 = "{to_b64(dark_img)}"\n')
        f.write(f'PANEL_GREEN_B64 = "{to_b64(green_img)}"\n')
        f.write(f'PANEL_LIGHT_B64 = "{to_b64(light_img)}"\n\n')
        f.write(f'RIM_DARK_B64 = "{to_b64(rim_dark)}"\n')
        f.write(f'RIM_GREEN_B64 = "{to_b64(rim_green)}"\n')
        f.write(f'RIM_LIGHT_B64 = "{to_b64(rim_light)}"\n\n')
        f.write(f'INPUT_DARK_B64 = "{to_b64(in_dark)}"\n')
        f.write(f'INPUT_GREEN_B64 = "{to_b64(in_green)}"\n')
        f.write(f'INPUT_LIGHT_B64 = "{to_b64(in_light)}"\n')

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import promo_assets\n")

    print(f"[OK] Сгенерированы сглаженные ассеты промокода: {out_path}")


if __name__ == "__main__":
    save_promo_assets()
