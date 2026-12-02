# search_utils/search_generator.py
import base64
import io
import os
from PIL import Image, ImageDraw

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
    """Генерирует 4x SSAA металлическую иконку грифа с зажатым аккордом (для результатов аккордов)."""
    OUT = 192
    SS = 4
    S = OUT * SS
    cx, cy = S // 2, S // 2
    W = (255, 255, 255, 255)
    T = (0, 0, 0, 0)

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    x1, y1 = cx - 175, cy - 210
    x2, y2 = cx + 175, cy + 210
    # Внешняя рамка грифа и верхний порожек
    d.rounded_rectangle([x1, y1, x2, y2], radius=28, outline=W, width=26)
    d.rectangle([x1 + 10, y1 + 12, x2 - 10, y1 + 52], fill=W)

    # 3 горизонтальных лада
    for fy in (cy - 68, cy + 32, cy + 132):
        d.line([(x1 + 14, fy), (x2 - 14, fy)], fill=W, width=14)

    # 4 вертикальные струны
    cols = [x1 + 64, x1 + 138, x1 + 212, x1 + 286]
    for sx in cols:
        d.line([(sx, y1 + 40), (sx, y2 - 16)], fill=W, width=12)

    # 3 точки аппликатуры аккорда (Am / C форма)
    dots = [
        (cols[2], cy - 114),
        (cols[1], cy - 18),
        (cols[0], cy + 82),
    ]
    for dx, dy in dots:
        d.ellipse([dx - 38, dy - 38, dx + 38, dy + 38], fill=T)
        d.ellipse([dx - 28, dy - 28, dx + 28, dy + 28], fill=W)

    mask_hi = canvas.split()[3]
    metal_dark = _stylize_metallic_sprite(mask_hi, light_theme=False).resize((OUT, OUT), Image.LANCZOS)
    metal_light = _stylize_metallic_sprite(mask_hi, light_theme=True).resize((OUT, OUT), Image.LANCZOS)
    glow_mask = canvas.resize((OUT, OUT), Image.LANCZOS)
    return metal_dark, metal_light, glow_mask


def generate_term_book_icon_png():
    """Генерирует 4x SSAA металлическую иконку открытой книги словаря (для результатов терминов)."""
    OUT = 192
    SS = 4
    S = OUT * SS
    cx, cy = S // 2, S // 2
    W = (255, 255, 255, 255)
    T = (0, 0, 0, 0)

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    # Левая и правая страницы раскрытой книги
    left_page = [
        (cx - 245, cy - 165),
        (cx - 18, cy - 135),
        (cx - 18, cy + 175),
        (cx - 245, cy + 145),
    ]
    right_page = [
        (cx + 18, cy - 135),
        (cx + 245, cy - 165),
        (cx + 245, cy + 145),
        (cx + 18, cy + 175),
    ]
    d.polygon(left_page, fill=W)
    d.polygon(right_page, fill=W)

    # Переплёт снизу
    d.rounded_rectangle([cx - 265, cy + 145, cx + 265, cy + 188], radius=16, fill=W)

    # Строчки текста на страницах (вырезы)
    for row_y in (cy - 78, cy - 22, cy + 34, cy + 90):
        d.rounded_rectangle([cx - 205, row_y - 9, cx - 55, row_y + 9], radius=6, fill=T)
        d.rounded_rectangle([cx + 55, row_y - 9, cx + 205, row_y + 9], radius=6, fill=T)

    mask_hi = canvas.split()[3]
    metal_dark = _stylize_metallic_sprite(mask_hi, light_theme=False).resize((OUT, OUT), Image.LANCZOS)
    metal_light = _stylize_metallic_sprite(mask_hi, light_theme=True).resize((OUT, OUT), Image.LANCZOS)
    glow_mask = canvas.resize((OUT, OUT), Image.LANCZOS)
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
