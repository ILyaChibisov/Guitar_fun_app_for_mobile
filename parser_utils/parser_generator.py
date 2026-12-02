# parser_utils/parser_generator.py
import base64
import io
import os
from PIL import Image, ImageDraw, ImageFilter

from metronome_utils.fader_generator import _add_brushed_metal_grain
from songs_alfa_utils.card_generator import _stylize_metallic_sprite

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "parser")


def _draw_screw(draw, sx, sy, r=8, light_theme=False):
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
    half = max(4, r // 2)
    draw.line([(sx - half, sy), (sx + half, sy)], fill=slot_col, width=2)
    draw.line([(sx, sy - half), (sx, sy + half)], fill=slot_col, width=2)


def generate_rack_box_png(W, H, theme="dark", bay_pad_x=38, bay_pad_y=14, radius=28, dividers=0):
    """Генерирует рэковую панель с винтами, утопленной нишей и опциональными перегородками."""
    light_theme = theme == "light"
    green_theme = theme == "green"
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    pad = 4
    x1, y1 = pad, pad
    x2, y2 = W - pad, H - pad

    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    p_draw = ImageDraw.Draw(plate)
    for y in range(y1, y2 + 1):
        t = (y - y1) / max(1, (y2 - y1))
        if light_theme:
            v = int(228 - 32 * t)
            col = (v, v + 2, v + 4, 252)
        else:
            v = int(74 - 38 * t)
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
        outline=(255, 255, 255, 190 if light_theme else 85),
        width=2,
    )
    bv_draw.rounded_rectangle(
        [x1 + 2, y1 + 2, x2 - 2, y2 - 2],
        radius=radius - 2,
        outline=(0, 0, 0, 60 if light_theme else 170),
        width=2,
    )
    canvas.paste(Image.alpha_composite(canvas, bevel), (0, 0), mask)

    bay_x1, bay_y1 = x1 + bay_pad_x, y1 + bay_pad_y
    bay_x2, bay_y2 = x2 - bay_pad_x, y2 - bay_pad_y
    bay_r = max(14, radius - 10)

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [bay_x1 - 2, bay_y1 - 1, bay_x2 + 2, bay_y2 + 3],
        radius=bay_r + 2,
        outline=(255, 255, 255, 160 if light_theme else 48),
        width=2,
    )

    bay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    b_draw = ImageDraw.Draw(bay)
    if light_theme:
        bay_fill = (228, 233, 236, 255)
        shadow_alpha = 110
    elif green_theme:
        bay_fill = (22, 26, 29, 248)
        shadow_alpha = 220
    else:
        bay_fill = (14, 16, 20, 255)
        shadow_alpha = 238

    b_draw.rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=bay_fill)
    bay_sh = Image.new("RGBA", (W, H), (0, 0, 0, shadow_alpha))
    ImageDraw.Draw(bay_sh).rounded_rectangle(
        [bay_x1 + 3, bay_y1 + 6, bay_x2 - 2, bay_y2 + 5], radius=bay_r, fill=(0, 0, 0, 0)
    )
    bay.alpha_composite(bay_sh.filter(ImageFilter.GaussianBlur(radius=6)))

    bay_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(bay_mask).rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=255)
    canvas.paste(bay, (0, 0), bay_mask)

    # Вертикальные перегородки внутри ниши (как на аппаратном контроллере)
    if dividers > 0:
        draw = ImageDraw.Draw(canvas)
        bay_w = bay_x2 - bay_x1
        for i in range(1, dividers + 1):
            dx = int(bay_x1 + bay_w * (i / (dividers + 1)))
            draw.line([(dx - 2, bay_y1 + 4), (dx - 2, bay_y2 - 4)], fill=(0, 0, 0, 175), width=2)
            draw.line([(dx, bay_y1 + 4), (dx, bay_y2 - 4)], fill=(70, 76, 82, 245) if not light_theme else (185, 192, 198, 245), width=2)
            draw.line([(dx + 2, bay_y1 + 4), (dx + 2, bay_y2 - 4)], fill=(255, 255, 255, 45 if not light_theme else 140), width=1)

    draw = ImageDraw.Draw(canvas)
    screw_x_l = x1 + bay_pad_x // 2
    screw_x_r = x2 - bay_pad_x // 2
    screw_y_t = y1 + max(22, bay_pad_y + 10)
    screw_y_b = y2 - max(22, bay_pad_y + 10)
    for sx, sy in [
        (screw_x_l, screw_y_t),
        (screw_x_r, screw_y_t),
        (screw_x_l, screw_y_b),
        (screw_x_r, screw_y_b),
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


def generate_control_icon_png(kind="play"):
    """Генерирует 4x SSAA металлическую иконку Play или Stop для аппаратных клавиш."""
    OUT = 128
    SS = 4
    S = OUT * SS
    cx, cy = S // 2, S // 2
    W = (255, 255, 255, 255)

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    if kind == "play":
        pts = [(cx - 110, cy - 140), (cx + 155, cy), (cx - 110, cy + 140)]
        d.polygon(pts, fill=W)
    else:
        d.rounded_rectangle([cx - 120, cy - 120, cx + 120, cy + 120], radius=24, fill=W)

    mask_hi = canvas.split()[3]
    metal_dark = _stylize_metallic_sprite(mask_hi, light_theme=False).resize((OUT, OUT), Image.LANCZOS)
    metal_light = _stylize_metallic_sprite(mask_hi, light_theme=True).resize((OUT, OUT), Image.LANCZOS)
    glow_mask = canvas.resize((OUT, OUT), Image.LANCZOS)
    return metal_dark, metal_light, glow_mask


def generate_guitar_smile_png():
    """Генерирует 4x SSAA фирменный гитарный смайл-маскот слева в карточке последней песни."""
    OUT = 160
    SS = 4
    S = OUT * SS
    cx, cy = S // 2, S // 2

    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    INK = (14, 18, 22, 255)
    GOLD = (248, 206, 54, 255)
    GOLD_HI = (255, 236, 128, 255)
    GOLD_SH = (218, 162, 28, 255)

    r_face = 248
    d.ellipse([cx - r_face, cy - r_face + 12, cx + r_face, cy + r_face + 12], fill=(0, 0, 0, 145))
    d.ellipse([cx - r_face, cy - r_face, cx + r_face, cy + r_face], fill=GOLD, outline=INK, width=18)

    d.pieslice([cx - 228, cy - 180, cx + 228, cy + 232], start=15, end=165, fill=GOLD_SH)
    d.ellipse([cx - 216, cy - 220, cx + 216, cy + 165], fill=GOLD)
    d.pieslice([cx - 185, cy - 218, cx + 185, cy - 30], start=195, end=345, fill=GOLD_HI)

    d.rounded_rectangle([cx - 165, cy - 82, cx - 24, cy + 4], radius=24, fill=(24, 30, 38, 255), outline=INK, width=12)
    d.rounded_rectangle([cx + 24, cy - 82, cx + 165, cy + 4], radius=24, fill=(24, 30, 38, 255), outline=INK, width=12)
    d.line([(cx - 24, cy - 48), (cx + 24, cy - 48)], fill=INK, width=14)
    d.line([(cx - 135, cy - 60), (cx - 102, cy - 22)], fill=(72, 245, 148, 235), width=10)
    d.line([(cx + 54, cy - 60), (cx + 87, cy - 22)], fill=(72, 245, 148, 235), width=10)

    d.pieslice([cx - 118, cy - 12, cx + 118, cy + 158], start=10, end=170, fill=(224, 62, 74, 255), outline=INK, width=14)
    d.pieslice([cx - 98, cy + 8, cx + 98, cy + 92], start=15, end=165, fill=(252, 253, 255, 255))
    d.pieslice([cx - 118, cy - 12, cx + 118, cy + 158], start=10, end=170, outline=INK, width=14)

    g = Image.new("L", (S, S), 0)
    gd = ImageDraw.Draw(g)
    gx, gy = cx + 158, cy + 138
    gd.ellipse([gx - 68, gy - 44, gx + 12, gy + 44], fill=255)
    gd.ellipse([gx - 4, gy - 34, gx + 54, gy + 34], fill=255)
    gd.rectangle([gx + 44, gy - 12, gx + 125, gy + 12], fill=255)
    g_rot = g.rotate(35, resample=Image.BICUBIC, center=(gx, gy))
    g_out = g_rot.filter(ImageFilter.MaxFilter(19))
    img.paste(Image.new("RGBA", (S, S), INK), (0, 0), g_out)
    img.paste(Image.new("RGBA", (S, S), (64, 236, 134, 255)), (0, 0), g_rot)

    return img.resize((OUT, OUT), Image.Resampling.LANCZOS)


def generate_status_badge_smile_png(kind="new"):
    """
    Генерирует 4x SSAA цветной смайл-индикатор статуса справа в карточке песни:
      - 'new' (зелёный) — счастливый смайл с галочкой
      - 'dup' (жёлто-оранжевый) — подмигивающий смайл с восклицательным знаком
      - 'err' (красный) — расстроенный смайл с крестиком
    """
    OUT = 144
    SS = 4
    S = OUT * SS
    cx, cy = S // 2, S // 2

    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    INK = (14, 18, 22, 255)

    if kind == "new":
        base, hi, sh, badge_col = (44, 218, 112, 255), (126, 252, 174, 255), (24, 168, 82, 255), (34, 235, 118, 255)
    elif kind == "dup":
        base, hi, sh, badge_col = (246, 182, 34, 255), (255, 222, 112, 255), (206, 136, 16, 255), (255, 194, 42, 255)
    else:
        base, hi, sh, badge_col = (236, 68, 72, 255), (255, 134, 138, 255), (184, 38, 42, 255), (248, 74, 78, 255)

    r_face = 224
    # Круглое лицо-смайл с объёмом и бликом
    d.ellipse([cx - r_face, cy - r_face + 10, cx + r_face, cy + r_face + 10], fill=(0, 0, 0, 145))
    d.ellipse([cx - r_face, cy - r_face, cx + r_face, cy + r_face], fill=base, outline=INK, width=16)
    d.pieslice([cx - 204, cy - 160, cx + 204, cy + 208], start=15, end=165, fill=sh)
    d.ellipse([cx - 194, cy - 198, cx + 194, cy + 148], fill=base)
    d.pieslice([cx - 165, cy - 196, cx + 165, cy - 28], start=195, end=345, fill=hi)

    if kind == "new":
        # Счастливые прищуренные глазки-дуги и широкая улыбка
        d.arc([cx - 118, cy - 92, cx - 38, cy - 18], start=190, end=350, fill=INK, width=18)
        d.arc([cx + 38, cy - 92, cx + 118, cy - 18], start=190, end=350, fill=INK, width=18)
        d.arc([cx - 104, cy - 20, cx + 104, cy + 118], start=15, end=165, fill=INK, width=20)
    elif kind == "dup":
        # Удивлённый / повторный смайл: один глаз круглый, второй прищурен + волнистый рот
        d.ellipse([cx - 104, cy - 82, cx - 48, cy - 26], fill=INK)
        d.ellipse([cx - 92, cy - 72, cx - 72, cy - 52], fill=(255, 255, 255, 255))
        d.line([(cx + 42, cy - 54), (cx + 106, cy - 54)], fill=INK, width=18)
        d.line([(cx - 82, cy + 44), (cx + 82, cy + 44)], fill=INK, width=20)
    else:
        # Ошибка: глазки-крестики X_X и грустная дуга рта
        for ex in (cx - 76, cx + 76):
            ey = cy - 54
            d.line([(ex - 28, ey - 28), (ex + 28, ey + 28)], fill=INK, width=18)
            d.line([(ex + 28, ey - 28), (ex - 28, ey + 28)], fill=INK, width=18)
        d.arc([cx - 96, cy + 28, cx + 96, cy + 150], start=195, end=345, fill=INK, width=20)

    # Мини-медальон со знаком (галочка / ! / крестик) в правом нижнем углу смайла
    bx, by, br = cx + 148, cy + 148, 86
    d.ellipse([bx - br, by - br, bx + br, by + br], fill=(18, 22, 26, 255), outline=badge_col, width=14)
    if kind == "new":
        d.line([(bx - 38, by + 2), (bx - 10, by + 32), (bx + 42, by - 28)], fill=badge_col, width=18)
    elif kind == "dup":
        d.line([(bx, by - 40), (bx, by + 10)], fill=badge_col, width=18)
        d.ellipse([bx - 10, by + 26, bx + 10, by + 46], fill=badge_col)
    else:
        d.line([(bx - 30, by - 30), (bx + 30, by + 30)], fill=badge_col, width=18)
        d.line([(bx + 30, by - 30), (bx - 30, by + 30)], fill=badge_col, width=18)

    return img.resize((OUT, OUT), Image.Resampling.LANCZOS)


def save_parser_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    cfg_dark, cfg_meta = generate_rack_box_png(960, 300, theme="dark", dividers=0)
    cfg_green, _ = generate_rack_box_png(960, 300, theme="green", dividers=0)
    cfg_light, _ = generate_rack_box_png(960, 300, theme="light", dividers=0)

    # Панель управления с 1 центральной металлической перегородкой (как на контроллере)
    ctrl_dark, ctrl_meta = generate_rack_box_png(960, 152, theme="dark", dividers=1)
    ctrl_green, _ = generate_rack_box_png(960, 152, theme="green", dividers=1)
    ctrl_light, _ = generate_rack_box_png(960, 152, theme="light", dividers=1)

    # Единое табло статистики с 3 вертикальными перегородками (4 секции)
    stat_dark, stat_meta = generate_rack_box_png(960, 184, theme="dark", dividers=3)
    stat_green, _ = generate_rack_box_png(960, 184, theme="green", dividers=3)
    stat_light, _ = generate_rack_box_png(960, 184, theme="light", dividers=3)

    song_dark, song_meta = generate_rack_box_png(960, 148, theme="dark", dividers=0)
    song_green, _ = generate_rack_box_png(960, 148, theme="green", dividers=0)
    song_light, _ = generate_rack_box_png(960, 148, theme="light", dividers=0)

    play_d, play_l, play_m = generate_control_icon_png("play")
    stop_d, stop_l, stop_m = generate_control_icon_png("stop")

    smile_img = generate_guitar_smile_png()
    badge_new = generate_status_badge_smile_png("new")
    badge_dup = generate_status_badge_smile_png("dup")
    badge_err = generate_status_badge_smile_png("err")

    def to_b64(img):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    out_path = os.path.join(OUTPUT_DIR, "parser_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""HD-текстуры студийных панелей парсера, аппаратных иконок и смайлов."""\n\n')
        f.write(f"CFG_META = {repr(cfg_meta)}\n")
        f.write(f"CTRL_META = {repr(ctrl_meta)}\n")
        f.write(f"STAT_META = {repr(stat_meta)}\n")
        f.write(f"SONG_META = {repr(song_meta)}\n\n")
        f.write(f'CFG_DARK_B64 = "{to_b64(cfg_dark)}"\n')
        f.write(f'CFG_GREEN_B64 = "{to_b64(cfg_green)}"\n')
        f.write(f'CFG_LIGHT_B64 = "{to_b64(cfg_light)}"\n\n')
        f.write(f'CTRL_DARK_B64 = "{to_b64(ctrl_dark)}"\n')
        f.write(f'CTRL_GREEN_B64 = "{to_b64(ctrl_green)}"\n')
        f.write(f'CTRL_LIGHT_B64 = "{to_b64(ctrl_light)}"\n\n')
        f.write(f'STAT_DARK_B64 = "{to_b64(stat_dark)}"\n')
        f.write(f'STAT_GREEN_B64 = "{to_b64(stat_green)}"\n')
        f.write(f'STAT_LIGHT_B64 = "{to_b64(stat_light)}"\n\n')
        f.write(f'SONG_DARK_B64 = "{to_b64(song_dark)}"\n')
        f.write(f'SONG_GREEN_B64 = "{to_b64(song_green)}"\n')
        f.write(f'SONG_LIGHT_B64 = "{to_b64(song_light)}"\n\n')
        f.write(f'PLAY_DARK_B64 = "{to_b64(play_d)}"\n')
        f.write(f'PLAY_LIGHT_B64 = "{to_b64(play_l)}"\n')
        f.write(f'PLAY_MASK_B64 = "{to_b64(play_m)}"\n\n')
        f.write(f'STOP_DARK_B64 = "{to_b64(stop_d)}"\n')
        f.write(f'STOP_LIGHT_B64 = "{to_b64(stop_l)}"\n')
        f.write(f'STOP_MASK_B64 = "{to_b64(stop_m)}"\n\n')
        f.write(f'SMILE_ICON_B64 = "{to_b64(smile_img)}"\n')
        f.write(f'BADGE_NEW_B64 = "{to_b64(badge_new)}"\n')
        f.write(f'BADGE_DUP_B64 = "{to_b64(badge_dup)}"\n')
        f.write(f'BADGE_ERR_B64 = "{to_b64(badge_err)}"\n')

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import parser_assets\n")

    print(f"[OK] Сгенерированы обновлённые ассеты парсеров: {out_path}")


if __name__ == "__main__":
    save_parser_assets()