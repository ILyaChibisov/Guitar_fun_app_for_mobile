# admin_utils/admin_generator.py
import base64
import io
import math
import os
import random
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "admin")


def _add_brushed_metal_grain(img, x1, y1, x2, y2, strength=4):
    """Горизонтальная шлифовка алюминия."""
    rng = random.Random(420)
    grain = Image.new("RGBA", img.size, (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(grain)
    for y in range(y1, y2 + 1):
        delta = rng.randint(-strength, strength)
        if delta > 0:
            g_draw.line([(x1, y), (x2, y)], fill=(255, 255, 255, delta))
        elif delta < 0:
            g_draw.line([(x1, y), (x2, y)], fill=(0, 0, 0, -delta))
    return Image.alpha_composite(img, grain)


def generate_admin_panel_png(theme="dark"):
    """Генерирует 4x SSAA студийную рэковую панель 960x760 для экрана админки (стойка 54px, без вшитых винтов)."""
    OUT_W, OUT_H = 960, 760
    SS = 4
    W, H = OUT_W * SS, OUT_H * SS

    light_theme = theme == "light"
    green_theme = theme == "green"
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    pad = 6 * SS
    x1, y1 = pad, pad
    x2, y2 = W - pad, H - pad
    radius = 32 * SS

    # 1. Шлифованная металлическая плита
    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    p_draw = ImageDraw.Draw(plate)
    for y in range(y1, y2 + 1):
        t = (y - y1) / max(1, (y2 - y1))
        if light_theme:
            v = int(230 - 32 * t)
            col = (v, v + 2, v + 4, 252)
        else:
            if t < 0.05:
                v = int(78 - 24 * (t / 0.05))
            elif t < 0.95:
                v = int(54 - 22 * ((t - 0.05) / 0.90))
            else:
                v = int(32 - 10 * ((t - 0.95) / 0.05))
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
        width=2 * SS,
    )
    bv_draw.rounded_rectangle(
        [x1 + 2 * SS, y1 + 2 * SS, x2 - 2 * SS, y2 - 2 * SS],
        radius=radius - 2 * SS,
        outline=(0, 0, 0, 60 if light_theme else 175),
        width=2 * SS,
    )
    canvas.paste(Image.alpha_composite(canvas, bevel), (0, 0), mask)

    # 3. Утопленная ниша (единая стойка 54px: x1 + 48 = 54)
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
        bay_fill = (228, 233, 237, 255)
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

    meta = {
        "bay_box_norm": [
            round((bay_x1 / SS) / OUT_W, 4),
            round(1.0 - (bay_y2 / SS) / OUT_H, 4),
            round(((bay_x2 - bay_x1) / SS) / OUT_W, 4),
            round(((bay_y2 - bay_y1) / SS) / OUT_H, 4),
        ],
        "bay_radius_norm": round((bay_r / SS) / OUT_H, 4),
    }
    return canvas.resize((OUT_W, OUT_H), Image.Resampling.LANCZOS), meta


def _draw_square_tile_base(S, c1, c2):
    """Создаёт объёмную квадратную плитку со скруглёнными углами, фаской и бликом (4x SSAA)."""
    pad_out = int(S * 0.055)
    pad_in = int(S * 0.088)
    r_out = int(S * 0.23)
    r_in = int(S * 0.19)

    box_out = [pad_out, pad_out, S - pad_out, S - pad_out]
    box_in = [pad_in, pad_in, S - pad_in, S - pad_in]

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bg = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bg)

    # Вертикальный градиент плитки
    for y in range(pad_in, S - pad_in):
        t = (y - pad_in) / max(1, (S - 2 * pad_in))
        r = int(c1[0] * (1 - t) + c2[0] * t)
        g = int(c1[1] * (1 - t) + c2[1] * t)
        b = int(c1[2] * (1 - t) + c2[2] * t)
        bd.line([(pad_in, y), (S - pad_in, y)], fill=(r, g, b, 255))

    # Верхний стеклянный блик
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse(
        [int(S * 0.14), -int(S * 0.18), int(S * 0.86), int(S * 0.56)],
        fill=(255, 255, 255, 68),
    )
    glow = glow.filter(ImageFilter.GaussianBlur(radius=int(S * 0.032)))
    bg = Image.alpha_composite(bg, glow)

    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle(box_in, radius=r_in, fill=255)

    rd = ImageDraw.Draw(canvas)
    # Мягкая тень снизу
    rd.rounded_rectangle(
        [box_out[0], box_out[1] + 12, box_out[2], box_out[3] + 12],
        radius=r_out,
        fill=(0, 0, 0, 155),
    )
    # Металлическая рамка-ободок квадрата
    rd.rounded_rectangle(
        box_out,
        radius=r_out,
        fill=(68, 78, 88, 255),
        outline=(225, 238, 246, 220),
        width=8,
    )
    canvas.paste(bg, (0, 0), mask)
    # Внутренний световой кант
    ImageDraw.Draw(canvas).rounded_rectangle(
        box_in,
        radius=r_in,
        outline=(255, 255, 255, 95),
        width=5,
    )
    return canvas


