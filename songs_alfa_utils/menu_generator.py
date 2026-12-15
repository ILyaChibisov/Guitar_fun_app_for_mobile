# songs_alfa_utils/menu_generator.py
import base64
import io
import os
from PIL import Image, ImageDraw, ImageFilter

from metronome_utils.button_generator import (
    generate_button_well_png,
    generate_keycap_png,
)
from metronome_utils.fader_generator import _add_brushed_metal_grain, _build_metal_plate

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "songs_alfa")


def generate_songs_header_png(theme="dark"):
    """Генерирует 4x SSAA симметричную двухъярусную рэковую консоль 960x206 (стойка 54px, без вшитых винтов)."""
    OUT_W, OUT_H = 960, 206
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS

    light_theme = (theme == "light")
    green_theme = (theme == "green")

    pad = 6 * SS
    x1, y1 = pad, pad
    x2, y2 = W - pad, H - pad
    radius = 30 * SS

    canvas = _build_metal_plate(W, H, x1, y1, x2, y2, radius, light_theme=light_theme, SS=SS)
    draw = ImageDraw.Draw(canvas)

    # Единая ширина стоек 54px (x = 54..906), как в карточках песен, метрономе, тюнере и аккордах
    bx1 = x1 + 48 * SS
    bx2 = x2 - 48 * SS
    bay_r = 16 * SS

    if light_theme:
        top_fill = (182, 188, 194, 255)
        bot_fill = (224, 230, 232, 255)
        shadow_alpha = 105
    elif green_theme:
        top_fill = (20, 25, 27, 255)
        bot_fill = (20, 25, 27, 255)
        shadow_alpha = 220
    else:
        top_fill = (15, 17, 21, 255)
        bot_fill = (15, 17, 21, 255)
        shadow_alpha = 235

    bays = [
        (bx1, 22 * SS, bx2, 96 * SS, top_fill),
        (bx1, 110 * SS, bx2, 184 * SS, bot_fill),
    ]

    for rx1, ry1, rx2, ry2, bay_fill in bays:
        draw.rounded_rectangle(
            [rx1 - 2 * SS, ry1 - 2 * SS, rx2 + 2 * SS, ry2 + 2 * SS],
            radius=bay_r + 2 * SS,
            outline=(255, 255, 255, 175 if light_theme else 52),
            width=2 * SS,
        )

        bay = Image.new("RGBA", (W, H), bay_fill)
        bay_sh = Image.new("RGBA", (W, H), (0, 0, 0, shadow_alpha))
        ImageDraw.Draw(bay_sh).rounded_rectangle(
            [rx1 + 3 * SS, ry1 + 5 * SS, rx2 - 2 * SS, ry2 + 4 * SS],
            radius=bay_r,
            fill=(0, 0, 0, 0),
        )
        bay.alpha_composite(bay_sh.filter(ImageFilter.GaussianBlur(radius=5 * SS)))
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


def save_songs_alfa_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    header_dark = generate_songs_header_png(theme="dark")
    header_green = generate_songs_header_png(theme="green")
    header_light = generate_songs_header_png(theme="light")

    well_dark = generate_button_well_png(light_theme=False)
    up_dark, up_meta = generate_keycap_png(pressed=False, light_theme=False)
    down_dark, down_meta = generate_keycap_png(pressed=True, light_theme=False)

    well_green = generate_button_well_png(theme="green")
    up_green, _ = generate_keycap_png(pressed=False, theme="green")
    down_green, _ = generate_keycap_png(pressed=True, theme="green")

    well_light = generate_button_well_png(light_theme=True)
    up_light, _ = generate_keycap_png(pressed=False, light_theme=True)
    down_light, _ = generate_keycap_png(pressed=True, light_theme=True)

    def to_b64(img):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    out_path = os.path.join(OUTPUT_DIR, "menu_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""HD-текстуры объединенного блока алфавита и поиска экрана песен."""\n\n')
        f.write(f"HEADER_SIZE = {header_dark.size}\n")
        f.write(f"BUTTON_SIZE = {well_dark.size}\n")
        f.write(f"UP_META = {repr(up_meta)}\n")
        f.write(f"DOWN_META = {repr(down_meta)}\n\n")
        f.write(f'HEADER_DARK_B64 = "{to_b64(header_dark)}"\n')
        f.write(f'HEADER_GREEN_B64 = "{to_b64(header_green)}"\n')
        f.write(f'HEADER_LIGHT_B64 = "{to_b64(header_light)}"\n\n')
        f.write(f'WELL_DARK_B64 = "{to_b64(well_dark)}"\n')
        f.write(f'KEY_UP_DARK_B64 = "{to_b64(up_dark)}"\n')
        f.write(f'KEY_DOWN_DARK_B64 = "{to_b64(down_dark)}"\n\n')
        f.write(f'WELL_GREEN_B64 = "{to_b64(well_green)}"\n')
        f.write(f'KEY_UP_GREEN_B64 = "{to_b64(up_green)}"\n')
        f.write(f'KEY_DOWN_GREEN_B64 = "{to_b64(down_green)}"\n\n')
        f.write(f'WELL_LIGHT_B64 = "{to_b64(well_light)}"\n')
        f.write(f'KEY_UP_LIGHT_B64 = "{to_b64(up_light)}"\n')
        f.write(f'KEY_DOWN_LIGHT_B64 = "{to_b64(down_light)}"\n')

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    if not os.path.exists(init_path):
        with open(init_path, "w", encoding="utf-8") as f:
            f.write("from . import menu_assets\n")

    pkg_init = os.path.join(os.path.dirname(os.path.abspath(__file__)), "__init__.py")
    if not os.path.exists(pkg_init):
        with open(pkg_init, "w", encoding="utf-8") as f:
            f.write("")

    print(f"[OK] Сгенерированы 4x SSAA ассеты меню songs_alfa: {out_path}")


if __name__ == "__main__":
    save_songs_alfa_assets()
