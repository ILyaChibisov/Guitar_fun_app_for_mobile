# favorites_utils/pagination_generator.py
import base64
import io
import os
import random
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "favorites")


def _add_brushed_metal_grain(img, x1, y1, x2, y2, strength=4):
    """Деликатная горизонтальная шлифовка алюминия."""
    rng = random.Random(204)
    grain = Image.new("RGBA", img.size, (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(grain)
    for y in range(y1, y2 + 1):
        delta = rng.randint(-strength, strength)
        if delta > 0:
            g_draw.line([(x1, y), (x2, y)], fill=(255, 255, 255, delta))
        elif delta < 0:
            g_draw.line([(x1, y), (x2, y)], fill=(0, 0, 0, -delta))
    return Image.alpha_composite(img, grain)


def generate_pagination_panel_png(theme="dark"):
    """Генерирует 4x SSAA текстуру студийной мини-консоли пагинации (640x116, без вшитых винтов)."""
    OUT_W, OUT_H = 640, 116
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS

    light_theme = (theme == "light")
    green_theme = (theme == "green")

    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    x1, y1 = 2 * SS, 2 * SS
    x2, y2 = W - 2 * SS, H - 2 * SS
    radius = 26 * SS

    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    p_draw = ImageDraw.Draw(plate)
    for y in range(y1, y2 + 1):
        t = (y - y1) / max(1, (y2 - y1))
        if light_theme:
            v = int(232 - 32 * t)
            col = (v, v + 2, v + 4, 252)
        else:
            if t < 0.14:
                k = t / 0.14
                v = int(78 - 25 * k)
            elif t < 0.88:
                k = (t - 0.14) / 0.74
                v = int(53 - 23 * k)
            else:
                k = (t - 0.88) / 0.12
                v = int(30 - 8 * k)
            col = (v, v + 2, v + 4, 252)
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
        outline=(255, 255, 255, 200 if light_theme else 90),
        width=2 * SS,
    )
    bv_draw.rounded_rectangle(
        [x1 + 2 * SS, y1 + 2 * SS, x2 - 2 * SS, y2 - 2 * SS],
        radius=radius - 2 * SS,
        outline=(0, 0, 0, 55 if light_theme else 175),
        width=2 * SS,
    )
    canvas.paste(Image.alpha_composite(canvas, bevel), (0, 0), mask)

    bay_x1, bay_y1 = x1 + 36 * SS, y1 + 11 * SS
    bay_x2, bay_y2 = x2 - 36 * SS, y2 - 11 * SS
    bay_r = 18 * SS

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [bay_x1 - 2 * SS, bay_y1 - 1 * SS, bay_x2 + 2 * SS, bay_y2 + 2 * SS],
        radius=bay_r + 2 * SS,
        outline=(255, 255, 255, 165 if light_theme else 48),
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
        [bay_x1 + 3 * SS, bay_y1 + 6 * SS, bay_x2 - 2 * SS, bay_y2 + 5 * SS],
        radius=bay_r,
        fill=(0, 0, 0, 0),
    )
    bay.alpha_composite(bay_sh.filter(ImageFilter.GaussianBlur(radius=5 * SS)))

    bay_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(bay_mask).rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=255)
    canvas.paste(bay, (0, 0), bay_mask)

    meta = {
        "rim_box_norm": [
            round((bay_x1 / SS) / OUT_W, 4),
            round(1.0 - (bay_y2 / SS) / OUT_H, 4),
            round(((bay_x2 - bay_x1) / SS) / OUT_W, 4),
            round(((bay_y2 - bay_y1) / SS) / OUT_H, 4),
        ],
        "rim_radius_norm": round((bay_r / SS) / OUT_H, 4),
    }
    return canvas.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS), meta


