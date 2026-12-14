import base64
import io
import os
import random
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "metronome")


def _add_brushed_metal_grain(img, x1, y1, x2, y2, strength=3):
    """Деликатная горизонтальная шлифовка алюминия с фиксированным зерном."""
    rng = random.Random(42)
    grain = Image.new("RGBA", img.size, (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(grain)
    for y in range(y1, y2 + 1):
        delta = rng.randint(-strength, strength)
        if delta > 0:
            g_draw.line([(x1, y), (x2, y)], fill=(255, 255, 255, delta))
        elif delta < 0:
            g_draw.line([(x1, y), (x2, y)], fill=(0, 0, 0, -delta))
    return Image.alpha_composite(img, grain)


def _draw_screw_hi(draw, sx, sy, r, light_theme=False):
    """Аккуратный студийный винт под крест (в координатах 4x SSAA)."""
    # Углубление под шляпку
    draw.ellipse(
        [sx - r - 4, sy - r - 4, sx + r + 4, sy + r + 4],
        fill=(115, 122, 128, 220) if light_theme else (10, 12, 15, 240),
    )
    # Шляпка винта
    draw.ellipse(
        [sx - r, sy - r, sx + r, sy + r],
        fill=(196, 203, 210, 255) if light_theme else (82, 88, 96, 255),
        outline=(245, 248, 250, 210) if light_theme else (145, 153, 163, 170),
        width=3,
    )
    # Крестовой шлиц
    slot_col = (80, 86, 92, 240) if light_theme else (18, 20, 24, 245)
    arm = int(r * 0.52)
    w_slot = max(4, int(r * 0.22))
    draw.line([(sx - arm, sy), (sx + arm, sy)], fill=slot_col, width=w_slot)
    draw.line([(sx, sy - arm), (sx, sy + arm)], fill=slot_col, width=w_slot)


def _build_metal_plate(W, H, x1, y1, x2, y2, radius, light_theme=False, SS=4):
    """Строит чистую металлическую плиту с мягким градиентом и тонкой фаской без белых ореолов."""
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    plate = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    p_draw = ImageDraw.Draw(plate)

    for y in range(y1, y2 + 1):
        t = max(0.0, min(1.0, (y - y1) / max(1, (y2 - y1))))
        if light_theme:
            v = int(228 - 30 * t)
            col = (v, v + 2, v + 4, 255)
        else:
            if t < 0.08:
                k = t / 0.08
                v = int(72 - 22 * k)
            elif t < 0.92:
                k = (t - 0.08) / 0.84
                v = int(50 - 20 * k)
            else:
                k = (t - 0.92) / 0.08
                v = int(30 - 8 * k)
            col = (v, v + 2, v + 4, 255)
        p_draw.line([(x1, y), (x2, y)], fill=col)

    plate = _add_brushed_metal_grain(plate, x1, y1, x2, y2, strength=3)

    # Тонкая аккуратная фаска внутри контура (без засвета по внешнему краю)
    bv = ImageDraw.Draw(plate)
    bv.rounded_rectangle(
        [x1 + SS, y1 + SS, x2 - SS, y2 - SS],
        radius=radius - SS,
        outline=(255, 255, 255, 170 if light_theme else 65),
        width=SS,
    )
    bv.rounded_rectangle(
        [x1 + 2 * SS, y1 + 2 * SS, x2 - 2 * SS, y2 - 2 * SS],
        radius=radius - 2 * SS,
        outline=(0, 0, 0, 60 if light_theme else 160),
        width=SS,
    )

    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=255)
    canvas.paste(plate, (0, 0), mask)
    return canvas



def generate_fader_panel_png(theme_id="dark"):
    """Генерирует HD-текстуру панели фейдеров (960x780, 4x SSAA) без вшитых винтов."""
    light_theme = (theme_id == "light")
    green_theme = (theme_id == "green")

    OUT_W, OUT_H = 960, 780
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS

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

    bay_w = bay_x2 - bay_x1
    div_top = bay_y1 + 22 * SS
    div_bot = bay_y2 - 22 * SS
    for i in (1, 2, 3):
        dx = int(round(bay_x1 + bay_w * (i / 4.0)))
        div_col = (
            (145, 152, 158, 170) if light_theme
            else ((34, 56, 44, 200) if green_theme else (38, 42, 48, 195))
        )
        draw.line([(dx - SS, div_top), (dx - SS, div_bot)], fill=div_col, width=2 * SS)
        draw.line(
            [(dx + SS, div_top), (dx + SS, div_bot)],
            fill=(255, 255, 255, 100) if light_theme else (0, 0, 0, 185),
            width=2 * SS,
        )

    return canvas.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS)



