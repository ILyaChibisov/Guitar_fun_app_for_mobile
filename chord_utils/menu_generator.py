# chord_utils/menu_generator.py
import base64
import io
import math
import os
from PIL import Image, ImageDraw, ImageFilter

from metronome_utils.button_generator import (
    generate_button_well_png,
    generate_keycap_png,
)
from metronome_utils.fader_generator import _add_brushed_metal_grain, _build_metal_plate

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "chords")


def generate_chords_panel_png(theme="dark"):
    """Генерирует 4x SSAA рэковую металлическую панель 960x180 (единая геометрия стоек 54px, без вшитых винтов)."""
    OUT_W, OUT_H = 960, 180
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS

    light_theme = (theme == "light")
    green_theme = (theme == "green")

    pad = 6 * SS
    x1, y1 = pad, pad
    x2, y2 = W - pad, H - pad
    radius = 32 * SS

    canvas = _build_metal_plate(W, H, x1, y1, x2, y2, radius, light_theme=light_theme, SS=SS)
    draw = ImageDraw.Draw(canvas)

    bay_x1, bay_y1 = x1 + 48 * SS, y1 + 16 * SS
    bay_x2, bay_y2 = x2 - 48 * SS, y2 - 16 * SS
    bay_r = 22 * SS

    draw.rounded_rectangle(
        [bay_x1 - 2 * SS, bay_y1 - 2 * SS, bay_x2 + 2 * SS, bay_y2 + 2 * SS],
        radius=bay_r + 2 * SS,
        outline=(255, 255, 255, 180 if light_theme else 55),
        width=2 * SS,
    )

    if light_theme:
        bay_fill = (182, 188, 194, 255)
        shadow_alpha = 115
    elif green_theme:
        bay_fill = (20, 25, 27, 255)
        shadow_alpha = 220
    else:
        bay_fill = (15, 17, 21, 255)
        shadow_alpha = 235

    bay = Image.new("RGBA", (W, H), bay_fill)
    bay_sh = Image.new("RGBA", (W, H), (0, 0, 0, shadow_alpha))
    ImageDraw.Draw(bay_sh).rounded_rectangle(
        [bay_x1 + 4 * SS, bay_y1 + 7 * SS, bay_x2 - 4 * SS, bay_y2 + 6 * SS],
        radius=bay_r,
        fill=(0, 0, 0, 0),
    )
    bay.alpha_composite(bay_sh.filter(ImageFilter.GaussianBlur(radius=6 * SS)))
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


