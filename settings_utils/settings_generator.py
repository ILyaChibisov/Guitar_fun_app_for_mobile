# settings_utils/settings_generator.py
import base64
import io
import math
import os
import random
from PIL import Image, ImageChops, ImageDraw, ImageFilter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "settings")


def _add_brushed_metal_grain(img, x1, y1, x2, y2, strength=4):
    """Горизонтальная шлифовка алюминия."""
    rng = random.Random(314)
    grain = Image.new("RGBA", img.size, (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(grain)
    for y in range(y1, y2 + 1):
        delta = rng.randint(-strength, strength)
        if delta > 0:
            g_draw.line([(x1, y), (x2, y)], fill=(255, 255, 255, delta))
        elif delta < 0:
            g_draw.line([(x1, y), (x2, y)], fill=(0, 0, 0, -delta))
    return Image.alpha_composite(img, grain)


def _draw_screw(draw, sx, sy, r=9, light_theme=False):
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
    half = max(4, r // 2)
    draw.line([(sx - half, sy), (sx + half, sy)], fill=slot_col, width=2)
    draw.line([(sx, sy - half), (sx, sy + half)], fill=slot_col, width=2)


def generate_settings_panel_png(theme="dark"):
    """Генерирует единую студийную рэковую панель 960x1040 для экрана настроек."""
    W, H = 960, 1040
    light_theme = theme == "light"
    green_theme = theme == "green"
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    pad = 8
    x1, y1 = pad, pad
    x2, y2 = W - pad, H - pad
    radius = 36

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
        width=2,
    )
    bv_draw.rounded_rectangle(
        [x1 + 2, y1 + 2, x2 - 2, y2 - 2],
        radius=radius - 2,
        outline=(0, 0, 0, 60 if light_theme else 175),
        width=2,
    )
    canvas.paste(Image.alpha_composite(canvas, bevel), (0, 0), mask)

    # 3. Единая утопленная ниша
    bay_x1, bay_y1 = x1 + 42, y1 + 22
    bay_x2, bay_y2 = x2 - 42, y2 - 22
    bay_r = 24

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [bay_x1 - 2, bay_y1 - 1, bay_x2 + 2, bay_y2 + 3],
        radius=bay_r + 2,
        outline=(255, 255, 255, 165 if light_theme else 50),
        width=2,
    )

    bay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    b_draw = ImageDraw.Draw(bay)
    if light_theme:
        bay_fill = (232, 236, 238, 255)
        shadow_alpha = 110
    elif green_theme:
        bay_fill = (18, 24, 22, 248)
        shadow_alpha = 225
    else:
        bay_fill = (14, 16, 20, 255)
        shadow_alpha = 240

    b_draw.rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=bay_fill)
    bay_sh = Image.new("RGBA", (W, H), (0, 0, 0, shadow_alpha))
    ImageDraw.Draw(bay_sh).rounded_rectangle(
        [bay_x1 + 4, bay_y1 + 8, bay_x2 - 2, bay_y2 + 6], radius=bay_r, fill=(0, 0, 0, 0)
    )
    bay.alpha_composite(bay_sh.filter(ImageFilter.GaussianBlur(radius=7)))

    bay_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(bay_mask).rounded_rectangle([bay_x1, bay_y1, bay_x2, bay_y2], radius=bay_r, fill=255)
    canvas.paste(bay, (0, 0), bay_mask)

    # 4. Четыре аппаратных винта по углам стоек
    for sx, sy in [
        (x1 + 21, y1 + 30),
        (x2 - 21, y1 + 30),
        (x1 + 21, y2 - 30),
        (x2 - 21, y2 - 30),
    ]:
        _draw_screw(draw, sx, sy, r=10, light_theme=light_theme)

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


