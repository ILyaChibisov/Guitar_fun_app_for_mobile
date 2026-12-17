# profile_utils/profile_generator.py
import base64
import io
import os
import random
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "profile")


def _add_brushed_metal_grain(img, x1, y1, x2, y2, strength=4):
    """Горизонтальная шлифовка алюминия."""
    rng = random.Random(604)
    grain = Image.new("RGBA", img.size, (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(grain)
    for y in range(y1, y2 + 1):
        delta = rng.randint(-strength, strength)
        if delta > 0:
            g_draw.line([(x1, y), (x2, y)], fill=(255, 255, 255, delta))
        elif delta < 0:
            g_draw.line([(x1, y), (x2, y)], fill=(0, 0, 0, -delta))
    return Image.alpha_composite(img, grain)


def generate_profile_panel_png(theme="dark", width=960, height=1360):
    """Генерирует HD-текстуру консоли профиля 960x1360 без вшитых винтов и рамок."""
    W, H = width, height
    light_theme = theme == "light"
    green_theme = theme == "green"
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    pad = 8
    x1, y1 = pad, pad
    x2, y2 = W - pad, H - pad
    radius = 32

    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    p_draw = ImageDraw.Draw(plate)
    for y in range(y1, y2 + 1):
        t = (y - y1) / max(1, (y2 - y1))
        if light_theme:
            v = int(234 - 30 * t)
            col = (v, v + 2, v + 5, 254)
        else:
            if t < 0.05:
                v = int(78 - 22 * (t / 0.05))
            elif t < 0.95:
                v = int(56 - 22 * ((t - 0.05) / 0.90))
            else:
                v = int(34 - 10 * ((t - 0.95) / 0.05))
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
        width=2,
    )
    bv_draw.rounded_rectangle(
        [x1 + 2, y1 + 2, x2 - 2, y2 - 2],
        radius=radius - 2,
        outline=(0, 0, 0, 55 if light_theme else 175),
        width=2,
    )
    canvas.paste(Image.alpha_composite(canvas, bevel), (0, 0), mask)

    # Единая боковая стойка 54px (x1 + 46 = 54)
    nx1, ny1 = x1 + 46, y1 + 26
    nx2, ny2 = x2 - 46, y2 - 26
    nr = 22

    niche = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    n_draw = ImageDraw.Draw(niche)
    if light_theme:
        niche_fill = (228, 233, 237, 255)
        sh_alpha = 95
    elif green_theme:
        niche_fill = (20, 25, 27, 255)
        sh_alpha = 220
    else:
        niche_fill = (15, 18, 22, 255)
        sh_alpha = 235

    n_draw.rounded_rectangle([nx1, ny1, nx2, ny2], radius=nr, fill=niche_fill)
    n_sh = Image.new("RGBA", (W, H), (0, 0, 0, sh_alpha))
    ImageDraw.Draw(n_sh).rounded_rectangle(
        [nx1 + 4, ny1 + 8, nx2 - 2, ny2 + 6], radius=nr, fill=(0, 0, 0, 0)
    )
    niche.alpha_composite(n_sh.filter(ImageFilter.GaussianBlur(radius=7)))

    n_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(n_mask).rounded_rectangle([nx1, ny1, nx2, ny2], radius=nr, fill=255)
    canvas.paste(niche, (0, 0), n_mask)

    return canvas


def save_profile_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    def to_b64(img):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    panel_dark = generate_profile_panel_png(theme="dark", width=960, height=1360)
    panel_green = generate_profile_panel_png(theme="green", width=960, height=1360)
    panel_light = generate_profile_panel_png(theme="light", width=960, height=1360)

    out_path = os.path.join(OUTPUT_DIR, "profile_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""HD-текстуры рэковой панели профиля (960x1360) для коммита и сборки."""\n\n')
        f.write(f'PANEL_DARK_B64 = "{to_b64(panel_dark)}"\n')
        f.write(f'PANEL_GREEN_B64 = "{to_b64(panel_green)}"\n')
        f.write(f'PANEL_LIGHT_B64 = "{to_b64(panel_light)}"\n')

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import profile_assets\n")

    print(f"[OK] Сгенерированы текстуры панели профиля: {out_path}")


if __name__ == "__main__":
    save_profile_assets()
