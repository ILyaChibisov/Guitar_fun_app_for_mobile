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


def _bezier_points(p0, p1, p2, steps=28):
    """Квадратичная кривая Безье для плавных линий волос, деки и одежды."""
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0]
        y = mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    return pts


def _draw_styled_guitarist(idx, S):
    """Художественная 4x SSAA отрисовка 12 детализированных гитаристов с объёмом и бликами."""
    cx, cy = S // 2, S // 2
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    # 12 уникальных персонажей: внешность, одежда, фон медальона и гитара
    characters = [
        # 1. Акустический гитарист в тёплом кардигане
        {"bg1": (24, 96, 62), "bg2": (54, 186, 118), "skin": (248, 204, 174), "skin_sh": (222, 162, 134),
         "hair": (54, 38, 28), "hair_hi": (96, 68, 50), "cloth": (44, 62, 82), "cloth_hi": (68, 94, 122),
         "guitar": (226, 146, 54), "guitar_hi": (252, 196, 108), "g_type": "acoustic", "hair_s": "wave", "acc": None},
        # 2. Девушка-сонграйтер с рыжими волнами и классической гитарой
        {"bg1": (122, 46, 68), "bg2": (218, 98, 124), "skin": (252, 214, 190), "skin_sh": (228, 170, 148),
         "hair": (198, 72, 34), "hair_hi": (242, 124, 68), "cloth": (238, 236, 232), "cloth_hi": (255, 255, 255),
         "guitar": (214, 122, 48), "guitar_hi": (246, 174, 96), "g_type": "acoustic", "hair_s": "long_wave", "acc": None},
        # 3. Рок-гитарист в авиаторах с красной электрогитарой
        {"bg1": (132, 28, 36), "bg2": (228, 68, 78), "skin": (242, 194, 162), "skin_sh": (214, 152, 124),
         "hair": (28, 32, 38), "hair_hi": (66, 74, 88), "cloth": (34, 38, 44), "cloth_hi": (64, 70, 82),
         "guitar": (218, 38, 48), "guitar_hi": (255, 104, 114), "g_type": "electric", "hair_s": "quiff", "acc": "aviators"},
        # 4. Блюзмен в фетровой шляпе с санбёрст-гитарой
        {"bg1": (128, 72, 22), "bg2": (224, 144, 48), "skin": (198, 144, 108), "skin_sh": (164, 112, 82),
         "hair": (44, 36, 32), "hair_hi": (78, 64, 58), "cloth": (78, 52, 38), "cloth_hi": (114, 78, 58),
         "guitar": (212, 114, 32), "guitar_hi": (252, 188, 74), "g_type": "acoustic", "hair_s": "beard", "acc": "hat"},
        # 5. Студийный продюсер в наушниках с белым стратокастером
        {"bg1": (26, 78, 138), "bg2": (68, 162, 242), "skin": (246, 202, 172), "skin_sh": (218, 158, 132),
         "hair": (42, 48, 58), "hair_hi": (82, 92, 108), "cloth": (46, 136, 118), "cloth_hi": (78, 184, 162),
         "guitar": (236, 242, 248), "guitar_hi": (255, 255, 255), "g_type": "electric", "hair_s": "short", "acc": "headphones"},
        # 6. Девушка-инди с каре и мятной гитарой
        {"bg1": (22, 108, 112), "bg2": (64, 206, 212), "skin": (250, 210, 184), "skin_sh": (224, 164, 142),
         "hair": (64, 42, 86), "hair_hi": (112, 76, 148), "cloth": (242, 184, 68), "cloth_hi": (255, 218, 116),
         "guitar": (72, 212, 156), "guitar_hi": (146, 248, 204), "g_type": "acoustic", "hair_s": "bob", "acc": "glasses"},
        # 7. Блондин-серфер с бирюзовой электрогитарой
        {"bg1": (24, 98, 128), "bg2": (62, 188, 224), "skin": (244, 196, 162), "skin_sh": (216, 154, 122),
         "hair": (232, 188, 64), "hair_hi": (255, 228, 124), "cloth": (52, 92, 168), "cloth_hi": (84, 132, 218),
         "guitar": (44, 188, 204), "guitar_hi": (122, 236, 248), "g_type": "electric", "hair_s": "wave", "acc": None},
        # 8. Рокер в бандане с чёрной гитарой
        {"bg1": (74, 38, 118), "bg2": (154, 86, 224), "skin": (240, 192, 160), "skin_sh": (212, 150, 122),
         "hair": (38, 34, 36), "hair_hi": (76, 68, 72), "cloth": (44, 46, 54), "cloth_hi": (78, 82, 96),
         "guitar": (48, 54, 64), "guitar_hi": (108, 118, 136), "g_type": "electric", "hair_s": "long_wave", "acc": "bandana"},
        # 9. Джаз-гитарист в круглых очках с золотой полуакустикой
        {"bg1": (108, 82, 24), "bg2": (212, 168, 56), "skin": (234, 182, 148), "skin_sh": (204, 140, 110),
         "hair": (136, 144, 154), "hair_hi": (196, 204, 214), "cloth": (92, 54, 116), "cloth_hi": (132, 82, 164),
         "guitar": (236, 178, 46), "guitar_hi": (255, 222, 112), "g_type": "acoustic", "hair_s": "short", "acc": "glasses"},
        # 10. Фолк-девушка с косичками и тёплой гитарой
        {"bg1": (44, 102, 42), "bg2": (108, 198, 88), "skin": (250, 208, 182), "skin_sh": (224, 162, 140),
         "hair": (132, 76, 42), "hair_hi": (184, 114, 68), "cloth": (218, 92, 64), "cloth_hi": (246, 136, 106),
         "guitar": (218, 138, 62), "guitar_hi": (248, 188, 114), "g_type": "acoustic", "hair_s": "bob", "acc": None},
        # 11. Бас-гитарист в кепке с синим басом
        {"bg1": (34, 56, 98), "bg2": (78, 124, 198), "skin": (238, 188, 156), "skin_sh": (208, 146, 118),
         "hair": (52, 42, 36), "hair_hi": (92, 74, 64), "cloth": (188, 64, 54), "cloth_hi": (228, 102, 88),
         "guitar": (52, 118, 214), "guitar_hi": (116, 178, 255), "g_type": "electric", "hair_s": "short", "acc": "cap"},
        # 12. Сценический гитарист в зелёном пиджаке с изумрудной гитарой
        {"bg1": (18, 86, 72), "bg2": (48, 198, 158), "skin": (246, 202, 172), "skin_sh": (218, 158, 132),
         "hair": (36, 42, 48), "hair_hi": (78, 88, 102), "cloth": (32, 96, 78), "cloth_hi": (58, 148, 122),
         "guitar": (46, 196, 124), "guitar_hi": (124, 248, 186), "g_type": "electric", "hair_s": "quiff", "acc": "aviators"},
    ]
    p = characters[(idx - 1) % len(characters)]

    # 1. Круглый медальон с градиентным фоном и металлическим ободком
    r_out = 482
    r_in = 446
    bg_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bg_d = ImageDraw.Draw(bg_layer)
    for y in range(cy - r_in, cy + r_in):
        t = (y - (cy - r_in)) / max(1, 2 * r_in)
        r = int(p["bg1"][0] * (1 - t) + p["bg2"][0] * t)
        g = int(p["bg1"][1] * (1 - t) + p["bg2"][1] * t)
        b = int(p["bg1"][2] * (1 - t) + p["bg2"][2] * t)
        bg_d.line([(cx - r_in, y), (cx + r_in, y)], fill=(r, g, b, 255))

    # Мягкий световой блик сверху медальона
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([cx - 340, cy - 410, cx + 340, cy + 120], fill=(255, 255, 255, 52))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=34))
    bg_layer = Image.alpha_composite(bg_layer, glow)

    circle_mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(circle_mask).ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], fill=255)

    # Внешний металлический обод медальона
    rim_d = ImageDraw.Draw(canvas)
    rim_d.ellipse([cx - r_out, cy - r_out + 10, cx + r_out, cy + r_out + 10], fill=(0, 0, 0, 150))
    rim_d.ellipse([cx - r_out, cy - r_out, cx + r_out, cy + r_out], fill=(78, 88, 96, 255), outline=(218, 232, 240, 220), width=8)
    canvas.paste(bg_layer, (0, 0), circle_mask)

    # Слой персонажа, который будет аккуратно вписан внутрь круга медальона
    char_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(char_layer)

    INK = (24, 28, 34, 255)
    skin = (*p["skin"], 255)
    skin_sh = (*p["skin_sh"], 255)
    hair = (*p["hair"], 255)
    hair_hi = (*p["hair_hi"], 255)
    cloth = (*p["cloth"], 255)
    cloth_hi = (*p["cloth_hi"], 255)
    guitar = (*p["guitar"], 255)
    guitar_hi = (*p["guitar_hi"], 255)

    bx = cx - 26  # центр фигуры слегка влево, чтобы гриф гитары красиво уходил вправо

    # 2. Задние длинные волосы (для женских / длинноволосых образов)
    if p["hair_s"] == "long_wave":
        d.rounded_rectangle([bx - 196, cy - 340, bx + 168, cy + 165], radius=120, fill=hair, outline=INK, width=10)
        d.rounded_rectangle([bx - 168, cy - 310, bx - 92, cy + 115], radius=45, fill=hair_hi)
    elif p["hair_s"] == "bob":
        d.rounded_rectangle([bx - 188, cy - 340, bx + 166, cy - 20], radius=105, fill=hair, outline=INK, width=10)

    # 3. Плечи и одежда с объёмной светотенью
    torso_pts = (
        _bezier_points((bx - 275, cy + 430), (bx - 255, cy + 85), (bx - 88, cy + 48), 24)
        + [(bx + 88, cy + 48)]
        + _bezier_points((bx + 88, cy + 48), (bx + 255, cy + 85), (bx + 285, cy + 430), 24)
    )
    d.polygon(torso_pts, fill=cloth, outline=INK)
    d.line(torso_pts, fill=INK, width=10, joint="curve")
    # Световой блик на плече и воротнике
    d.pieslice([bx - 215, cy + 58, bx + 65, cy + 280], start=195, end=315, fill=cloth_hi)
    # V-образный или круглый вырез футболки
    d.pieslice([bx - 74, cy + 28, bx + 74, cy + 128], start=0, end=180, fill=skin_sh, outline=INK, width=8)

    # 4. Шея с мягкой тенью от подбородка
    d.rounded_rectangle([bx - 46, cy - 75, bx + 46, cy + 68], radius=24, fill=skin, outline=INK, width=9)
    d.pieslice([bx - 52, cy - 68, bx + 52, cy + 12], start=0, end=180, fill=skin_sh)

    # 5. Уши
    d.ellipse([bx - 166, cy - 210, bx - 108, cy - 132], fill=skin, outline=INK, width=8)
    d.ellipse([bx - 148, cy - 190, bx - 122, cy - 152], fill=skin_sh)
    d.ellipse([bx + 108, cy - 210, bx + 166, cy - 132], fill=skin, outline=INK, width=8)
    d.ellipse([bx + 122, cy - 190, bx + 148, cy - 152], fill=skin_sh)

    # 6. Овал лица с мягкой тенью по скуле и румянцем
    face_pts = (
        _bezier_points((bx - 132, cy - 235), (bx - 138, cy - 65), (bx, cy - 42), 24)
        + _bezier_points((bx, cy - 42), (bx + 138, cy - 65), (bx + 132, cy - 235), 24)
        + _bezier_points((bx + 132, cy - 235), (bx + 118, cy - 355), (bx, cy - 355), 18)
        + _bezier_points((bx, cy - 355), (bx - 118, cy - 355), (bx - 132, cy - 235), 18)
    )
    d.polygon(face_pts, fill=skin)
    # Мягкая тень вдоль правой скулы и подбородка
    d.pieslice([bx - 124, cy - 185, bx + 128, cy - 46], start=10, end=145, fill=skin_sh)
    d.ellipse([bx - 116, cy - 255, bx + 108, cy - 68], fill=skin)
    d.line(face_pts + [face_pts[0]], fill=INK, width=10, joint="curve")

    # Лёгкий здоровый румянец на щеках
    d.ellipse([bx - 96, cy - 154, bx - 54, cy - 132], fill=(242, 148, 138, 120))
    d.ellipse([bx + 54, cy - 154, bx + 96, cy - 132], fill=(242, 148, 138, 120))

    # 7. Детализированные черты лица: брови, живые глаза с бликами, аккуратный нос и улыбка
    # Брови
    d.line(_bezier_points((bx - 88, cy - 216), (bx - 62, cy - 230), (bx - 34, cy - 218), 12), fill=hair, width=10)
    d.line(_bezier_points((bx + 34, cy - 218), (bx + 62, cy - 230), (bx + 88, cy - 216), 12), fill=hair, width=10)
    # Глаза с белками, радужкой и белым бликом
    for ex in (bx - 58, bx + 58):
        ey = cy - 186
        d.ellipse([ex - 22, ey - 16, ex + 22, ey + 16], fill=(252, 253, 255, 255), outline=INK, width=5)
        d.ellipse([ex - 13, ey - 13, ex + 13, ey + 13], fill=(42, 54, 68, 255))
        d.ellipse([ex - 6, ey - 6, ex + 6, ey + 6], fill=INK)
        d.ellipse([ex - 9, ey - 9, ex - 2, ey - 2], fill=(255, 255, 255, 255))
    # Аккуратный нос (мягкая тень + контур)
    d.line([(bx - 2, cy - 184), (bx - 10, cy - 146), (bx + 6, cy - 142)], fill=skin_sh, width=8)
    d.line([(bx - 8, cy - 146), (bx + 6, cy - 142)], fill=INK, width=6)
    # Доброжелательная улыбка
    smile_pts = _bezier_points((bx - 34, cy - 108), (bx, cy - 86), (bx + 34, cy - 108), 16)
    d.line(smile_pts, fill=INK, width=7, joint="curve")

    # 8. Причёска и головные уборы с объёмными прядями и бликами
    hs = p["hair_s"]
    if hs == "quiff":
        hair_pts = (
            _bezier_points((bx - 138, cy - 225), (bx - 156, cy - 395), (bx + 24, cy - 412), 24)
            + _bezier_points((bx + 24, cy - 412), (bx + 158, cy - 405), (bx + 138, cy - 225), 24)
            + _bezier_points((bx + 138, cy - 225), (bx + 76, cy - 305), (bx - 24, cy - 285), 16)
            + _bezier_points((bx - 24, cy - 285), (bx - 96, cy - 305), (bx - 138, cy - 225), 16)
        )
        d.polygon(hair_pts, fill=hair)
        d.pieslice([bx - 92, cy - 388, bx + 98, cy - 292], start=190, end=350, fill=hair_hi)
        d.line(hair_pts + [hair_pts[0]], fill=INK, width=10, joint="curve")
    elif hs in ("wave", "long_wave", "bob"):
        hair_pts = (
            _bezier_points((bx - 144, cy - 205), (bx - 168, cy - 388), (bx, cy - 388), 24)
            + _bezier_points((bx, cy - 388), (bx + 168, cy - 388), (bx + 144, cy - 205), 24)
            + _bezier_points((bx + 144, cy - 205), (bx + 82, cy - 288), (bx + 8, cy - 266), 16)
            + _bezier_points((bx + 8, cy - 266), (bx - 78, cy - 292), (bx - 144, cy - 205), 16)
        )
        d.polygon(hair_pts, fill=hair)
        d.arc([bx - 108, cy - 365, bx + 108, cy - 275], start=200, end=340, fill=hair_hi, width=16)
        d.line(hair_pts + [hair_pts[0]], fill=INK, width=10, joint="curve")
    else:
        # Короткая стильная стрижка
        hair_pts = (
            _bezier_points((bx - 138, cy - 225), (bx - 145, cy - 382), (bx, cy - 382), 24)
            + _bezier_points((bx, cy - 382), (bx + 145, cy - 382), (bx + 138, cy - 225), 24)
            + _bezier_points((bx + 138, cy - 225), (bx + 68, cy - 295), (bx - 68, cy - 295), 16)
            + [(bx - 138, cy - 225)]
        )
        d.polygon(hair_pts, fill=hair)
        d.arc([bx - 96, cy - 362, bx + 96, cy - 285], start=200, end=340, fill=hair_hi, width=14)
        d.line(hair_pts + [hair_pts[0]], fill=INK, width=10, joint="curve")

    if hs == "beard":
        beard_pts = _bezier_points((bx - 118, cy - 155), (bx - 110, cy - 32), (bx, cy - 28), 20) + _bezier_points((bx, cy - 28), (bx + 110, cy - 32), (bx + 118, cy - 155), 20)
        d.polygon(beard_pts, fill=hair, outline=INK)
        d.line(beard_pts, fill=INK, width=8, joint="curve")
        d.line(smile_pts, fill=(245, 225, 215, 255), width=6, joint="curve")

    # Аксессуары (очки, авиаторы, наушники, шляпа, бандана, кепка)
    acc = p["acc"]
    if acc == "aviators":
        d.rounded_rectangle([bx - 102, cy - 208, bx - 16, cy - 156], radius=16, fill=(24, 34, 46, 235), outline=(218, 184, 84, 255), width=6)
        d.rounded_rectangle([bx + 16, cy - 208, bx + 102, cy - 156], radius=16, fill=(24, 34, 46, 235), outline=(218, 184, 84, 255), width=6)
        d.line([(bx - 16, cy - 192), (bx + 16, cy - 192)], fill=(218, 184, 84, 255), width=6)
        d.line([(bx - 84, cy - 196), (bx - 64, cy - 172)], fill=(140, 210, 255, 160), width=5)
        d.line([(bx + 34, cy - 196), (bx + 54, cy - 172)], fill=(140, 210, 255, 160), width=5)
    elif acc == "glasses":
        d.ellipse([bx - 96, cy - 216, bx - 20, cy - 152], outline=INK, width=7)
        d.ellipse([bx + 20, cy - 216, bx + 96, cy - 152], outline=INK, width=7)
        d.line([(bx - 20, cy - 186), (bx + 20, cy - 186)], fill=INK, width=7)
    elif acc == "headphones":
        d.arc([bx - 176, cy - 405, bx + 176, cy - 140], start=180, end=360, fill=(44, 52, 62, 255), width=22)
        d.rounded_rectangle([bx - 194, cy - 235, bx - 136, cy - 125], radius=24, fill=(58, 218, 146, 255), outline=INK, width=8)
        d.rounded_rectangle([bx + 136, cy - 235, bx + 194, cy - 125], radius=24, fill=(58, 218, 146, 255), outline=INK, width=8)
    elif acc == "hat":
        d.ellipse([bx - 220, cy - 308, bx + 220, cy - 246], fill=(64, 46, 36, 255), outline=INK, width=9)
        d.rounded_rectangle([bx - 134, cy - 415, bx + 134, cy - 274], radius=54, fill=(84, 62, 48, 255), outline=INK, width=9)
        d.rectangle([bx - 132, cy - 306, bx + 132, cy - 282], fill=(214, 142, 54, 255))
    elif acc == "bandana":
        d.polygon([(bx - 144, cy - 266), (bx + 144, cy - 266), (bx + 138, cy - 224), (bx - 138, cy - 224)], fill=(218, 48, 64, 255), outline=INK)
    elif acc == "cap":
        d.pieslice([bx - 146, cy - 392, bx + 146, cy - 210], start=180, end=360, fill=(42, 108, 198, 255), outline=INK, width=9)
        d.rounded_rectangle([bx - 30, cy - 294, bx + 205, cy - 260], radius=14, fill=(32, 86, 162, 255), outline=INK, width=8)

    # 9. ГИТАРА В РУКАХ МУЗЫКАНТА (наклонённая под естественным игровым углом -24°)
    g_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(g_layer)
    gx, gy = bx + 36, cy + 178

    if p["g_type"] == "acoustic":
        # Объёмная дека акустической гитары (восьмёрка + блик + розетка + бридж)
        body_mask = Image.new("L", (S, S), 0)
        bm = ImageDraw.Draw(body_mask)
        bm.ellipse([gx - 225, gy - 148, gx + 25, gy + 148], fill=255)
        bm.ellipse([gx - 20, gy - 112, gx + 175, gy + 112], fill=255)
        bm.polygon([(gx - 105, gy - 142), (gx + 85, gy - 110), (gx + 85, gy + 110), (gx - 105, gy + 142)], fill=255)
        outline_mask = body_mask.filter(ImageFilter.MaxFilter(19))
        gd.bitmap((0, 0), outline_mask, fill=INK)
        gd.bitmap((0, 0), body_mask, fill=guitar)
        # Верхний световой блик на лакированной деке
        gd.pieslice([gx - 205, gy - 134, gx + 15, gy + 60], start=195, end=330, fill=guitar_hi)
        # Бридж и розетка с декоративным кольцом
        gd.rounded_rectangle([gx - 148, gy - 58, gx - 122, gy + 58], radius=6, fill=(72, 42, 28, 255), outline=INK, width=5)
        gd.ellipse([gx + 18, gy - 54, gx + 122, gy + 54], fill=(32, 24, 20, 255), outline=guitar_hi, width=8)
        gd.ellipse([gx + 24, gy - 48, gx + 116, gy + 48], outline=INK, width=5)
    else:
        # Электрогитара с двумя рогами (Cutaway) и пикгардом
        body_mask = Image.new("L", (S, S), 0)
        bm = ImageDraw.Draw(body_mask)
        bm.ellipse([gx - 215, gy - 136, gx + 35, gy + 136], fill=255)
        bm.polygon([(gx - 60, gy - 125), (gx + 155, gy - 118), (gx + 125, gy - 45), (gx + 125, gy + 45), (gx + 155, gy + 108), (gx - 60, gy + 125)], fill=255)
        outline_mask = body_mask.filter(ImageFilter.MaxFilter(19))
        gd.bitmap((0, 0), outline_mask, fill=INK)
        gd.bitmap((0, 0), body_mask, fill=guitar)
        gd.pieslice([gx - 195, gy - 122, gx + 15, gy + 50], start=195, end=330, fill=guitar_hi)
        # Белый пикгард и звукосниматели
        gd.ellipse([gx - 45, gy - 82, gx + 115, gy + 82], fill=(246, 248, 252, 235), outline=INK, width=5)
        for px in (gx - 10, gx + 32, gx + 74):
            gd.rounded_rectangle([px - 10, gy - 42, px + 10, gy + 42], radius=4, fill=(36, 40, 48, 255))

    # Гриф, лады, голова грифа и 6 струн
    gd.rectangle([gx + 135, gy - 28, gx + 410, gy + 28], fill=(92, 54, 36, 255), outline=INK, width=8)
    for fx in range(gx + 175, gx + 395, 42):
        gd.line([(fx, gy - 24), (fx, gy + 24)], fill=(215, 222, 230, 255), width=4)
    head_pts = [(gx + 408, gy - 34), (gx + 498, gy - 22), (gx + 486, gy + 38), (gx + 408, gy + 32)]
    gd.polygon(head_pts, fill=guitar, outline=INK)
    gd.line(head_pts + [head_pts[0]], fill=INK, width=8, joint="curve")
    for sy in (-16, -8, 0, 8, 16):
        gd.line([(gx - 128, gy + sy), (gx + 408, gy + sy)], fill=(238, 244, 248, 220), width=3)

    # Поворачиваем гитару под естественным углом игры (-22°)
    g_rot = g_layer.rotate(22, resample=Image.Resampling.BICUBIC, center=(gx, gy))
    char_layer = Image.alpha_composite(char_layer, g_rot)

    # 10. Руки музыканта (правая рука над розеткой/датчиками, левая держит гриф)
    d = ImageDraw.Draw(char_layer)
    # Правая рука играет по струнам
    d.rounded_rectangle([bx - 165, cy + 95, bx - 95, cy + 215], radius=32, fill=skin, outline=INK, width=9)
    d.rounded_rectangle([bx - 155, cy + 168, bx - 12, cy + 228], radius=28, fill=skin, outline=INK, width=9)
    # Левая кисть обхватывает гриф справа сверху
    d.rounded_rectangle([bx + 195, cy + 48, bx + 258, cy + 114], radius=26, fill=skin, outline=INK, width=9)

    # Обрезаем персонажа строго по внутреннему кругу медальона
    canvas.paste(char_layer, (0, 0), circle_mask)

    # Тонкий внутренний кант медальона поверх
    ImageDraw.Draw(canvas).ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], outline=(255, 255, 255, 95), width=5)
    return canvas


def generate_guitar_avatar_png(idx=1):
    """Генерирует 12 художественных аватаров гитаристов 256x256 (4x SSAA -> 256x256)."""
    OUT = 256
    SS = 4
    S = OUT * SS  # 1024x1024
    img = _draw_styled_guitarist(idx, S)
    return img.resize((OUT, OUT), Image.Resampling.LANCZOS)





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