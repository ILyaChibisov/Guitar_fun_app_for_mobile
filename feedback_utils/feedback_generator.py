# feedback_utils/feedback_generator.py
import base64
import io
import os
from PIL import Image, ImageDraw, ImageFilter

from metronome_utils.fader_generator import _build_metal_plate

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "feedback")


def _generate_rack_box(OUT_W, OUT_H, theme="dark", pad_y=16, radius=30, bay_r=20):
    """Генерирует 4x SSAA металлическую рэковую стойку со стойками 54px."""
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


def generate_chat_input_well_png(theme="dark"):
    """Генерирует 4x SSAA утопленную шахту ввода сообщения 860x104."""
    OUT_W, OUT_H = 860, 104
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


def save_feedback_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # 1. Отдельная верхняя панель почты (960x148)
    mail_dark, mail_meta = _generate_rack_box(960, 148, theme="dark", pad_y=14, radius=28, bay_r=18)
    mail_green, _ = _generate_rack_box(960, 148, theme="green", pad_y=14, radius=28, bay_r=18)
    mail_light, _ = _generate_rack_box(960, 148, theme="light", pad_y=14, radius=28, bay_r=18)

    # 2. Основная консоль чата (960x1180)
    panel_dark, panel_meta = _generate_rack_box(960, 1180, theme="dark", pad_y=22, radius=32, bay_r=22)
    panel_green, _ = _generate_rack_box(960, 1180, theme="green", pad_y=22, radius=32, bay_r=22)
    panel_light, _ = _generate_rack_box(960, 1180, theme="light", pad_y=22, radius=32, bay_r=22)

    # 3. Шахта ввода сообщения (860x104)
    in_dark = generate_chat_input_well_png("dark")
    in_green = generate_chat_input_well_png("green")
    in_light = generate_chat_input_well_png("light")

    def to_b64(img):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    out_path = os.path.join(OUTPUT_DIR, "feedback_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""HD-текстуры рэковых панелей обратной связи (4x SSAA)."""\n\n')
        f.write('ASSETS_VERSION = "v2_rack"\n')
        f.write(f"MAIL_META = {repr(mail_meta)}\n")
        f.write(f"PANEL_META = {repr(panel_meta)}\n\n")

        f.write(f'MAIL_DARK_B64 = "{to_b64(mail_dark)}"\n')
        f.write(f'MAIL_GREEN_B64 = "{to_b64(mail_green)}"\n')
        f.write(f'MAIL_LIGHT_B64 = "{to_b64(mail_light)}"\n\n')

        f.write(f'PANEL_DARK_B64 = "{to_b64(panel_dark)}"\n')
        f.write(f'PANEL_GREEN_B64 = "{to_b64(panel_green)}"\n')
        f.write(f'PANEL_LIGHT_B64 = "{to_b64(panel_light)}"\n\n')

        f.write(f'INPUT_DARK_B64 = "{to_b64(in_dark)}"\n')
        f.write(f'INPUT_GREEN_B64 = "{to_b64(in_green)}"\n')
        f.write(f'INPUT_LIGHT_B64 = "{to_b64(in_light)}"\n')

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import feedback_assets\n")

    print(f"[OK] Сгенерированы 4x SSAA ассеты обратной связи: {out_path}")


if __name__ == "__main__":
    save_feedback_assets()