def generate_counter_panel_png(theme="dark"):
    """Генерирует 4x SSAA компактную консоль счётчика с LED-дисплеем (360x96, без вшитых винтов)."""
    OUT_W, OUT_H = 360, 96
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS

    light_theme = (theme == "light")
    green_theme = (theme == "green")

    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    x1, y1 = 2 * SS, 2 * SS
    x2, y2 = W - 2 * SS, H - 2 * SS
    radius = 22 * SS

    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    p_draw = ImageDraw.Draw(plate)
    for y in range(y1, y2 + 1):
        t = (y - y1) / max(1, (y2 - y1))
        if light_theme:
            v = int(232 - 32 * t)
            col = (v, v + 2, v + 4, 252)
        else:
            if t < 0.14:
                k = t / 0.14
                v = int(78 - 25 * k)
            elif t < 0.88:
                k = (t - 0.14) / 0.74
                v = int(53 - 23 * k)
            else:
                k = (t - 0.88) / 0.12
                v = int(30 - 8 * k)
            col = (v, v + 2, v + 4, 252)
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
        outline=(255, 255, 255, 200 if light_theme else 90),
        width=2 * SS,
    )
    bv_draw.rounded_rectangle(
        [x1 + 2 * SS, y1 + 2 * SS, x2 - 2 * SS, y2 - 2 * SS],
        radius=radius - 2 * SS,
        outline=(0, 0, 0, 55 if light_theme else 175),
        width=2 * SS,
    )
    canvas.paste(Image.alpha_composite(canvas, bevel), (0, 0), mask)

    bay_x1, bay_y1 = x1 + 34 * SS, y1 + 10 * SS
    bay_x2, bay_y2 = x2 - 34 * SS, y2 - 10 * SS
    bay_r = 15 * SS

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [bay_x1 - 2 * SS, bay_y1 - 1 * SS, bay_x2 + 2 * SS, bay_y2 + 2 * SS],
        radius=bay_r + 2 * SS,
        outline=(255, 255, 255, 165 if light_theme else 48),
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
        [bay_x1 + 3 * SS, bay_y1 + 5 * SS, bay_x2 - 2 * SS, bay_y2 + 4 * SS],
        radius=bay_r,
        fill=(0, 0, 0, 0),
    )
    bay.alpha_composite(bay_sh.filter(ImageFilter.GaussianBlur(radius=4 * SS)))

    bay_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(bay_mask).rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=255)
    canvas.paste(bay, (0, 0), bay_mask)

    gx1, gy1 = bay_x1 + 6 * SS, bay_y1 + 5 * SS
    gx2, gy2 = bay_x2 - 6 * SS, bay_y2 - 5 * SS
    gr = 11 * SS

    scr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(scr)
    s_draw.rounded_rectangle([gx1, gy1, gx2, gy2], radius=gr, fill=(8, 11, 10, 252))
    s_draw.rounded_rectangle(
        [gx1 + 4 * SS, gy1 + 3 * SS, gx2 - 4 * SS, gy1 + int((gy2 - gy1) * 0.35)],
        radius=gr - 3 * SS,
        fill=(255, 255, 255, 14),
    )
    scr_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(scr_mask).rounded_rectangle([gx1, gy1, gx2, gy2], radius=gr, fill=255)
    canvas.paste(scr, (0, 0), scr_mask)

    meta = {
        "glass_box_norm": [
            round((gx1 / SS) / OUT_W, 4),
            round(1.0 - (gy2 / SS) / OUT_H, 4),
            round(((gx2 - gx1) / SS) / OUT_W, 4),
            round(((gy2 - gy1) / SS) / OUT_H, 4),
        ],
        "glass_radius_norm": round((gr / SS) / OUT_H, 4),
    }
    return canvas.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS), meta


