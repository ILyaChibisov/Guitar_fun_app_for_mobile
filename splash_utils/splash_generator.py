"""
Генератор 4x SSAA 3D-ассетов экрана загрузки в стиле логотипа GUITARFANS:
1. Центральная 3D-металлическая электрогитара с контурной обводкой (для круговой шкалы).
2. Объёмные 3D-надписи ЗАГРУЗКА / LOADING без тёмных квадратных плашек.
3. Нативный Android presplash.png (1080x1920), визуально совпадающий со SplashScreen.
"""

import base64
import io
import math
import os
import random
from PIL import Image, ImageChops, ImageDraw, ImageFilter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "splash")


def _img_to_b64(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def _add_brushed_metal_grain(img, strength=5):
    """Лёгкая горизонтальная микротекстура шлифованного металла."""
    w, h = img.size
    rng = random.Random(42)
    px = img.load()
    for y in range(h):
        delta = rng.randint(-strength, strength)
        for x in range(w):
            r, g, b, a = px[x, y]
            if a > 0:
                px[x, y] = (
                    max(0, min(255, r + delta)),
                    max(0, min(255, g + delta)),
                    max(0, min(255, b + delta)),
                    a,
                )
    return img


def generate_3d_guitar_icon_png(light_theme=False):
    """Генерирует центральную 3D-металлическую электрогитару в круге шкалы (4x SSAA)."""
    OUT = 256
    SS = 4
    S = OUT * SS
    W = (255, 255, 255, 255)
    T = (0, 0, 0, 0)

    raw = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(raw)

    cx, cy = S // 2, int(S * 0.62)

    # 1. Корпус электрогитары (Stratocaster-силуэт)
    d.ellipse([cx - 142, cy - 110, cx + 142, cy + 165], fill=W)
    d.ellipse([cx - 122, cy - 195, cx + 122, cy + 40], fill=W)

    # Верхний и нижний рога
    d.polygon([
        (cx - 122, cy - 120), (cx - 146, cy - 235),
        (cx - 102, cy - 255), (cx - 62, cy - 165),
    ], fill=W)
    d.polygon([
        (cx + 118, cy - 115), (cx + 142, cy - 210),
        (cx + 98, cy - 228), (cx + 62, cy - 155),
    ], fill=W)

    # Вырезы вокруг грифа
    d.ellipse([cx - 98, cy - 230, cx - 36, cy - 135], fill=T)
    d.ellipse([cx + 36, cy - 215, cx + 98, cy - 130], fill=T)

    # 2. Гриф и голова грифа с колками
    neck_w = 50
    neck_top = int(S * 0.14)
    d.rectangle([cx - neck_w // 2, neck_top, cx + neck_w // 2, cy - 125], fill=W)

    head_top = int(S * 0.04)
    d.polygon([
        (cx - 32, neck_top + 6),
        (cx - 42, head_top + 22),
        (cx + 22, head_top),
        (cx + 36, neck_top + 6),
    ], fill=W)
    for ky in (head_top + 32, head_top + 56, head_top + 80):
        d.ellipse([cx - 56, ky - 8, cx - 36, ky + 8], fill=W)

    # 3. Контурные вырезы пикгарда и звукоснимателей
    d.rounded_rectangle([cx - 46, cy - 92, cx + 46, cy - 68], radius=8, fill=T)
    d.rounded_rectangle([cx - 48, cy - 42, cx + 48, cy - 18], radius=8, fill=T)
    d.rounded_rectangle([cx - 52, cy + 12, cx + 52, cy + 40], radius=8, fill=T)

    # Струны вдоль грифа
    for sx in (-12, 0, 12):
        d.line([(cx + sx, neck_top + 12), (cx + sx, cy + 18)], fill=T, width=4)

    # Поворачиваем гитару под динамичным углом 34 градуса
    rotated = raw.rotate(-34, resample=Image.BICUBIC, center=(S // 2, S // 2))
    mask = rotated.split()[3]

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    # Мягкая глубокая тень
    shadow_alpha = mask.filter(ImageFilter.GaussianBlur(radius=18))
    shadow_layer = Image.new("RGBA", (S, S), (0, 0, 0, 120 if light_theme else 210))
    canvas.paste(shadow_layer, (0, 22), shadow_alpha)

    # 3D-экструзия
    extrude_col = (64, 72, 78, 240) if light_theme else (16, 20, 24, 255)
    for depth in range(16, 0, -1):
        layer = Image.new("RGBA", (S, S), extrude_col)
        canvas.paste(layer, (0, depth), mask)

    # Шлифованный металл лицевой грани
    face = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    f_draw = ImageDraw.Draw(face)
    for y in range(S):
        k = y / S
        if light_theme:
            v = int(135 - 45 * (k / 0.45)) if k < 0.45 else int(90 + 42 * ((k - 0.45) / 0.55))
            col = (v, v + 5, v + 8, 255)
        else:
            if k < 0.35:
                v = int(252 - 34 * (k / 0.35))
            elif k < 0.52:
                v = int(218 - 88 * ((k - 0.35) / 0.17))
            elif k < 0.78:
                v = int(130 + 62 * ((k - 0.52) / 0.26))
            else:
                v = int(192 - 38 * ((k - 0.78) / 0.22))
            col = (v, v + 3, v + 6, 255)
        f_draw.line([(0, y), (S, y)], fill=col)

    face = _add_brushed_metal_grain(face, strength=5)
    canvas.paste(face, (0, 0), mask)

    # Верхний световой блик на фаске
    shifted_down = Image.new("L", (S, S), 0)
    shifted_down.paste(mask, (0, 6))
    top_bevel = ImageChops.subtract(mask, shifted_down)
    bevel_layer = Image.new("RGBA", (S, S), (255, 255, 255, 210 if not light_theme else 170))
    canvas.paste(bevel_layer, (0, 0), top_bevel)

    final_img = canvas.resize((OUT, OUT), Image.LANCZOS)
    final_mask = mask.resize((OUT, OUT), Image.LANCZOS)
    return final_img, final_mask


def _draw_angled_block_text(draw, word, x0, y0, cw, ch, t, cut, fill=255):
    """Рисует чёткие 3D-гранёные буквы для ЗАГРУЗКА и LOADING в стиле слова GUITAR."""
    step = cw + int(cw * 0.24)
    mid_y = y0 + ch // 2

    def bar_h(x1, y1, x2, y2, c_tl=0, c_tr=0, c_bl=0, c_br=0):
        pts = [
            (x1 + c_tl, y1),
            (x2 - c_tr, y1),
            (x2, y1 + c_tr),
            (x2, y2 - c_br),
            (x2 - c_br, y2),
            (x1 + c_bl, y2),
            (x1, y2 - c_bl),
            (x1, y1 + c_tl),
        ]
        draw.polygon(pts, fill=fill)

    for idx, ch_let in enumerate(word):
        x = x0 + idx * step
        rx = x + cw
        by = y0 + ch
        mid_x = x + cw // 2
        ht = max(4, t // 2)

        if ch_let == "З":
            bar_h(x, y0, rx, y0 + t, c_tl=cut, c_tr=cut)
            bar_h(rx - t, y0, rx, mid_y + ht, c_tr=cut, c_br=cut)
            bar_h(x + int(cw * 0.26), mid_y - ht, rx, mid_y + ht, c_tl=cut // 2)
            bar_h(rx - t, mid_y - ht, rx, by, c_tr=cut, c_br=cut)
            bar_h(x, by - t, rx, by, c_bl=cut, c_br=cut)
        elif ch_let in ("А", "A"):
            bar_h(x, y0, rx, y0 + t, c_tl=cut, c_tr=cut)
            bar_h(x, y0, x + t, by, c_tl=cut)
            bar_h(rx - t, y0, rx, by, c_tr=cut)
            bar_h(x, mid_y - ht, rx, mid_y + ht)
        elif ch_let == "Г":
            bar_h(x, y0, rx, y0 + t, c_tl=cut, c_tr=cut)
            bar_h(x, y0, x + t, by, c_tl=cut)
        elif ch_let == "Р":
            bar_h(x, y0, x + t, by, c_tl=cut)
            bar_h(x, y0, rx, y0 + t, c_tl=cut, c_tr=cut)
            bar_h(rx - t, y0, rx, mid_y + ht, c_tr=cut, c_br=cut)
            bar_h(x, mid_y - ht, rx, mid_y + ht, c_br=cut)
        elif ch_let == "У":
            bar_h(x, y0, x + t, mid_y + ht, c_tl=cut, c_bl=cut)
            bar_h(rx - t, y0, rx, by, c_tr=cut, c_br=cut)
            bar_h(x, mid_y - ht, rx, mid_y + ht, c_bl=cut)
            bar_h(x, by - t, rx, by, c_bl=cut, c_br=cut)
        elif ch_let == "К":
            bar_h(x, y0, x + t, by, c_tl=cut)
            bar_h(x, mid_y - ht, mid_x + ht, mid_y + ht)
            diag_top = [(mid_x - ht, mid_y), (rx - t, y0), (rx, y0), (mid_x + ht, mid_y)]
            diag_bot = [(mid_x - ht, mid_y), (mid_x + ht, mid_y), (rx, by), (rx - t, by)]
            draw.polygon(diag_top, fill=fill)
            draw.polygon(diag_bot, fill=fill)
        elif ch_let == "L":
            bar_h(x, y0, x + t, by, c_tl=cut, c_bl=cut)
            bar_h(x, by - t, rx, by, c_bl=cut, c_br=cut)
        elif ch_let == "O":
            bar_h(x, y0, rx, y0 + t, c_tl=cut, c_tr=cut)
            bar_h(x, by - t, rx, by, c_bl=cut, c_br=cut)
            bar_h(x, y0, x + t, by, c_tl=cut, c_bl=cut)
            bar_h(rx - t, y0, rx, by, c_tr=cut, c_br=cut)
        elif ch_let == "D":
            bar_h(x, y0, x + t, by, c_tl=cut, c_bl=cut)
            bar_h(x, y0, rx, y0 + t, c_tl=cut, c_tr=cut)
            bar_h(x, by - t, rx, by, c_bl=cut, c_br=cut)
            bar_h(rx - t, y0, rx, by, c_tr=cut, c_br=cut)
        elif ch_let == "I":
            bar_h(mid_x - ht, y0, mid_x + ht, by, c_tl=cut // 2, c_tr=cut // 2, c_bl=cut // 2, c_br=cut // 2)
        elif ch_let == "N":
            bar_h(x, y0, x + t, by, c_tl=cut)
            bar_h(rx - t, y0, rx, by, c_br=cut)
            diag = [(x, y0), (x + t, y0), (rx, by), (rx - t, by)]
            draw.polygon(diag, fill=fill)
        elif ch_let == "G":
            bar_h(x, y0, rx, y0 + t, c_tl=cut, c_tr=cut)
            bar_h(x, y0, x + t, by, c_tl=cut, c_bl=cut)
            bar_h(x, by - t, rx, by, c_bl=cut, c_br=cut)
            bar_h(rx - t, mid_y, rx, by, c_tr=cut, c_br=cut)
            bar_h(mid_x, mid_y - ht, rx, mid_y + ht, c_tl=cut // 2)


def generate_3d_status_word_png(word, theme="green"):
    """Генерирует чистую 3D-металлическую надпись ЗАГРУЗКА / LOADING без фоновых плашек."""
    OUT_W, OUT_H = 760, 112
    SS = 2
    W, H = OUT_W * SS, OUT_H * SS
    light_theme = theme == "light"

    n_letters = len(word)
    cw = 88 if n_letters >= 8 else 98
    ch = 114
    t = 22
    cut = 16
    total_w = n_letters * cw + (n_letters - 1) * int(cw * 0.24)

    x0 = (W - total_w) // 2
    y0 = (H - ch) // 2 - 4

    mask = Image.new("L", (W, H), 0)
    m_draw = ImageDraw.Draw(mask)
    _draw_angled_block_text(m_draw, word, x0, y0, cw, ch, t, cut, fill=255)

    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    # 1. Мягкая тень только под буквами
    shadow_alpha = mask.filter(ImageFilter.GaussianBlur(radius=10))
    shadow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 85 if light_theme else 175))
    canvas.paste(shadow_layer, (0, 12), shadow_alpha)

    # 2. Тёмная 3D-экструзия
    extrude_col = (58, 66, 72, 240) if light_theme else (14, 18, 22, 255)
    for depth in range(10, 0, -1):
        layer = Image.new("RGBA", (W, H), extrude_col)
        canvas.paste(layer, (depth // 4, depth), mask)

    # 3. Шлифованный металл лицевой стороны
    face = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    f_draw = ImageDraw.Draw(face)
    for y in range(y0, y0 + ch + 1):
        k = (y - y0) / max(1, ch)
        if light_theme:
            v = int(118 - 36 * (k / 0.45)) if k < 0.45 else int(82 + 32 * ((k - 0.45) / 0.55))
            col = (v, v + 4, v + 6, 255)
        else:
            if k < 0.35:
                v = int(252 - 32 * (k / 0.35))
            elif k < 0.52:
                v = int(220 - 80 * ((k - 0.35) / 0.17))
            elif k < 0.80:
                v = int(140 + 55 * ((k - 0.52) / 0.28))
            else:
                v = int(195 - 35 * ((k - 0.80) / 0.20))
            col = (v, v + 2, v + 5, 255)
        f_draw.line([(x0 - 10, y), (x0 + total_w + 10, y)], fill=col)
    face = _add_brushed_metal_grain(face, strength=4)
    canvas.paste(face, (0, 0), mask)

    # 4. Верхний световой блик на гранях
    shifted_down = Image.new("L", (W, H), 0)
    shifted_down.paste(mask, (0, 4))
    top_bevel = ImageChops.subtract(mask, shifted_down)
    bevel_layer = Image.new("RGBA", (W, H), (255, 255, 255, 215 if not light_theme else 170))
    canvas.paste(bevel_layer, (0, 0), top_bevel)

    final_img = canvas.resize((OUT_W, OUT_H), Image.LANCZOS)
    final_mask = mask.resize((OUT_W, OUT_H), Image.LANCZOS)
    return final_img, final_mask


def generate_android_presplash_png(guitar_dark, ru_dark):
    """Генерирует нативный Android presplash.png (1080x1920), 1-в-1 совпадающий со SplashScreen."""
    from PIL import ImageFont

    W, H = 1080, 1920
    canvas = Image.new("RGBA", (W, H), (15, 56, 38, 255))

    # 1. Загружаем фирменный текстурный фон background_jpg из data или папок проекта
    bg_loaded = False
    try:
        import sys
        if BASE_DIR not in sys.path:
            sys.path.insert(0, BASE_DIR)
        from data import load_asset_as_bytes
        for name in ("background_jpg", "background", "bg", "BACKGROUND_JPG"):
            bg_data = load_asset_as_bytes(name)
            if bg_data:
                bg = Image.open(io.BytesIO(bg_data)).convert("RGBA").resize((W, H), Image.LANCZOS)
                canvas = bg
                bg_loaded = True
                break
    except Exception:
        pass

    if not bg_loaded:
        for bg_path in (
            os.path.join(BASE_DIR, "assets", "background.jpg"),
            os.path.join(BASE_DIR, "images", "background.jpg"),
        ):
            if os.path.exists(bg_path):
                try:
                    bg = Image.open(bg_path).convert("RGBA").resize((W, H), Image.LANCZOS)
                    canvas = bg
                except Exception:
                    pass
                break

    # 2. Вставляем 3D-логотип GUITARFANS сверху (y ~ 22% высоты, как на SplashScreen)
    logo_img = None
    try:
        from data.home import logo_assets
        b64_logo = (
            getattr(logo_assets, "LOGO_GREEN_B64", None)
            or getattr(logo_assets, "LOGO_DARK_B64", None)
            or getattr(logo_assets, "LOGO_B64", None)
        )
        if b64_logo:
            logo_img = Image.open(io.BytesIO(base64.b64decode(b64_logo))).convert("RGBA")
    except Exception:
        pass

    if logo_img is None:
        try:
            from home_utils import logo_generator
            for fn_name in ("generate_logo_png", "generate_studio_logo_png", "build_logo_image"):
                fn = getattr(logo_generator, fn_name, None)
                if callable(fn):
                    try:
                        logo_img = fn("green")
                    except TypeError:
                        logo_img = fn()
                    if logo_img is not None:
                        break
        except Exception:
            pass

    if logo_img is not None:
        lw = int(W * 0.92)
        lh = int(lw * (logo_img.height / float(logo_img.width)))
        logo_resized = logo_img.resize((lw, lh), Image.LANCZOS)
        canvas.alpha_composite(logo_resized, ((W - lw) // 2, int(H * 0.215)))

    # 3. Круговая шкала из 16 сегментов + металлическая гитара строго по центру
    cx, cy = W // 2, int(H * 0.475)
    box_s = 390
    r_mid = box_s * 0.385
    seg_len = box_s * 0.145
    seg_w = int(box_s * 0.028)
    n = 16
    r_acc, g_acc, b_acc = 56, 245, 133

    for i in range(n):
        intensity = max(0.12, (1.0 - i / (n - 2.0)) ** 1.65) if i < n - 2 else 0.08
        angle_deg = 90.0 - i * (360.0 / n)
        angle_rad = math.radians(angle_deg)
        sx = cx + r_mid * math.cos(angle_rad)
        sy = cy + r_mid * math.sin(angle_rad)

        seg = Image.new("RGBA", (int(seg_len * 2), int(seg_len * 2)), (0, 0, 0, 0))
        sd = ImageDraw.Draw(seg)
        col = (
            int(r_acc * intensity + 71 * (1.0 - intensity)),
            int(g_acc * intensity + 82 * (1.0 - intensity)),
            int(b_acc * intensity + 87 * (1.0 - intensity)),
            int(255 * (0.22 + 0.78 * intensity)),
        )
        sc = seg.width // 2
        sd.rectangle([sc - seg_len * 0.5, sc - seg_w * 0.5, sc + seg_len * 0.5, sc + seg_w * 0.5], fill=col)
        seg_rot = seg.rotate(angle_deg, resample=Image.BICUBIC)
        canvas.alpha_composite(seg_rot, (int(sx - sc), int(sy - sc)))

    g_size = int(box_s * 0.48)
    g_res = guitar_dark.resize((g_size, g_size), Image.LANCZOS)
    canvas.alpha_composite(g_res, (cx - g_size // 2, cy - g_size // 2))

    # 4. 3D-надпись ЗАГРУЗКА под шкалой
    bw = int(W * 0.70)
    bh = int(bw * (112.0 / 760.0))
    badge_res = ru_dark.resize((bw, bh), Image.LANCZOS)
    canvas.alpha_composite(badge_res, ((W - bw) // 2, cy + int(box_s * 0.62)))

    # 5. Надпись ВЕРСИЯ внизу в цвете FANS (как на SplashScreen)
    try:
        from config.app_config import config
        ver_text = f"ВЕРСИЯ  {config.VERSION}"
    except Exception:
        ver_text = "ВЕРСИЯ  1.0.0"

    font_path = os.path.join(BASE_DIR, "fonts", "NotoSansSymbols2-Regular.ttf")
    try:
        font = ImageFont.truetype(font_path, 34) if os.path.exists(font_path) else ImageFont.load_default()
    except Exception:
        font = ImageFont.load_default()

    draw = ImageDraw.Draw(canvas)
    bbox = draw.textbbox((0, 0), ver_text, font=font)
    tw = bbox[2] - bbox[0]
    draw.text(((W - tw) // 2, int(H * 0.925)), ver_text, font=font, fill=(56, 245, 133, 255))

    assets_dir = os.path.join(BASE_DIR, "assets")
    os.makedirs(assets_dir, exist_ok=True)
    presplash_path = os.path.join(assets_dir, "presplash.png")
    canvas.save(presplash_path, format="PNG")
    print(f"[OK] Сгенерирован нативный Android presplash: {presplash_path}")



def save_splash_assets():
    """Генерирует и записывает HD-ассеты экрана загрузки в data/splash/splash_assets.py и assets/presplash.png."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out_path = os.path.join(OUTPUT_DIR, "splash_assets.py")

    guitar_dark, guitar_mask = generate_3d_guitar_icon_png(light_theme=False)
    guitar_light, _ = generate_3d_guitar_icon_png(light_theme=True)
    ru_dark, ru_mask = generate_3d_status_word_png("ЗАГРУЗКА", theme="green")
    ru_light, _ = generate_3d_status_word_png("ЗАГРУЗКА", theme="light")
    en_dark, en_mask = generate_3d_status_word_png("LOADING", theme="green")
    en_light, _ = generate_3d_status_word_png("LOADING", theme="light")

    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""Автоматически сгенерированные HD-ассеты экрана загрузки (Base64)."""\n\n')
        f.write(f'GUITAR_3D_DARK_B64 = "{_img_to_b64(guitar_dark)}"\n')
        f.write(f'GUITAR_3D_LIGHT_B64 = "{_img_to_b64(guitar_light)}"\n')
        f.write(f'GUITAR_3D_MASK_B64 = "{_img_to_b64(guitar_mask)}"\n\n')
        f.write(f'STATUS_RU_DARK_B64 = "{_img_to_b64(ru_dark)}"\n')
        f.write(f'STATUS_RU_LIGHT_B64 = "{_img_to_b64(ru_light)}"\n')
        f.write(f'STATUS_RU_MASK_B64 = "{_img_to_b64(ru_mask)}"\n\n')
        f.write(f'STATUS_EN_DARK_B64 = "{_img_to_b64(en_dark)}"\n')
        f.write(f'STATUS_EN_LIGHT_B64 = "{_img_to_b64(en_light)}"\n')
        f.write(f'STATUS_EN_MASK_B64 = "{_img_to_b64(en_mask)}"\n')

    print(f"[OK] Ассеты экрана загрузки сохранены в: {out_path}")
    generate_android_presplash_png(guitar_dark, ru_dark)


if __name__ == "__main__":
    save_splash_assets()