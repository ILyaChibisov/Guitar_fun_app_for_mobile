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
    rng = random.Random(512)
    grain = Image.new("RGBA", img.size, (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(grain)
    for y in range(y1, y2 + 1):
        delta = rng.randint(-strength, strength)
        if delta > 0:
            g_draw.line([(x1, y), (x2, y)], fill=(255, 255, 255, delta))
        elif delta < 0:
            g_draw.line([(x1, y), (x2, y)], fill=(0, 0, 0, -delta))
    return Image.alpha_composite(img, grain)


def _draw_screw(draw, sx, sy, r=8, light_theme=False):
    """Рисует студийный винт под крест."""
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


def generate_profile_panel_png(theme="dark", width=960, height=440):
    """Генерирует ровную студийную рэковую панель с винтами и 4x SSAA окантовкой ниши."""
    W, H = width, height
    light_theme = theme == "light"
    green_theme = theme == "green"
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    pad = 6
    x1, y1 = pad, pad
    x2, y2 = W - pad, H - pad
    radius = 28

    # 1. Шлифованная металлическая плита
    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    p_draw = ImageDraw.Draw(plate)
    for y in range(y1, y2 + 1):
        t = (y - y1) / max(1, (y2 - y1))
        if light_theme:
            v = int(230 - 30 * t)
            col = (v, v + 2, v + 4, 252)
        else:
            if t < 0.06:
                v = int(76 - 22 * (t / 0.06))
            elif t < 0.94:
                v = int(54 - 20 * ((t - 0.06) / 0.88))
            else:
                v = int(34 - 10 * ((t - 0.94) / 0.06))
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

    # 3. Внутренняя утопленная ниша (без сдвинутой двойной фаски)
    bay_x1, bay_y1 = x1 + 36, y1 + 16
    bay_x2, bay_y2 = x2 - 36, y2 - 16
    bay_r = 20

    bay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    b_draw = ImageDraw.Draw(bay)
    if light_theme:
        bay_fill = (232, 236, 238, 255)
        shadow_alpha = 105
    elif green_theme:
        bay_fill = (18, 24, 22, 248)
        shadow_alpha = 220
    else:
        bay_fill = (14, 16, 20, 255)
        shadow_alpha = 235

    b_draw.rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=bay_fill)
    bay_sh = Image.new("RGBA", (W, H), (0, 0, 0, shadow_alpha))
    ImageDraw.Draw(bay_sh).rounded_rectangle(
        [bay_x1 + 4, bay_y1 + 6, bay_x2 - 2, bay_y2 + 5], radius=bay_r, fill=(0, 0, 0, 0)
    )
    bay.alpha_composite(bay_sh.filter(ImageFilter.GaussianBlur(radius=6)))

    bay_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(bay_mask).rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=255)
    canvas.paste(bay, (0, 0), bay_mask)

    # 4. Идеально гладкая 4x SSAA неоновая окантовка ниши
    SS = 4
    rim_hi = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    if light_theme:
        rim_col = (20, 148, 76, 175)
        glow_col = (20, 148, 76, 40)
    elif green_theme:
        rim_col = (46, 235, 102, 160)
        glow_col = (46, 235, 102, 40)
    else:
        rim_col = (255, 134, 12, 160)
        glow_col = (255, 134, 12, 40)

    glow = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle(
        [bay_x1 * SS, bay_y1 * SS, bay_x2 * SS, bay_y2 * SS],
        radius=bay_r * SS,
        outline=glow_col,
        width=5 * SS,
    )
    rim_hi.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=3 * SS)))
    ImageDraw.Draw(rim_hi).rounded_rectangle(
        [bay_x1 * SS, bay_y1 * SS, bay_x2 * SS, bay_y2 * SS],
        radius=bay_r * SS,
        outline=rim_col,
        width=int(2.0 * SS),
    )
    canvas = Image.alpha_composite(canvas, rim_hi.resize((W, H), Image.Resampling.LANCZOS))

    # 5. Четыре аппаратных винта строго по центру боковых стоек
    draw = ImageDraw.Draw(canvas)
    screw_offset_y = min(22, max(16, H // 12))
    for sx, sy in [
        (x1 + 18, y1 + screw_offset_y),
        (x2 - 18, y1 + screw_offset_y),
        (x1 + 18, y2 - screw_offset_y),
        (x2 - 18, y2 - screw_offset_y),
    ]:
        _draw_screw(draw, sx, sy, r=8, light_theme=light_theme)

    meta = {
        "bay_box_norm": [
            round(bay_x1 / W, 4),
            round(1.0 - bay_y2 / H, 4),
            round((bay_x2 - bay_x1) / W, 4),
            round((bay_y2 - bay_y1) / H, 4),
        ],
        "bay_radius_norm": round(bay_r / H, 4),
    }
    return canvas, meta



def save_profile_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    def to_b64(img):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    # Три пропорции под 3 отдельные стойки:
    # top: шапка профиля + подписка (960x450)
    # mid: сетка 2x2 мета-данных (960x310)
    # bot: безопасность и управление (960x500)
    presets = {
        "TOP": (960, 270),
        "MID": (960, 240),
        "BOT": (960, 520),
    }

    lines = ['"""HD-текстуры раздельных рэковых блоков профиля (dark, green, light)."""\n\n']
    meta_dict = {}

    for key, (w, h) in presets.items():
        for th in ("dark", "green", "light"):
            img, meta = generate_profile_panel_png(theme=th, width=w, height=h)
            if key not in meta_dict:
                meta_dict[key] = meta
            lines.append(f'PANEL_{key}_{th.upper()}_B64 = "{to_b64(img)}"\n')

    # Обратная совместимость со старыми именами
    panel_dark, panel_meta = generate_profile_panel_png(theme="dark", width=960, height=1320)
    panel_green, _ = generate_profile_panel_png(theme="green", width=960, height=1320)
    panel_light, _ = generate_profile_panel_png(theme="light", width=960, height=1320)

    lines.insert(1, f"PROFILE_PANEL_META = {repr(panel_meta)}\n")
    lines.insert(2, f"PROFILE_RACK_META = {repr(meta_dict)}\n\n")
    lines.append(f'PANEL_DARK_B64 = "{to_b64(panel_dark)}"\n')
    lines.append(f'PANEL_GREEN_B64 = "{to_b64(panel_green)}"\n')
    lines.append(f'PANEL_LIGHT_B64 = "{to_b64(panel_light)}"\n')

    out_path = os.path.join(OUTPUT_DIR, "profile_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.writelines(lines)

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import profile_assets\n")

    print(f"[OK] Сгенерированы текстуры рэковых блоков профиля: {out_path}")


if __name__ == "__main__":
    save_profile_assets()