def generate_theme_icon_png(theme_id):
    """Генерирует 4x SSAA объёмную иконку для кнопки выбора темы (green, light, dark)."""
    OUT = 160
    SS = 4
    S = OUT * SS
    cx, cy = S // 2, S // 2

    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    if theme_id == "green":
        # Изумрудный медиатор с гитарной струной и бликом
        pts = [
            (cx, cy - 210),
            (cx + 185, cy - 110),
            (cx + 165, cy + 75),
            (cx, cy + 225),
            (cx - 165, cy + 75),
            (cx - 185, cy - 110),
        ]
        # Тень
        d.polygon([(x, y + 14) for x, y in pts], fill=(5, 25, 14, 180))
        # Основное тело
        d.polygon(pts, fill=(32, 225, 110, 255), outline=(175, 255, 205, 255))
        # Внутренняя волна
        d.arc([cx - 130, cy - 120, cx + 130, cy + 140], start=20, end=160, fill=(235, 255, 245, 235), width=22)
        d.arc([cx - 85, cy - 75, cx + 85, cy + 95], start=25, end=155, fill=(235, 255, 245, 210), width=18)

    elif theme_id == "light":
        # Яркое золотисто-солнечное ядро с 8 лучами
        gold = (255, 198, 28, 255)
        core = (255, 224, 82, 255)
        r_sun = 104
        for i in range(8):
            ang = math.radians(i * 45)
            x1 = cx + (r_sun + 26) * math.cos(ang)
            y1 = cy + (r_sun + 26) * math.sin(ang)
            x2 = cx + (r_sun + 88) * math.cos(ang)
            y2 = cy + (r_sun + 88) * math.sin(ang)
            d.line([(x1, y1), (x2, y2)], fill=gold, width=28)
        d.ellipse([cx - r_sun, cy - r_sun + 10, cx + r_sun, cy + r_sun + 10], fill=(120, 80, 10, 130))
        d.ellipse([cx - r_sun, cy - r_sun, cx + r_sun, cy + r_sun], fill=gold, outline=core, width=10)

    else:
        # Тёмная тема: янтарно-оранжевый полумесяц и 2 звезды
        amber = (255, 138, 18, 255)
        bright = (255, 195, 95, 255)
        mask = Image.new("L", (S, S), 0)
        md = ImageDraw.Draw(mask)
        md.ellipse([cx - 180, cy - 180, cx + 140, cy + 140], fill=255)
        md.ellipse([cx - 85, cy - 220, cx + 215, cy + 80], fill=0)

        moon = Image.new("RGBA", (S, S), amber)
        img.paste(moon, (0, 0), mask)
        d = ImageDraw.Draw(img)
        # Звёздочки
        for sx, sy, sr in [(cx + 115, cy - 115, 28), (cx + 165, cy - 20, 18)]:
            d.polygon(
                [(sx, sy - sr), (sx + sr // 3, sy - sr // 3), (sx + sr, sy), (sx + sr // 3, sy + sr // 3),
                 (sx, sy + sr), (sx - sr // 3, sy + sr // 3), (sx - sr, sy), (sx - sr // 3, sy - sr // 3)],
                fill=bright,
            )

    return img.resize((OUT, OUT), Image.Resampling.LANCZOS)


def generate_guitar_avatar_png(idx):
    """Генерирует 12 уникальных студийных гитарных аватаров-медальонов 256x256 (4x SSAA)."""
    OUT = 256
    SS = 4
    S = OUT * SS
    cx, cy = S // 2, S // 2

    # 12 фирменных цветовых тем медальонов (как на референсе)
    palettes = [
        ((28, 128, 76), (62, 238, 142), (245, 210, 125)),    # 1. Изумруд + золотая акустика
        ((26, 86, 158), (74, 185, 255), (242, 246, 252)),    # 2. Синий кобальт + белый стратокастер
        ((158, 36, 48), (255, 96, 110), (255, 215, 110)),    # 3. Рубин + рок-гитара V
        ((168, 92, 22), (255, 174, 52), (42, 34, 30)),       # 4. Янтарный санбёрст + винтажная дека
        ((96, 44, 152), (186, 110, 255), (245, 248, 255)),   # 5. Ультрафиолет + студийные наушники
        ((22, 122, 134), (66, 232, 245), (255, 212, 92)),    # 6. Бирюза + виниловая пластинка
        ((142, 48, 96), (255, 108, 182), (245, 248, 252)),   # 7. Пурпур + гитарный медиатор с крыльями
        ((46, 112, 44), (132, 238, 96), (235, 185, 110)),    # 8. Лесной зелёный + укулеле
        ((156, 62, 28), (255, 136, 74), (248, 236, 210)),    # 9. Терракота + комбоусилитель
        ((42, 58, 86), (120, 172, 245), (255, 206, 84)),     # 10. Стальной синий + камертон и нота
        ((118, 92, 26), (245, 206, 74), (255, 250, 235)),    # 11. Золото + корона гитариста
        ((32, 98, 84), (72, 245, 198), (255, 142, 86)),      # 12. Неоновый нефрит + бас-гитара
    ]
    bg_dark, accent, item_col = palettes[(idx - 1) % len(palettes)]

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    # Внешнее металлическое кольцо медальона
    r_out = 468
    r_in = 414
    draw.ellipse([cx - r_out, cy - r_out + 12, cx + r_out, cy + r_out + 12], fill=(0, 0, 0, 165))
    draw.ellipse([cx - r_out, cy - r_out, cx + r_out, cy + r_out], fill=(78, 86, 94, 255), outline=(210, 222, 230, 220), width=8)
    draw.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], fill=(bg_dark[0], bg_dark[1], bg_dark[2], 255), outline=(accent[0], accent[1], accent[2], 240), width=10)

    # Внутренний градиентный блик
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([cx - 340, cy - 360, cx + 340, cy + 260], fill=(accent[0], accent[1], accent[2], 58))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=36))
    mask_in = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask_in).ellipse([cx - r_in + 6, cy - r_in + 6, cx + r_in - 6, cy + r_in - 6], fill=255)
    canvas.paste(Image.alpha_composite(canvas, glow), (0, 0), mask_in)
    draw = ImageDraw.Draw(canvas)

    # Уникальный музыкальный символ в центре для каждого из 12 аватаров
    dark_cut = (bg_dark[0], bg_dark[1], bg_dark[2], 255)
    kind = (idx - 1) % 6

    if kind in (0, 3):
        # Акустическая / винтажная гитара с декой и грифом
        g = Image.new("L", (S, S), 0)
        g_d = ImageDraw.Draw(g)
        g_d.ellipse([cx - 150, cy + 10, cx + 150, cy + 280], fill=255)
        g_d.ellipse([cx - 114, cy - 115, cx + 114, cy + 105], fill=255)
        g_d.rectangle([cx - 96, cy - 10, cx + 96, cy + 120], fill=255)
        g_d.ellipse([cx - 188, cy - 28, cx - 90, cy + 76], fill=0)
        g_d.ellipse([cx + 90, cy - 28, cx + 188, cy + 76], fill=0)
        g_d.rectangle([cx - 22, cy - 320, cx + 22, cy - 95], fill=255)
        g_d.rounded_rectangle([cx - 36, cy - 395, cx + 36, cy - 305], radius=14, fill=255)
        g_d.ellipse([cx - 46, cy - 42, cx + 46, cy + 48], fill=0)
        g_d.rounded_rectangle([cx - 68, cy + 152, cx + 68, cy + 178], radius=8, fill=0)
        g_rot = g.rotate(-32 if kind == 0 else 28, resample=Image.BICUBIC, center=(cx, cy))
        canvas.paste(Image.new("RGBA", (S, S), (0, 0, 0, 140)), (10, 14), g_rot)
        canvas.paste(Image.new("RGBA", (S, S), (*item_col, 255)), (0, 0), g_rot)

    elif kind == 1:
        # Электрогитара Stratocaster / Рок-дека
        g = Image.new("L", (S, S), 0)
        g_d = ImageDraw.Draw(g)
        g_d.ellipse([cx - 142, cy + 8, cx + 142, cy + 265], fill=255)
        g_d.polygon([(cx - 115, cy - 125), (cx - 45, cy - 60), (cx - 45, cy + 60), (cx - 125, cy + 40)], fill=255)
        g_d.polygon([(cx + 115, cy - 95), (cx + 45, cy - 45), (cx + 45, cy + 60), (cx + 125, cy + 40)], fill=255)
        g_d.rectangle([cx - 20, cy - 340, cx + 20, cy - 40], fill=255)
        g_d.polygon([(cx - 24, cy - 415), (cx + 42, cy - 375), (cx + 22, cy - 325), (cx - 24, cy - 325)], fill=255)
        for py in (cy + 30, cy + 85, cy + 140):
            g_d.rounded_rectangle([cx - 56, py - 10, cx + 56, py + 10], radius=6, fill=0)
        g_rot = g.rotate(-35, resample=Image.BICUBIC, center=(cx, cy))
        canvas.paste(Image.new("RGBA", (S, S), (0, 0, 0, 140)), (10, 14), g_rot)
        canvas.paste(Image.new("RGBA", (S, S), (*item_col, 255)), (0, 0), g_rot)

    elif kind == 2:
        # Рок-гитара Flying V / Медиатор с молнией
        pts = [(cx, cy - 230), (cx + 210, cy - 115), (cx + 185, cy + 95), (cx, cy + 255), (cx - 185, cy + 95), (cx - 210, cy - 115)]
        draw.polygon([(x + 8, y + 12) for x, y in pts], fill=(0, 0, 0, 140))
        draw.polygon(pts, fill=(*item_col, 255))
        bolt = [(cx + 26, cy - 135), (cx - 64, cy + 12), (cx - 6, cy + 12), (cx - 32, cy + 145), (cx + 68, cy - 12), (cx + 8, cy - 12)]
        draw.polygon(bolt, fill=dark_cut)

    elif kind == 4:
        # Студийные наушники с волной эквалайзера
        draw.arc([cx - 210, cy - 215, cx + 210, cy + 185], start=180, end=360, fill=(*item_col, 255), width=38)
        draw.rounded_rectangle([cx - 235, cy - 30, cx - 155, cy + 150], radius=36, fill=(*item_col, 255))
        draw.rounded_rectangle([cx + 155, cy - 30, cx + 235, cy + 150], radius=36, fill=(*item_col, 255))
        for bx, bh in [(-75, 70), (-25, 125), (25, 95), (75, 60)]:
            draw.rounded_rectangle([cx + bx - 12, cy + 50 - bh, cx + bx + 12, cy + 50 + bh], radius=8, fill=(*accent, 255))

    else:
        # Виниловая пластинка с тонармом и нотой
        draw.ellipse([cx - 245, cy - 245, cx + 245, cy + 245], fill=(22, 26, 30, 255), outline=(*item_col, 255), width=14)
        for rr in (195, 155, 118):
            draw.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(95, 105, 115, 140), width=5)
        draw.ellipse([cx - 82, cy - 82, cx + 82, cy + 82], fill=(*item_col, 255))
        draw.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=dark_cut)

    return canvas.resize((OUT, OUT), Image.Resampling.LANCZOS)