def generate_pag_keycap_png(pressed=False, light_theme=False):
    """Генерирует 4x SSAA прямоугольную клавишу пагинации с равномерными вертикальными полями."""
    OUT_W, OUT_H = 128, 112
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS

    inset_x = (8 if pressed else 6) * SS
    inset_y = (7 if pressed else 5) * SS
    offset_y = (1 if pressed else 0) * SS

    kx1, ky1 = inset_x, inset_y + offset_y
    kx2, ky2 = W - inset_x, H - inset_y + offset_y
    radius = 15 * SS

    edge_rgb = (205, 210, 215) if light_theme else (46, 50, 56)
    base = Image.new("RGBA", (W, H), (*edge_rgb, 0))

    body = Image.new("RGBA", (W, H), (*edge_rgb, 255))
    b_draw = ImageDraw.Draw(body)
    for y in range(ky1, ky2 + 1):
        t = (y - ky1) / max(1, (ky2 - ky1))
        if light_theme:
            v = int(200 - 22 * t) if pressed else int(240 - 38 * t)
            col = (v, v + 2, v + 4, 255)
        else:
            if pressed:
                v = int(58 - 22 * t)
            else:
                if t < 0.14:
                    k = t / 0.14
                    v = int(156 - 58 * k)
                elif t < 0.85:
                    k = (t - 0.14) / 0.71
                    v = int(98 - 60 * k)
                else:
                    k = (t - 0.85) / 0.15
                    v = int(38 - 16 * k)
            col = (v, v + 2, v + 5, 255)
        b_draw.line([(kx1, y), (kx2, y)], fill=col)

    body = _add_brushed_metal_grain(body, kx1, ky1, kx2, ky2, strength=3)

    top_hl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    th_draw = ImageDraw.Draw(top_hl)
    th_draw.rounded_rectangle(
        [kx1 + 2 * SS, ky1 + SS, kx2 - 2 * SS, ky1 + 8 * SS],
        radius=max(4 * SS, radius - 2 * SS),
        outline=(255, 255, 255, 130 if light_theme else (45 if pressed else 85)),
        width=SS,
    )
    body.alpha_composite(top_hl.filter(ImageFilter.GaussianBlur(radius=SS)))

    key_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(key_mask).rounded_rectangle([kx1, ky1, kx2, ky2], radius=radius, fill=255)
    base.paste(body, (0, 0), key_mask)

    rim_pad = 7 * SS
    rx1, ry1 = kx1 + rim_pad, ky1 + rim_pad
    rx2, ry2 = kx2 - rim_pad, ky2 - rim_pad
    rim_r = max(5 * SS, radius - rim_pad)

    draw = ImageDraw.Draw(base)
    draw.rounded_rectangle(
        [rx1, ry1, rx2, ry2],
        radius=rim_r,
        outline=(86, 92, 98, 190) if light_theme else (14, 16, 20, 230),
        width=int(3.2 * SS),
    )

    base.putalpha(key_mask)

    meta = {
        "rim_box_norm": [
            round((rx1 / SS) / OUT_W, 4),
            round(1.0 - (ry2 / SS) / OUT_H, 4),
            round(((rx2 - rx1) / SS) / OUT_W, 4),
            round(((ry2 - ry1) / SS) / OUT_H, 4),
        ],
        "rim_radius_norm": round((rim_r / SS) / OUT_H, 4),
        "center_y_norm": round(1.0 - (((ky1 + ky2) * 0.5) / SS) / OUT_H, 4),
    }
    return base.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS), meta



def generate_mixer_display_png(light_theme=False):
    """Генерирует 4x SSAA утопленное окошко LED-дисплея микшера (180x112)."""
    OUT_W, OUT_H = 180, 112
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    x1, y1 = 8 * SS, 8 * SS
    x2, y2 = W - 8 * SS, H - 8 * SS
    r = 16 * SS
    draw.rounded_rectangle(
        [x1 - 2 * SS, y1 - 2 * SS, x2 + 2 * SS, y2 + 2 * SS],
        radius=r + 2 * SS,
        outline=(255, 255, 255, 190 if light_theme else 75),
        width=2 * SS,
    )
    scr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(scr)
    s_draw.rounded_rectangle([x1, y1, x2, y2], radius=r, fill=(8, 11, 10, 252))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 220))
    ImageDraw.Draw(sh).rounded_rectangle(
        [x1 + 3 * SS, y1 + 6 * SS, x2 - 2 * SS, y2 + 4 * SS],
        radius=r,
        fill=(0, 0, 0, 0),
    )
    scr.alpha_composite(sh.filter(ImageFilter.GaussianBlur(radius=4 * SS)))
    s_draw.rounded_rectangle(
        [x1 + 6 * SS, y1 + 4 * SS, x2 - 6 * SS, y1 + int((y2 - y1) * 0.34)],
        radius=r - 4 * SS,
        fill=(255, 255, 255, 14),
    )
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle([x1, y1, x2, y2], radius=r, fill=255)
    canvas.paste(scr, (0, 0), mask)
    meta = {
        "glass_box_norm": [
            round((x1 / SS) / OUT_W, 4),
            round(1.0 - (y2 / SS) / OUT_H, 4),
            round(((x2 - x1) / SS) / OUT_W, 4),
            round(((y2 - y1) / SS) / OUT_H, 4),
        ],
        "glass_radius_norm": round((r / SS) / OUT_H, 4),
    }
    return canvas.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS), meta