def generate_fader_rim_overlay_png(theme_id="dark"):
    """Генерирует сглаженную окантовку внутренней ниши фейдеров (4x SSAA -> 960x780)."""
    OUT_W, OUT_H = 960, 780
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS

    pad = 6 * SS
    bay_x1 = pad + 48 * SS
    bay_y1 = pad + 20 * SS
    bay_x2 = W - pad - 48 * SS
    bay_y2 = H - pad - 20 * SS
    bay_r = 22 * SS

    if theme_id == "light":
        col = (20, 148, 76, 175)
        glow_col = (20, 148, 76, 42)
    elif theme_id == "dark":
        col = (255, 134, 12, 165)
        glow_col = (255, 134, 12, 42)
    else:
        col = (46, 235, 102, 165)
        glow_col = (46, 235, 102, 42)

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle(
        [bay_x1, bay_y1, bay_x2, bay_y2],
        radius=bay_r,
        outline=glow_col,
        width=6 * SS,
    )
    layer.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=3 * SS)))
    ImageDraw.Draw(layer).rounded_rectangle(
        [bay_x1, bay_y1, bay_x2, bay_y2],
        radius=bay_r,
        outline=col,
        width=int(2.2 * SS),
    )
    return layer.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS)


def generate_track_png(light_theme=False):
    """Генерирует утопленный паз трека с внутренней тенью и боковыми рисками (4x SSAA)."""
    OUT_W, OUT_H = 140, 460
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS
    cx = W // 2
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    slot_w = 24 * SS
    pad_y = 34 * SS
    x1 = cx - slot_w // 2
    x2 = cx + slot_w // 2
    y1 = pad_y
    y2 = H - pad_y
    radius = slot_w // 2

    rim_col = (255, 255, 255, 145) if light_theme else (255, 255, 255, 45)
    draw.rounded_rectangle(
        [x1 - 2 * SS, y1 - 2 * SS, x2 + 2 * SS, y2 + 2 * SS],
        radius=radius + 2 * SS,
        outline=rim_col,
        width=2 * SS,
    )

    slot_layer = Image.new("RGBA", (W, H), (10, 12, 15, 255))
    shadow_src = Image.new("RGBA", (W, H), (0, 0, 0, 235))
    ImageDraw.Draw(shadow_src).rounded_rectangle(
        [x1 + 3 * SS, y1 + 5 * SS, x2 + 4 * SS, y2 + 5 * SS],
        radius=radius,
        fill=(0, 0, 0, 0),
    )
    slot_layer.alpha_composite(shadow_src.filter(ImageFilter.GaussianBlur(radius=4 * SS)))

    slot_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(slot_mask).rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=255)
    canvas.paste(slot_layer, (0, 0), slot_mask)

    num_ticks = 17
    for i in range(num_ticks):
        t = i / (num_ticks - 1)
        ty = int(round(y1 + radius + t * (y2 - y1 - 2 * radius)))
        is_major = (i % 4 == 0)
        tick_len = (13 if is_major else 8) * SS
        tick_h = (2 if is_major else 1) * SS
        gap = 8 * SS

        if light_theme:
            alpha = 235 if is_major else 155
            tick_color = (28, 33, 38, alpha)
        else:
            alpha = 195 if is_major else 115
            tick_color = (235, 240, 245, alpha)

        draw.rectangle([x1 - gap - tick_len, ty - tick_h // 2, x1 - gap, ty + tick_h // 2], fill=tick_color)
        draw.rectangle([x2 + gap, ty - tick_h // 2, x2 + gap + tick_len, ty + tick_h // 2], fill=tick_color)

    meta = {
        "slot_x_norm": [round((x1 / SS) / OUT_W, 4), round((x2 / SS) / OUT_W, 4)],
        "slot_y_norm": [round(1.0 - (y2 / SS) / OUT_H, 4), round(1.0 - (y1 / SS) / OUT_H, 4)],
        "travel_y_norm": [
            round(1.0 - ((y2 - radius) / SS) / OUT_H, 4),
            round(1.0 - ((y1 + radius) / SS) / OUT_H, 4),
        ],
    }
    return canvas.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS), meta


def generate_knob_png(light_theme=False):
    """Генерирует объёмную металлическую ручку фейдера с фасками (4x SSAA)."""
    OUT_W, OUT_H = 136, 152
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS
    cx = W // 2

    kw, kh = 66 * SS, 72 * SS
    kx1 = cx - kw // 2
    ky1 = (H - kh) // 2 - 4 * SS
    kx2 = kx1 + kw
    ky2 = ky1 + kh
    radius = 12 * SS

    edge_rgb = (215, 218, 222) if light_theme else (60, 64, 68)
    canvas = Image.new("RGBA", (W, H), (*edge_rgb, 0))

    body = Image.new("RGBA", (W, H), (*edge_rgb, 255))
    b_draw = ImageDraw.Draw(body)
    for y in range(ky1, ky2 + 1):
        t = (y - ky1) / max(1, (ky2 - ky1))
        if light_theme:
            if t < 0.16:
                k = t / 0.16
                v = int(248 - 14 * k)
            elif t < 0.52:
                k = (t - 0.16) / 0.36
                v = int(234 - 38 * k)
            elif t < 0.86:
                k = (t - 0.52) / 0.34
                v = int(196 + 22 * k)
            else:
                k = (t - 0.86) / 0.14
                v = int(218 - 34 * k)
            col = (v, v + 2, v + 4, 255)
        else:
            if t < 0.14:
                k = t / 0.14
                v = int(195 - 75 * k)
            elif t < 0.52:
                k = (t - 0.14) / 0.38
                v = int(120 - 88 * k)
            elif t < 0.86:
                k = (t - 0.52) / 0.34
                v = int(32 + 78 * k)
            else:
                k = (t - 0.86) / 0.14
                v = int(110 - 85 * k)
            col = (v, v + 2, v + 5, 255)
        b_draw.line([(kx1, y), (kx2, y)], fill=col)

    body = _add_brushed_metal_grain(body, kx1, ky1, kx2, ky2, strength=3 if light_theme else 4)

    side_shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ss_draw = ImageDraw.Draw(side_shade)
    for x in range(kx1, kx2 + 1):
        nx = abs((x - cx) / (kw * 0.5))
        if nx > 0.72:
            a = int((38 if light_theme else 65) * ((nx - 0.72) / 0.28))
            ss_draw.line([(x, ky1), (x, ky2)], fill=(0, 0, 0, a))
    body.alpha_composite(side_shade)

    bv_draw = ImageDraw.Draw(body)
    if light_theme:
        bv_draw.rounded_rectangle([kx1, ky1, kx2, ky2], radius=radius, outline=(95, 102, 110, 200), width=2 * SS)
        bv_draw.rounded_rectangle(
            [kx1 + 2 * SS, ky1 + 2 * SS, kx2 - 2 * SS, ky2 - 2 * SS],
            radius=radius - 2 * SS,
            outline=(255, 255, 255, 215),
            width=SS,
        )
    else:
        bv_draw.rounded_rectangle([kx1, ky1, kx2, ky2], radius=radius, outline=(225, 232, 240, 165), width=2 * SS)
        bv_draw.rounded_rectangle(
            [kx1 + 2 * SS, ky1 + 2 * SS, kx2 - 2 * SS, ky2 - 2 * SS],
            radius=radius - 2 * SS,
            outline=(255, 255, 255, 70),
            width=SS,
        )

    knob_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(knob_mask).rounded_rectangle([kx1, ky1, kx2, ky2], radius=radius, fill=255)
    canvas.paste(body, (0, 0), knob_mask)

    led_w, led_h = 26 * SS, 8 * SS
    cy_knob = (ky1 + ky2) // 2 - SS
    lx1 = cx - led_w // 2
    ly1 = cy_knob - led_h // 2
    lx2 = cx + led_w // 2
    ly2 = cy_knob + led_h // 2

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [lx1 - 2 * SS, ly1 - 2 * SS, lx2 + 2 * SS, ly2 + 2 * SS],
        radius=3 * SS,
        fill=(14, 18, 20, 250) if light_theme else (10, 12, 14, 245),
        outline=(110, 118, 126, 170) if light_theme else (180, 190, 200, 100),
        width=SS,
    )

    meta = {
        "knob_center_y_norm": round(1.0 - (cy_knob / SS) / OUT_H, 4),
        "led_box_norm": [
            round((lx1 / SS) / OUT_W, 4),
            round(1.0 - (ly2 / SS) / OUT_H, 4),
            round(((lx2 - lx1) / SS) / OUT_W, 4),
            round(((ly2 - ly1) / SS) / OUT_H, 4),
        ],
    }
    return canvas.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS), meta


def save_fader_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    panel_dark = generate_fader_panel_png(theme_id="dark")
    panel_green = generate_fader_panel_png(theme_id="green")
    panel_light = generate_fader_panel_png(theme_id="light")

    rim_dark = generate_fader_rim_overlay_png(theme_id="dark")
    rim_green = generate_fader_rim_overlay_png(theme_id="green")
    rim_light = generate_fader_rim_overlay_png(theme_id="light")

    track_img, track_meta = generate_track_png(light_theme=False)
    track_light_img, _ = generate_track_png(light_theme=True)

    knob_img, knob_meta = generate_knob_png(light_theme=False)
    knob_light_img, _ = generate_knob_png(light_theme=True)

    def to_b64(img):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    out_path = os.path.join(OUTPUT_DIR, "fader_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""Автоматически сгенерированные текстуры студийного фейдера и панели."""\n\n')
        f.write(f"PANEL_SIZE = {panel_dark.size}\n")
        f.write(f'PANEL_DARK_B64 = "{to_b64(panel_dark)}"\n')
        f.write(f'PANEL_GREEN_B64 = "{to_b64(panel_green)}"\n')
        f.write(f'PANEL_LIGHT_B64 = "{to_b64(panel_light)}"\n\n')
        f.write(f'PANEL_RIM_DARK_B64 = "{to_b64(rim_dark)}"\n')
        f.write(f'PANEL_RIM_GREEN_B64 = "{to_b64(rim_green)}"\n')
        f.write(f'PANEL_RIM_LIGHT_B64 = "{to_b64(rim_light)}"\n\n')
        f.write(f"TRACK_SIZE = {track_img.size}\n")
        f.write(f"TRACK_META = {repr(track_meta)}\n")
        f.write(f'TRACK_PNG_BASE64 = "{to_b64(track_img)}"\n')
        f.write(f'TRACK_LIGHT_B64 = "{to_b64(track_light_img)}"\n\n')
        f.write(f"KNOB_SIZE = {knob_img.size}\n")
        f.write(f"KNOB_META = {repr(knob_meta)}\n")
        f.write(f'KNOB_PNG_BASE64 = "{to_b64(knob_img)}"\n')
        f.write(f'KNOB_LIGHT_B64 = "{to_b64(knob_light_img)}"\n')

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import classic_graphite, fader_assets, button_assets\n")

    print(f"[OK] Сгенерированы 4x SSAA текстуры фейдера и рэковой панели: {out_path}")


if __name__ == "__main__":
    save_fader_assets()