def save_settings_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    panel_dark, panel_meta = generate_settings_panel_png(theme="dark")
    panel_green, _ = generate_settings_panel_png(theme="green")
    panel_light, _ = generate_settings_panel_png(theme="light")

    theme_icons = {tid: generate_theme_icon_png(tid) for tid in ("green", "light", "dark")}
    avatars = {f"studio_avatar_{i}": generate_guitar_avatar_png(i) for i in range(1, 13)}

    def to_b64(img):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    out_path = os.path.join(OUTPUT_DIR, "settings_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""HD-текстуры консоли настроек, иконок тем и 12 гитарных аватаров."""\n\n')
        f.write(f"SETTINGS_PANEL_META = {repr(panel_meta)}\n\n")
        f.write(f'PANEL_DARK_B64 = "{to_b64(panel_dark)}"\n')
        f.write(f'PANEL_GREEN_B64 = "{to_b64(panel_green)}"\n')
        f.write(f'PANEL_LIGHT_B64 = "{to_b64(panel_light)}"\n\n')
        f.write("THEME_ICONS_B64 = {\n")
        for tid, img in theme_icons.items():
            f.write(f'    "{tid}": "{to_b64(img)}",\n')
        f.write("}\n\n")
        f.write("AVATARS_B64 = {\n")
        for name, img in avatars.items():
            f.write(f'    "{name}": "{to_b64(img)}",\n')
        f.write("}\n")

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import flag_assets, settings_assets\n")

    print(f"[OK] Сгенерированы ассеты настроек и 12 аватаров: {out_path}")


if __name__ == "__main__":
    save_settings_assets()