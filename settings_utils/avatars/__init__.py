"""Реестр модулей генерации аватаров в круглых студийных рамках."""

from PIL import Image, ImageDraw, ImageFilter
from . import (
    avatar_1,
    avatar_2,
    avatar_3,
    avatar_4,
    avatar_5,
    avatar_6,
    avatar_7,
    avatar_8,
    avatar_9,
    avatar_10,
)

AVATAR_MODULES = [
    avatar_1,
    avatar_2,
    avatar_3,
    avatar_4,
    avatar_5,
    avatar_6,
    avatar_7,
    avatar_8,
    avatar_9,
    avatar_10,
]

def frame_avatar_circle(char_img: Image.Image) -> Image.Image:
    """Помещает персонажа в идеально ровный сглаженный студийный медальон (4x SSAA)."""
    OUT = char_img.width
    SS = 4
    S = OUT * SS  # 2048x2048 для идеального сглаживания окружностей

    cx, cy = S * 0.5, S * 0.5
    r_outer = S * 0.472
    r_inner = S * 0.436

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    # 1. Мягкая внешняя тень
    shadow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse(
        [cx - r_outer, cy - r_outer + S * 0.010, cx + r_outer, cy + r_outer + S * 0.010],
        fill=(0, 0, 0, 140),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(int(S * 0.015)))
    canvas.alpha_composite(shadow)

    # 2. Ровный однотонный фон внутри медальона
    bg = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bg)
    bd.ellipse([cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner], fill=(26, 30, 38, 255))

    # 3. Вписываем персонажа и обрезаем по сглаженной окружности
    scale = 0.86
    new_sz = int(S * scale)
    char_scaled = char_img.resize((new_sz, new_sz), Image.Resampling.LANCZOS)
    offset = (S - new_sz) // 2
    bg.alpha_composite(char_scaled, (offset, offset + int(S * 0.015)))

    circle_mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(circle_mask).ellipse(
        [cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner],
        fill=255,
    )
    clipped_inner = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    clipped_inner.paste(bg, (0, 0), circle_mask)
    canvas.alpha_composite(clipped_inner)

    # 4. Идеально ровная круглая металлическая рамка (без белой полосы сверху)
    ring = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    ring_w = int(S * 0.026)

    # Основной ободок графитового металла
    rd.ellipse(
        [cx - r_outer + ring_w * 0.5, cy - r_outer + ring_w * 0.5, cx + r_outer - ring_w * 0.5, cy + r_outer - ring_w * 0.5],
        outline=(68, 76, 90, 255),
        width=ring_w,
    )
    # Тёмный внешний контур
    rd.ellipse(
        [cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer],
        outline=(22, 25, 32, 255),
        width=int(S * 0.005),
    )
    # Деликатная равномерная внутренняя фаска по всей окружности
    rd.ellipse(
        [cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner],
        outline=(118, 128, 146, 175),
        width=int(S * 0.0045),
    )
    canvas.alpha_composite(ring)

    # Уменьшаем с 2048x2048 до 512x512 с LANCZOS-сглаживанием
    return canvas.resize((OUT, OUT), Image.Resampling.LANCZOS)




def build_all_avatars(out_size: int = 512, ss: int = 4) -> dict:
    """Возвращает словарь {avatar_key: PIL.Image} в круглых студийных рамках."""
    return {
        mod.AVATAR_KEY: frame_avatar_circle(mod.build_avatar(out_size=out_size, ss=ss))
        for mod in AVATAR_MODULES
    }