def generate_parser_icon_png(parser_id):
    """Генерирует уникальную 4x SSAA квадратную плитку для каждого из 9 парсеров."""
    OUT = 220
    SS = 4
    S = OUT * SS
    cx, cy = S // 2, S // 2

    styles = {
        "amdm": ((22, 102, 214), (66, 178, 255), "pick_strings"),
        "mytabs": ((124, 38, 178), (206, 94, 248), "tab_grid"),
        "accord_pro": ((214, 98, 16), (255, 178, 54), "pro_crown"),
        "akkordus": ((196, 28, 88), (252, 98, 152), "soundhole"),
        "muzland": ((26, 138, 68), (74, 224, 128), "eighth_notes"),
        "chordie": ((204, 138, 14), (255, 214, 64), "chord_diagram"),
        "fivelad": ((208, 62, 24), (255, 134, 82), "fret_five"),
        "domhve": ((16, 124, 112), (68, 214, 196), "house_chord"),
        "akkordov": ((198, 34, 38), (255, 102, 106), "equalizer_bolt"),
    }
    c1, c2, motif = styles.get(parser_id, ((60, 70, 80), (120, 135, 150), "pick_strings"))
    img = _draw_square_tile_base(S, c1, c2)

    fg = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(fg)
    WHITE = (255, 255, 255, 248)
    ACC = (255, 242, 175, 255)
    SH = (15, 22, 32, 110)

    if motif == "pick_strings":
        pts = [(cx, cy - 205), (cx + 185, cy - 88), (cx + 148, cy + 112), (cx, cy + 220), (cx - 148, cy + 112), (cx - 185, cy - 88)]
        d.polygon([(x, y + 16) for x, y in pts], fill=SH)
        d.polygon(pts, fill=WHITE)
        for off in (-50, 0, 50):
            d.line([(cx - 130, cy + off), (cx + 130, cy + off)], fill=c1 + (255,), width=16)

    elif motif == "tab_grid":
        for i, y in enumerate(range(cy - 130, cy + 140, 86)):
            d.line([(cx - 195, y), (cx + 195, y)], fill=WHITE, width=16)
            nx = cx - 115 + i * 76
            d.ellipse([nx - 30, y - 30, nx + 30, y + 30], fill=ACC, outline=c1 + (255,), width=9)

    elif motif == "pro_crown":
        crown = [(cx - 180, cy + 88), (cx - 195, cy - 78), (cx - 78, cy + 6), (cx, cy - 135),
                 (cx + 78, cy + 6), (cx + 195, cy - 78), (cx + 180, cy + 88)]
        d.polygon([(x, y + 16) for x, y in crown], fill=SH)
        d.polygon(crown, fill=WHITE)
        d.rounded_rectangle([cx - 180, cy + 112, cx + 180, cy + 154], radius=18, fill=ACC)

    elif motif == "soundhole":
        d.ellipse([cx - 172, cy - 172, cx + 172, cy + 172], outline=WHITE, width=26)
        d.ellipse([cx - 122, cy - 122, cx + 122, cy + 122], fill=(24, 18, 28, 220), outline=ACC, width=12)
        for sx in (-56, -18, 18, 56):
            d.line([(cx + sx, cy - 205), (cx + sx, cy + 205)], fill=WHITE, width=9)

    elif motif == "eighth_notes":
        d.rounded_rectangle([cx - 78, cy - 178, cx + 138, cy - 124], radius=16, fill=WHITE)
        d.rectangle([cx - 78, cy - 165, cx - 42, cy + 100], fill=WHITE)
        d.rectangle([cx + 102, cy - 165, cx + 138, cy + 78], fill=WHITE)
        d.ellipse([cx - 160, cy + 48, cx - 42, cy + 148], fill=WHITE)
        d.ellipse([cx + 18, cy + 24, cx + 138, cy + 124], fill=ACC)

    elif motif == "chord_diagram":
        x0, y0, x1, y1 = cx - 148, cy - 160, cx + 148, cy + 172
        d.rectangle([x0, y0, x1, y0 + 30], fill=ACC)
        for x in range(x0, x1 + 1, 74):
            d.line([(x, y0), (x, y1)], fill=WHITE, width=12)
        for y in range(y0 + 82, y1 + 1, 82):
            d.line([(x0, y), (x1, y)], fill=WHITE, width=12)
        for fx, fy in [(x0 + 74, y0 + 58), (x0 + 148, y0 + 140), (x0 + 222, y0 + 140)]:
            d.ellipse([fx - 26, fy - 26, fx + 26, fy + 26], fill=ACC)

    elif motif == "fret_five":
        d.line([(cx - 148, cy - 160), (cx, cy + 160), (cx + 148, cy - 160)], fill=WHITE, width=42, joint="curve")
        d.polygon([(cx, cy - 170), (cx + 42, cy - 110), (cx, cy - 50), (cx - 42, cy - 110)], fill=ACC)

    elif motif == "campfire_wave":
        for r, w in [(78, 22), (138, 19), (198, 16)]:
            d.arc([cx - r, cy - r + 30, cx + r, cy + r + 30], start=205, end=335, fill=WHITE if r != 138 else ACC, width=w)
        d.ellipse([cx - 38, cy + 24, cx + 38, cy + 100], fill=WHITE)

    elif motif == "house_chord":
        roof = [(cx - 195, cy - 12), (cx, cy - 182), (cx + 195, cy - 12)]
        d.line(roof, fill=WHITE, width=32, joint="curve")
        d.rounded_rectangle([cx - 138, cy - 18, cx + 138, cy + 172], radius=26, outline=WHITE, width=24)
        d.ellipse([cx - 46, cy + 30, cx + 46, cy + 122], fill=ACC)

    elif motif == "equalizer_bolt":
        bars = [(-144, 90), (-72, 172), (0, 126), (72, 195), (144, 102)]
        for bx, bh in bars:
            col = ACC if bh > 165 else WHITE
            d.rounded_rectangle([cx + bx - 22, cy - bh, cx + bx + 22, cy + bh], radius=18, fill=col)

    img = Image.alpha_composite(img, fg)
    return img.resize((OUT, OUT), Image.Resampling.LANCZOS)