def generate_arrow_icon_png(icon_name):
    """Генерирует чёткие 4x SSAA стрелки ('prev', 'next', 'first', 'last')."""
    OUT = 128
    SS = 4
    S = OUT * SS
    cx, cy = S // 2, S // 2

    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    W = (255, 255, 255, 255)

    def draw_chevron(offset_x, direction=1):
        dx = direction * 68
        dy = 112
        thick = 36
        pts = [
            (cx + offset_x - dx * 0.5, cy - dy),
            (cx + offset_x + dx * 0.5, cy),
            (cx + offset_x - dx * 0.5, cy + dy),
        ]
        d.line(pts, fill=W, width=thick, joint="curve")
        for px, py in pts:
            d.ellipse([px - thick * 0.5, py - thick * 0.5, px + thick * 0.5, py + thick * 0.5], fill=W)

    if icon_name == "prev":
        draw_chevron(0, direction=-1)
    elif icon_name == "next":
        draw_chevron(0, direction=1)
    elif icon_name == "first":
        draw_chevron(-44, direction=-1)
        draw_chevron(48, direction=-1)
    elif icon_name == "last":
        draw_chevron(-48, direction=1)
        draw_chevron(44, direction=1)

    return img.resize((OUT, OUT), Image.LANCZOS)


def save_pagination_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    panel_dark, panel_meta = generate_pagination_panel_png(theme="dark")
    panel_green, _ = generate_pagination_panel_png(theme="green")
    panel_light, _ = generate_pagination_panel_png(theme="light")

    cnt_dark, cnt_meta = generate_counter_panel_png(theme="dark")
    cnt_green, _ = generate_counter_panel_png(theme="green")
    cnt_light, _ = generate_counter_panel_png(theme="light")

    up_dark, up_meta = generate_pag_keycap_png(pressed=False, light_theme=False)
    down_dark, down_meta = generate_pag_keycap_png(pressed=True, light_theme=False)
    up_light, _ = generate_pag_keycap_png(pressed=False, light_theme=True)
    down_light, _ = generate_pag_keycap_png(pressed=True, light_theme=True)

    disp_dark, disp_meta = generate_mixer_display_png(light_theme=False)
    disp_light, _ = generate_mixer_display_png(light_theme=True)

    arrows = {name: generate_arrow_icon_png(name) for name in ("first", "prev", "next", "last")}

    def to_b64(img):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    out_path = os.path.join(OUTPUT_DIR, "pagination_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""HD-текстуры мини-консоли пагинации, пэдов и LED-дисплея микшера."""\n\n')
        f.write(f"PANEL_META = {repr(panel_meta)}\n")
        f.write(f"UP_META = {repr(up_meta)}\n")
        f.write(f"DOWN_META = {repr(down_meta)}\n")
        f.write(f"DISP_META = {repr(disp_meta)}\n")
        f.write(f"COUNTER_META = {repr(cnt_meta)}\n\n")
        f.write(f'PANEL_DARK_B64 = "{to_b64(panel_dark)}"\n')
        f.write(f'PANEL_GREEN_B64 = "{to_b64(panel_green)}"\n')
        f.write(f'PANEL_LIGHT_B64 = "{to_b64(panel_light)}"\n\n')
        f.write(f'COUNTER_DARK_B64 = "{to_b64(cnt_dark)}"\n')
        f.write(f'COUNTER_GREEN_B64 = "{to_b64(cnt_green)}"\n')
        f.write(f'COUNTER_LIGHT_B64 = "{to_b64(cnt_light)}"\n\n')
        f.write(f'KEY_UP_DARK_B64 = "{to_b64(up_dark)}"\n')
        f.write(f'KEY_DOWN_DARK_B64 = "{to_b64(down_dark)}"\n\n')
        f.write(f'KEY_UP_LIGHT_B64 = "{to_b64(up_light)}"\n')
        f.write(f'KEY_DOWN_LIGHT_B64 = "{to_b64(down_light)}"\n\n')
        f.write(f'DISP_DARK_B64 = "{to_b64(disp_dark)}"\n')
        f.write(f'DISP_LIGHT_B64 = "{to_b64(disp_light)}"\n\n')
        f.write("ARROWS_PNG_BASE64 = {\n")
        for name, img in arrows.items():
            f.write(f'    "{name}": "{to_b64(img)}",\n')
        f.write("}\n")

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import card_assets, pagination_assets\n")

    print(f"[OK] Сгенерированы 4x SSAA текстуры консоли пагинации и счётчика: {out_path}")


if __name__ == "__main__":
    save_pagination_assets()