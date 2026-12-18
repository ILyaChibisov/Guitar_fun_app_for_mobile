# search_utils/search_generator.py
import base64
import io
import math
import os
from PIL import Image, ImageDraw, ImageFilter

from songs_alfa_utils.card_generator import (
    _add_brushed_metal_grain,
    _stylize_metallic_sprite,
    generate_rack_card_png,
    generate_search_guitar_icon_png,
)
from songs_alfa_utils.menu_generator import generate_songs_header_png

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "search")


def generate_chord_fret_icon_png():
    """Генерирует 4x SSAA металлическую иконку аккорда (медиатор с вырезанной нотой)."""
    OUT = 192
    SS = 4
    S = OUT * SS  # 768x768

    mask_hi = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(mask_hi)

    # 1. Плавный треугольно-каплевидный контур гитарного медиатора
    pts = []
    steps = 360
    cx, cy = S * 0.5, S * 0.47
    rx, ry = 285, 315
    for i in range(steps):
        t = (2.0 * math.pi * i) / steps
        x = cx + rx * (math.sin(t) + 0.16 * math.sin(2 * t))
        y = cy - ry * (math.cos(t) - 0.16 * math.cos(2 * t))
        pts.append((x, y))
    d.polygon(pts, fill=255)

    mask_hi = mask_hi.filter(ImageFilter.GaussianBlur(radius=3))
    mask_hi = mask_hi.point(lambda p: 255 if p > 128 else 0)
    d = ImageDraw.Draw(mask_hi)

    # 2. Вырезаем внутри крупную восьмую ноту (головка + штиль + флажок)
    head = Image.new("L", (S, S), 0)
    hd = ImageDraw.Draw(head)
    hd.ellipse([285, 425, 415, 525], fill=255)
    head = head.rotate(24, center=(350, 475), resample=Image.Resampling.BICUBIC)
    mask_hi.paste(0, (0, 0), head)

    d.rounded_rectangle([392, 235, 426, 475], radius=14, fill=0)

    flag_poly = [
        (414, 236),
        (515, 292),
        (526, 358),
        (492, 372),
        (482, 326),
        (414, 288),
    ]
    d.polygon(flag_poly, fill=0)
    d.ellipse([488, 342, 526, 378], fill=0)

    metal_dark = _stylize_metallic_sprite(mask_hi, light_theme=False).resize((OUT, OUT), Image.Resampling.LANCZOS)
    metal_light = _stylize_metallic_sprite(mask_hi, light_theme=True).resize((OUT, OUT), Image.Resampling.LANCZOS)

    glow_mask = Image.new("RGBA", (S, S), (255, 255, 255, 0))
    glow_mask.putalpha(mask_hi)
    glow_mask = glow_mask.resize((OUT, OUT), Image.Resampling.LANCZOS)

    return metal_dark, metal_light, glow_mask