def generate_chord_icon_png(icon_name):
    """Генерирует чёткие белые иконки 192x192 через 4x SSAA для кнопок аккордов."""
    OUT = 192
    SS = 4
    S = OUT * SS
    cx, cy = S // 2, S // 2

    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    W = (255, 255, 255, 255)
    T = (0, 0, 0, 0)

    if icon_name == "tonality":
        d.ellipse([cx - 122, cy + 44, cx + 10, cy + 162], fill=W)
        d.rectangle([cx - 18, cy - 168, cx + 14, cy + 104], fill=W)
        flag = [
            (cx + 10, cy - 168),
            (cx + 124, cy - 92),
            (cx + 108, cy - 16),
            (cx + 14, cy - 82),
        ]
        d.polygon(flag, fill=W)

    elif icon_name == "type":
        tag_poly = [
            (cx - 156, cy - 156),
            (cx + 8, cy - 156),
            (cx + 164, cy),
            (cx, cy + 164),
            (cx - 156, cy + 8),
        ]
        d.polygon(tag_poly, fill=W)
        d.ellipse([cx - 110, cy - 110, cx - 54, cy - 54], fill=T)

    elif icon_name == "chord":
        r_out = 172
        r_in = 136
        d.ellipse([cx - r_out, cy - r_out, cx + r_out, cy + r_out], fill=W)
        d.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], fill=T)
        d.ellipse([cx - 64, cy + 20, cx + 14, cy + 92], fill=W)
        d.rectangle([cx - 6, cy - 96, cx + 16, cy + 56], fill=W)
        d.polygon(
            [
                (cx + 12, cy - 96),
                (cx + 76, cy - 52),
                (cx + 66, cy - 8),
                (cx + 14, cy - 46),
            ],
            fill=W,
        )

    elif icon_name == "variants":
        rows = [cy - 112, cy, cy + 112]
        for idx, ry in enumerate(rows):
            d.rounded_rectangle([cx - 164, ry - 20, cx - 114, ry + 20], radius=10, fill=W)
            d.rounded_rectangle([cx - 72, ry - 16, cx + 164, ry + 16], radius=12, fill=W)

    elif icon_name == "finger":
        stroke = 28
        fx = cx - 36
        d.arc([fx - 64, cy - 210, fx + 64, cy - 82], start=205, end=335, fill=W, width=24)
        hand_outline = [
            (fx - 26, cy + 40),
            (fx - 26, cy - 126),
            (fx - 14, cy - 148),
            (fx + 14, cy - 148),
            (fx + 26, cy - 126),
            (fx + 26, cy - 26),
            (fx + 66, cy - 26),
            (fx + 74, cy - 10),
            (fx + 112, cy - 10),
            (fx + 120, cy + 8),
            (fx + 150, cy + 8),
            (fx + 162, cy + 26),
            (fx + 162, cy + 116),
            (fx + 132, cy + 168),
            (fx - 24, cy + 168),
            (fx - 64, cy + 132),
            (fx - 116, cy + 66),
            (fx - 104, cy + 38),
            (fx - 76, cy + 42),
            (fx - 26, cy + 84),
        ]

        d.line(hand_outline, fill=W, width=stroke, joint="curve")
        for px, py in hand_outline:
            r = stroke // 2
            d.ellipse([px - r, py - r, px + r, py + r], fill=W)
        d.line([(fx + 26, cy - 26), (fx + 26, cy + 34)], fill=W, width=22)
        d.line([(fx + 70, cy - 18), (fx + 70, cy + 38)], fill=W, width=22)
        d.line([(fx + 116, cy - 2), (fx + 116, cy + 44)], fill=W, width=22)

    elif icon_name == "notes":
        d.ellipse([cx - 144, cy + 48, cx - 44, cy + 136], fill=W)
        d.ellipse([cx + 28, cy + 28, cx + 128, cy + 116], fill=W)
        d.rectangle([cx - 66, cy - 122, cx - 42, cy + 92], fill=W)
        d.rectangle([cx + 106, cy - 142, cx + 130, cy + 72], fill=W)
        d.polygon(
            [
                (cx - 66, cy - 134),
                (cx + 130, cy - 154),
                (cx + 130, cy - 112),
                (cx - 66, cy - 92),
            ],
            fill=W,
        )

    elif icon_name in ("rotate_land", "rotate_port"):
        stroke = 24
        rad = 26
        vx1, vy1 = cx - 180, cy - 180
        vx2, vy2 = cx - 8, cy + 124
        d.rounded_rectangle([vx1, vy1, vx2, vy2], radius=rad, outline=W, width=stroke)
        d.line([(vx1 + 64, vy1 + 36), (vx2 - 64, vy1 + 36)], fill=W, width=18)
        hx1, hy1 = cx - 128, cy + 8
        hx2, hy2 = cx + 180, cy + 180
        pad_cut = 16
        d.rounded_rectangle(
            [hx1 - pad_cut, hy1 - pad_cut, hx2 + pad_cut, hy2 + pad_cut],
            radius=rad + 10,
            fill=T,
        )
        d.rounded_rectangle([hx1, hy1, hx2, hy2], radius=rad, outline=W, width=stroke)
        d.line([(hx2 - 36, hy1 + 64), (hx2 - 36, hy2 - 64)], fill=W, width=18)
        arc_box = [cx - 48, cy - 156, cx + 156, cy + 48]
        d.arc(arc_box, start=282, end=348, fill=W, width=22)
        tip1 = (cx + 34, cy - 154)
        d.line([tip1, (tip1[0] + 34, tip1[1] - 24)], fill=W, width=20)
        d.line([tip1, (tip1[0] + 28, tip1[1] + 32)], fill=W, width=20)
        tip2 = (cx + 154, cy - 34)
        d.line([tip2, (tip2[0] - 32, tip2[1] - 28)], fill=W, width=20)
        d.line([tip2, (tip2[0] + 24, tip2[1] - 34)], fill=W, width=20)

    return img.resize((OUT, OUT), Image.LANCZOS)


