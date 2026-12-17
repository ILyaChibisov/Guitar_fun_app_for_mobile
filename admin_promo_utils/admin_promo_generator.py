# admin_promo_utils/admin_promo_generator.py
import base64
import io
import os
from PIL import Image, ImageDraw, ImageFilter

from metronome_utils.fader_generator import _build_metal_plate

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "admin_promo")


def _generate_rack_unit_png(OUT_W, OUT_H, theme="dark", pad_y=16, radius=30, bay_r=20):
    """Генерирует 4x SSAA металлическую рэковую стойку со стойками 54px (1-в-1 как в аккордах)."""
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS

    light_theme = theme == "light"
    green_theme = theme == "green"

    pad = 6 * SS
    x1, y1 = pad, pad
    x2, y2 = W - pad, H - pad

    canvas = _build_metal_plate(W, H, x1, y1, x2, y2, radius * SS, light_theme=light_theme, SS=SS)
    draw = ImageDraw.Draw(canvas)

    bay_x1 = x1 + 48 * SS
    bay_x2 = x2 - 48 * SS
    bay_y1 = y1 + pad_y * SS
    bay_y2 = y2 - pad_y * SS
    br = bay_r * SS

    draw.rounded_rectangle(
        [bay_x1 - 2 * SS, bay_y1 - 2 * SS, bay_x2 + 2 * SS, bay_y2 + 2 * SS],
        radius=br + 2 * SS,
        outline=(255, 255, 255, 180 if light_theme else 55),
        width=2 * SS,
    )

    if light_theme:
        bay_fill = (224, 230, 232, 255)
        shadow_alpha = 105
    elif green_theme:
        bay_fill = (20, 25, 27, 255)
        shadow_alpha = 220
    else:
        bay_fill = (15, 17, 21, 255)
        shadow_alpha = 235

    bay = Image.new("RGBA", (W, H), bay_fill)
    bay_sh = Image.new("RGBA", (W, H), (0, 0, 0, shadow_alpha))
    ImageDraw.Draw(bay_sh).rounded_rectangle(
        [bay_x1 + 4 * SS, bay_y1 + 6 * SS, bay_x2 - 4 * SS, bay_y2 + 5 * SS],
        radius=br,
        fill=(0, 0, 0, 0),
    )
    bay.alpha_composite(bay_sh.filter(ImageFilter.GaussianBlur(radius=6 * SS)))
    ImageDraw.Draw(bay).rounded_rectangle(
        [bay_x1, bay_y1, bay_x2, bay_y2],
        radius=br,
        outline=(115, 122, 128, 220) if light_theme else (6, 8, 10, 240),
        width=2 * SS,
    )

    bay_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(bay_mask).rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=br, fill=255)
    canvas.paste(bay, (0, 0), bay_mask)

    meta = {
        "bay_box_norm": [
            round((bay_x1 / SS) / OUT_W, 4),
            round(1.0 - (bay_y2 / SS) / OUT_H, 4),
            round(((bay_x2 - bay_x1) / SS) / OUT_W, 4),
            round(((bay_y2 - bay_y1) / SS) / OUT_H, 4),
        ],
        "bay_radius_norm": round((br / SS) / OUT_H, 4),
    }
    return canvas.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS), meta


def generate_input_well_png(theme="dark"):
    """Генерирует 4x SSAA утопленную шахту ввода 860x88."""
    OUT_W, OUT_H = 860, 88
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS

    light_theme = theme == "light"
    green_theme = theme == "green"
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [0, 0, W - 1, H - 1],
        radius=18 * SS,
        fill=(185, 192, 198, 255) if light_theme else (44, 48, 54, 255),
        outline=(255, 255, 255, 190) if light_theme else (92, 98, 108, 140),
        width=2 * SS,
    )

    ix1, iy1, ix2, iy2 = 4 * SS, 4 * SS, W - 5 * SS, H - 5 * SS
    ir = 15 * SS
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
        [ix1 + 3 * SS, iy1 + 6 * SS, ix2 - 2 * SS, iy2 + 5 * SS],
        radius=ir,
        fill=(0, 0, 0, 0),
    )
    well.alpha_composite(well_sh.filter(ImageFilter.GaussianBlur(radius=5 * SS)))

    w_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(w_mask).rounded_rectangle([ix1, iy1, ix2, iy2], radius=ir, fill=255)
    canvas.paste(well, (0, 0), w_mask)

    return canvas.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS)