def generate_action_icon_png(action_id):
    """Генерирует 4x SSAA квадратную плитку для разделов 'statistics' и 'promocodes'."""
    OUT = 220
    SS = 4
    S = OUT * SS
    cx, cy = S // 2, S // 2

    if action_id == "statistics":
        img = _draw_square_tile_base(S, (22, 134, 72), (68, 224, 136))
    elif action_id == "feedback":
        img = _draw_square_tile_base(S, (22, 112, 196), (72, 182, 248))
    elif action_id == "paywall":
        img = _draw_square_tile_base(S, (206, 118, 16), (255, 196, 54))
    elif action_id == "roles":
        img = _draw_square_tile_base(S, (44, 68, 188), (104, 146, 255))
    else:
        img = _draw_square_tile_base(S, (128, 42, 186), (214, 98, 255))

    fg = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(fg)
    WHITE = (255, 255, 255, 250)
    ACC = (255, 232, 135, 255)

    if action_id == "statistics":
        cols = [(-138, 56), (-46, 114), (46, 84), (138, 174)]
        base_y = cy + 160
        for bx, h in cols:
            d.rounded_rectangle([cx + bx - 28, base_y - h, cx + bx + 28, base_y], radius=14, fill=WHITE)
        pts = [(cx - 138, base_y - 90), (cx - 46, base_y - 150), (cx + 46, base_y - 120), (cx + 138, base_y - 210)]
        d.line(pts, fill=ACC, width=18, joint="curve")
        for px, py in pts:
            d.ellipse([px - 22, py - 22, px + 22, py + 22], fill=ACC, outline=(22, 110, 62, 255), width=7)

    elif action_id == "feedback":
        d.rounded_rectangle([cx - 188, cy - 132, cx + 188, cy + 112], radius=38, fill=WHITE)
        d.polygon([(cx - 110, cy + 106), (cx - 148, cy + 178), (cx - 46, cy + 106)], fill=WHITE)
        for ox in (-74, 0, 74):
            d.ellipse([cx + ox - 20, cy - 30, cx + ox + 20, cy + 10], fill=(22, 112, 196, 255))

    elif action_id == "paywall":
        crown = [
            (cx - 178, cy + 92),
            (cx - 192, cy - 72),
            (cx - 76, cy + 10),
            (cx, cy - 130),
            (cx + 76, cy + 10),
            (cx + 192, cy - 72),
            (cx + 178, cy + 92),
        ]
        d.polygon(crown, fill=WHITE)
        d.rounded_rectangle([cx - 178, cy + 114, cx + 178, cy + 154], radius=16, fill=ACC)

    elif action_id == "roles":
        shield = [
            (cx, cy - 190),
            (cx + 162, cy - 132),
            (cx + 148, cy + 36),
            (cx, cy + 195),
            (cx - 148, cy + 36),
            (cx - 162, cy - 132),
        ]
        d.polygon(shield, fill=WHITE)
        # Силуэт администратора внутри щита
        d.ellipse([cx - 44, cy - 92, cx + 44, cy - 4], fill=(44, 68, 188, 255))
        d.pieslice([cx - 82, cy + 10, cx + 82, cy + 146], start=180, end=360, fill=(44, 68, 188, 255))


    else:
        d.rounded_rectangle([cx - 196, cy - 126, cx + 196, cy + 126], radius=38, fill=WHITE)
        d.ellipse([cx - 230, cy - 40, cx - 160, cy + 40], fill=(155, 58, 210, 255))
        d.ellipse([cx + 160, cy - 40, cx + 230, cy + 40], fill=(155, 58, 210, 255))
        for y in range(cy - 92, cy + 95, 38):
            d.line([(cx + 58, y), (cx + 58, y + 18)], fill=(128, 42, 186, 255), width=12)
        sx, sy = cx - 50, cy
        pts = []
        for i in range(10):
            r = 68 if i % 2 == 0 else 28
            ang = math.radians(-90 + i * 36)
            pts.append((sx + r * math.cos(ang), sy + r * math.sin(ang)))
        d.polygon(pts, fill=(148, 46, 206, 255))

    img = Image.alpha_composite(img, fg)
    return img.resize((OUT, OUT), Image.Resampling.LANCZOS)