def generate_chords_search_png(theme="dark"):
    """Генерирует 4x SSAA рэковую панель 960x120 для поиска аккордов (единая стойка 54px, без вшитых винтов)."""
    OUT_W, OUT_H = 960, 120
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS

    light_theme = (theme == "light")
    green_theme = (theme == "green")

    pad = 6 * SS
    x1, y1 = pad, pad
    x2, y2 = W - pad, H - pad
    radius = 28 * SS

    canvas = _build_metal_plate(W, H, x1, y1, x2, y2, radius, light_theme=light_theme, SS=SS)
    draw = ImageDraw.Draw(canvas)

    bay_x1, bay_y1 = x1 + 48 * SS, y1 + 14 * SS
    bay_x2, bay_y2 = x2 - 48 * SS, y2 - 14 * SS
    bay_r = 18 * SS

    draw.rounded_rectangle(
        [bay_x1 - 2 * SS, bay_y1 - 2 * SS, bay_x2 + 2 * SS, bay_y2 + 2 * SS],
        radius=bay_r + 2 * SS,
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
        radius=bay_r,
        fill=(0, 0, 0, 0),
    )
    bay.alpha_composite(bay_sh.filter(ImageFilter.GaussianBlur(radius=5 * SS)))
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


def generate_chords_griff_card_png(theme="dark"):
    """Генерирует 4x SSAA студийную рэковую рамку 960x640 для грифа (единая стойка 54px, без вшитых винтов)."""
    OUT_W, OUT_H = 960, 640
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS

    light_theme = (theme == "light")
    green_theme = (theme == "green")

    pad = 6 * SS
    x1, y1 = pad, pad
    x2, y2 = W - pad, H - pad
    radius = 32 * SS

    canvas = _build_metal_plate(W, H, x1, y1, x2, y2, radius, light_theme=light_theme, SS=SS)
    draw = ImageDraw.Draw(canvas)

    bay_x1, bay_y1 = x1 + 48 * SS, y1 + 20 * SS
    bay_x2, bay_y2 = x2 - 48 * SS, y2 - 20 * SS
    bay_r = 22 * SS

    draw.rounded_rectangle(
        [bay_x1 - 2 * SS, bay_y1 - 2 * SS, bay_x2 + 2 * SS, bay_y2 + 2 * SS],
        radius=bay_r + 2 * SS,
        outline=(255, 255, 255, 180 if light_theme else 55),
        width=2 * SS,
    )

    if light_theme:
        bay_fill = (182, 188, 194, 255)
        shadow_alpha = 115
    elif green_theme:
        bay_fill = (20, 25, 27, 255)
        shadow_alpha = 220
    else:
        bay_fill = (15, 17, 21, 255)
        shadow_alpha = 235

    bay = Image.new("RGBA", (W, H), bay_fill)
    bay_sh = Image.new("RGBA", (W, H), (0, 0, 0, shadow_alpha))
    ImageDraw.Draw(bay_sh).rounded_rectangle(
        [bay_x1 + 4 * SS, bay_y1 + 8 * SS, bay_x2 - 4 * SS, bay_y2 + 6 * SS],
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


def save_chords_menu_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    panel_dark = generate_chords_panel_png(theme="dark")
    panel_green = generate_chords_panel_png(theme="green")
    panel_light = generate_chords_panel_png(theme="light")

    search_dark = generate_chords_search_png(theme="dark")
    search_green = generate_chords_search_png(theme="green")
    search_light = generate_chords_search_png(theme="light")

    griff_dark = generate_chords_griff_card_png(theme="dark")
    griff_green = generate_chords_griff_card_png(theme="green")
    griff_light = generate_chords_griff_card_png(theme="light")

    well_dark = generate_button_well_png(light_theme=False)
    up_dark, up_meta = generate_keycap_png(pressed=False, light_theme=False)
    down_dark, down_meta = generate_keycap_png(pressed=True, light_theme=False)

    well_green = generate_button_well_png(theme="green")
    up_green, _ = generate_keycap_png(pressed=False, theme="green")
    down_green, _ = generate_keycap_png(pressed=True, theme="green")

    well_light = generate_button_well_png(light_theme=True)
    up_light, _ = generate_keycap_png(pressed=False, light_theme=True)
    down_light, _ = generate_keycap_png(pressed=True, light_theme=True)

    icon_names = [
        "tonality", "type", "chord", "variants",
        "finger", "notes", "rotate_land", "rotate_port",
    ]
    icons_b64 = {name: generate_chord_icon_png(name) for name in icon_names}

    def to_b64(img):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    out_path = os.path.join(OUTPUT_DIR, "menu_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""HD-текстуры рэковой панели и кнопок меню аккордов."""\n\n')
        f.write(f"PANEL_SIZE = {panel_dark.size}\n")
        f.write(f"BUTTON_SIZE = {well_dark.size}\n")
        f.write(f"UP_META = {repr(up_meta)}\n")
        f.write(f"DOWN_META = {repr(down_meta)}\n\n")
        f.write(f'GRIFF_DARK_B64 = "{to_b64(griff_dark)}"\n')
        f.write(f'GRIFF_GREEN_B64 = "{to_b64(griff_green)}"\n')
        f.write(f'GRIFF_LIGHT_B64 = "{to_b64(griff_light)}"\n\n')
        f.write(f'SEARCH_DARK_B64 = "{to_b64(search_dark)}"\n')
        f.write(f'SEARCH_GREEN_B64 = "{to_b64(search_green)}"\n')
        f.write(f'SEARCH_LIGHT_B64 = "{to_b64(search_light)}"\n\n')
        f.write(f'PANEL_DARK_B64 = "{to_b64(panel_dark)}"\n')
        f.write(f'PANEL_GREEN_B64 = "{to_b64(panel_green)}"\n')
        f.write(f'PANEL_LIGHT_B64 = "{to_b64(panel_light)}"\n\n')
        f.write(f'WELL_DARK_B64 = "{to_b64(well_dark)}"\n')
        f.write(f'KEY_UP_DARK_B64 = "{to_b64(up_dark)}"\n')
        f.write(f'KEY_DOWN_DARK_B64 = "{to_b64(down_dark)}"\n\n')
        f.write(f'WELL_GREEN_B64 = "{to_b64(well_green)}"\n')
        f.write(f'KEY_UP_GREEN_B64 = "{to_b64(up_green)}"\n')
        f.write(f'KEY_DOWN_GREEN_B64 = "{to_b64(down_green)}"\n\n')
        f.write(f'WELL_LIGHT_B64 = "{to_b64(well_light)}"\n')
        f.write(f'KEY_UP_LIGHT_B64 = "{to_b64(up_light)}"\n')
        f.write(f'KEY_DOWN_LIGHT_B64 = "{to_b64(down_light)}"\n\n')
        f.write("ICONS_PNG_BASE64 = {\n")
        for name, img in icons_b64.items():
            f.write(f'    "{name}": "{to_b64(img)}",\n')
        f.write("}\n")

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    if not os.path.exists(init_path):
        with open(init_path, "w", encoding="utf-8") as f:
            f.write("from . import menu_assets\n")

    print(f"[OK] Сгенерированы 4x SSAA ассеты меню аккордов: {out_path}")


if __name__ == "__main__":
    save_chords_menu_assets()