def generate_term_book_icon_png():
    """Генерирует 4x SSAA металлическую иконку статьи (лист с загнутым уголком и строками)."""
    OUT = 192
    SS = 4
    S = OUT * SS  # 768x768

    mask_hi = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(mask_hi)

    # Координаты листа
    x1, y1 = 152, 84
    x2, y2 = 616, 684
    r = 44
    fold = 148

    # 1. Основное тело страницы
    d.rounded_rectangle([x1, y1, x2, y2], radius=r, fill=255)

    # 2. Срезаем правый верхний угол под загиб
    cut_poly = [
        (x2 - fold, y1 - 8),
        (x2 + 8, y1 - 8),
        (x2 + 8, y1 + fold),
    ]
    d.polygon(cut_poly, fill=0)

    # 3. Загнутый уголок с зазором от основного листа
    gap = 20
    fold_poly = [
        (x2 - fold + gap, y1 + gap * 0.4),
        (x2 - fold + gap, y1 + fold - gap),
        (x2 - gap * 0.4, y1 + fold - gap),
    ]
    d.polygon(fold_poly, fill=255)

    # 4. 4 вырезанные строки текста внутри листа
    line_x1 = x1 + 78
    line_h = 34
    line_r = 17
    lines = [
        (y1 + 215, x2 - 140),
        (y1 + 305, x2 - 78),
        (y1 + 395, x2 - 78),
        (y1 + 485, x2 - 175),
    ]
    for ly, lx2 in lines:
        d.rounded_rectangle([line_x1, ly, lx2, ly + line_h], radius=line_r, fill=0)

    metal_dark = _stylize_metallic_sprite(mask_hi, light_theme=False).resize((OUT, OUT), Image.Resampling.LANCZOS)
    metal_light = _stylize_metallic_sprite(mask_hi, light_theme=True).resize((OUT, OUT), Image.Resampling.LANCZOS)

    glow_mask = Image.new("RGBA", (S, S), (255, 255, 255, 0))
    glow_mask.putalpha(mask_hi)
    glow_mask = glow_mask.resize((OUT, OUT), Image.Resampling.LANCZOS)

    return metal_dark, metal_light, glow_mask



def save_search_assets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Двухъярусная консоль (верх — вкладки категорий, низ — строка поиска)
    header_dark = generate_songs_header_png(theme="dark")
    header_green = generate_songs_header_png(theme="green")
    header_light = generate_songs_header_png(theme="light")

    # Студийная карточка результата (960x148)
    card_dark, card_meta = generate_rack_card_png(W=960, H=148, light_theme=False, green_theme=False)
    card_green, _ = generate_rack_card_png(W=960, H=148, light_theme=False, green_theme=True)
    card_light, _ = generate_rack_card_png(W=960, H=148, light_theme=True, green_theme=False)

    # 3 металлические иконки типов результатов
    song_dark, song_light, song_mask = generate_search_guitar_icon_png()
    chord_dark, chord_light, chord_mask = generate_chord_fret_icon_png()
    term_dark, term_light, term_mask = generate_term_book_icon_png()

    def to_b64(img):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    out_path = os.path.join(OUTPUT_DIR, "search_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""HD-текстуры консоли поиска, вкладок и карточек результатов."""\n\n')
        f.write(f"CARD_META = {repr(card_meta)}\n\n")
        f.write(f'HEADER_DARK_B64 = "{to_b64(header_dark)}"\n')
        f.write(f'HEADER_GREEN_B64 = "{to_b64(header_green)}"\n')
        f.write(f'HEADER_LIGHT_B64 = "{to_b64(header_light)}"\n\n')
        f.write(f'CARD_DARK_B64 = "{to_b64(card_dark)}"\n')
        f.write(f'CARD_GREEN_B64 = "{to_b64(card_green)}"\n')
        f.write(f'CARD_LIGHT_B64 = "{to_b64(card_light)}"\n\n')
        f.write(f'SONG_DARK_B64 = "{to_b64(song_dark)}"\n')
        f.write(f'SONG_LIGHT_B64 = "{to_b64(song_light)}"\n')
        f.write(f'SONG_MASK_B64 = "{to_b64(song_mask)}"\n\n')
        f.write(f'CHORD_DARK_B64 = "{to_b64(chord_dark)}"\n')
        f.write(f'CHORD_LIGHT_B64 = "{to_b64(chord_light)}"\n')
        f.write(f'CHORD_MASK_B64 = "{to_b64(chord_mask)}"\n\n')
        f.write(f'TERM_DARK_B64 = "{to_b64(term_dark)}"\n')
        f.write(f'TERM_LIGHT_B64 = "{to_b64(term_light)}"\n')
        f.write(f'TERM_MASK_B64 = "{to_b64(term_mask)}"\n')

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import search_assets\n")

    print(f"[OK] Сгенерированы ассеты экрана поиска: {out_path}")


if __name__ == "__main__":
    save_search_assets()