def save_admin_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    panel_dark, panel_meta = generate_admin_panel_png(theme="dark")
    panel_green, _ = generate_admin_panel_png(theme="green")
    panel_light, _ = generate_admin_panel_png(theme="light")

    parser_ids = [
        "amdm", "mytabs", "accord_pro", "akkordus", "muzland",
        "chordie", "fivelad", "domhve", "akkordov",
    ]
    parsers_b64 = {pid: generate_parser_icon_png(pid) for pid in parser_ids}
    actions_b64 = {
        aid: generate_action_icon_png(aid)
        for aid in ("statistics", "promocodes", "feedback", "paywall", "roles")
    }

    def to_b64(img):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    out_path = os.path.join(OUTPUT_DIR, "admin_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""HD-текстуры консоли админки, иконок парсеров и действий."""\n\n')
        f.write(f"ADMIN_PANEL_META = {repr(panel_meta)}\n\n")
        f.write(f'PANEL_DARK_B64 = "{to_b64(panel_dark)}"\n')
        f.write(f'PANEL_GREEN_B64 = "{to_b64(panel_green)}"\n')
        f.write(f'PANEL_LIGHT_B64 = "{to_b64(panel_light)}"\n\n')
        f.write("PARSERS_ICONS_B64 = {\n")
        for pid, img in parsers_b64.items():
            f.write(f'    "{pid}": "{to_b64(img)}",\n')
        f.write("}\n\n")
        f.write("ACTIONS_ICONS_B64 = {\n")
        for aid, img in actions_b64.items():
            f.write(f'    "{aid}": "{to_b64(img)}",\n')
        f.write("}\n")

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import admin_assets\n")

    print(f"[OK] Сгенерированы 4x SSAA ассеты админки: {out_path}")


if __name__ == "__main__":
    save_admin_assets()