def save_admin_promo_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # 1. Верхняя панель счётчика (960x120)
    hdr_dark, hdr_meta = _generate_rack_unit_png(960, 120, theme="dark", pad_y=14, radius=28, bay_r=18)
    hdr_green, _ = _generate_rack_unit_png(960, 120, theme="green", pad_y=14, radius=28, bay_r=18)
    hdr_light, _ = _generate_rack_unit_png(960, 120, theme="light", pad_y=14, radius=28, bay_r=18)

    # 2. Консоль создания промокода (960x560)
    crt_dark, crt_meta = _generate_rack_unit_png(960, 560, theme="dark", pad_y=18, radius=32, bay_r=22)
    crt_green, _ = _generate_rack_unit_png(960, 560, theme="green", pad_y=18, radius=32, bay_r=22)
    crt_light, _ = _generate_rack_unit_png(960, 560, theme="light", pad_y=18, radius=32, bay_r=22)

    # 3. Карточка промокода (960x220)
    card_dark, card_meta = _generate_rack_unit_png(960, 220, theme="dark", pad_y=14, radius=28, bay_r=20)
    card_green, _ = _generate_rack_unit_png(960, 220, theme="green", pad_y=14, radius=28, bay_r=20)
    card_light, _ = _generate_rack_unit_png(960, 220, theme="light", pad_y=14, radius=28, bay_r=20)

    # 4. Шахта поля ввода (860x88)
    in_dark = generate_input_well_png("dark")
    in_green = generate_input_well_png("green")
    in_light = generate_input_well_png("light")

    def to_b64(img):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    out_path = os.path.join(OUTPUT_DIR, "admin_promo_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""HD-текстуры рэковых панелей управления промокодами (4x SSAA)."""\n\n')
        f.write('ASSETS_VERSION = "v2_rack"\n')
        f.write(f"HEADER_META = {repr(hdr_meta)}\n")
        f.write(f"CREATE_META = {repr(crt_meta)}\n")
        f.write(f"CARD_META = {repr(card_meta)}\n\n")

        f.write(f'HEADER_DARK_B64 = "{to_b64(hdr_dark)}"\n')
        f.write(f'HEADER_GREEN_B64 = "{to_b64(hdr_green)}"\n')
        f.write(f'HEADER_LIGHT_B64 = "{to_b64(hdr_light)}"\n\n')

        f.write(f'CREATE_DARK_B64 = "{to_b64(crt_dark)}"\n')
        f.write(f'CREATE_GREEN_B64 = "{to_b64(crt_green)}"\n')
        f.write(f'CREATE_LIGHT_B64 = "{to_b64(crt_light)}"\n\n')

        f.write(f'CARD_DARK_B64 = "{to_b64(card_dark)}"\n')
        f.write(f'CARD_GREEN_B64 = "{to_b64(card_green)}"\n')
        f.write(f'CARD_LIGHT_B64 = "{to_b64(card_light)}"\n\n')

        f.write(f'INPUT_DARK_B64 = "{to_b64(in_dark)}"\n')
        f.write(f'INPUT_GREEN_B64 = "{to_b64(in_green)}"\n')
        f.write(f'INPUT_LIGHT_B64 = "{to_b64(in_light)}"\n')

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import admin_promo_assets\n")

    print(f"[OK] Сгенерированы 4x SSAA рэковые текстуры admin_promo: {out_path}")


if __name__ == "__main__":
    save_admin_promo_assets()
