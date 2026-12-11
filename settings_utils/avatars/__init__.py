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
    avatar_11,
    avatar_12,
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
    avatar_11,
    avatar_12,

]


def _get_medal_palette(theme: str):
    if theme == "light":
        return {
            "shadow": (20, 45, 32, 70),
            "bg": (236, 243, 239, 255),          # Светлый мятно-жемчужный фон внутри круга
            "ring_main": (198, 210, 204, 255),   # Светлый сатинированный металл
            "ring_outer": (148, 166, 156, 255),  # Аккуратный внешний контур
            "ring_inner": (255, 255, 255, 220),  # Светлый внутренний блик
        }
    elif theme == "green":
        return {
            "shadow": (0, 0, 0, 145),
            "bg": (16, 36, 27, 255),             # Глубокий изумрудно-студийный фон
            "ring_main": (48, 78, 64, 255),      # Тёмно-зелёный графит
            "ring_outer": (14, 26, 20, 255),
            "ring_inner": (76, 198, 128, 185),   # Изумрудная внутренняя фаска
        }
    return {
        "shadow": (0, 0, 0, 145),
        "bg": (26, 30, 38, 255),                 # Классический тёмный графит
        "ring_main": (68, 76, 90, 255),
        "ring_outer": (22, 25, 32, 255),
        "ring_inner": (245, 148, 48, 165),       # Тёплая янтарная внутренняя фаска
    }


def frame_avatar_circle(char_img: Image.Image, theme: str = "dark") -> Image.Image:
    """Помещает персонажа в идеально ровный сглаженный студийный медальон (4x SSAA)."""
    OUT = char_img.width
    SS = 4
    S = OUT * SS

    pal = _get_medal_palette(theme)
    cx, cy = S * 0.5, S * 0.5
    r_outer = S * 0.472
    r_inner = S * 0.436

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    # 1. Мягкая внешняя тень
    shadow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse(
        [cx - r_outer, cy - r_outer + S * 0.010, cx + r_outer, cy + r_outer + S * 0.010],
        fill=pal["shadow"],
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(int(S * 0.015)))
    canvas.alpha_composite(shadow)

    # 2. Ровный фон внутри медальона под выбранную тему
    bg = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bg)
    bd.ellipse([cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner], fill=pal["bg"])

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

    # 4. Круглая металлическая рамка
    ring = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    ring_w = int(S * 0.026)

    rd.ellipse(
        [cx - r_outer + ring_w * 0.5, cy - r_outer + ring_w * 0.5, cx + r_outer - ring_w * 0.5, cy + r_outer - ring_w * 0.5],
        outline=pal["ring_main"],
        width=ring_w,
    )
    rd.ellipse(
        [cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer],
        outline=pal["ring_outer"],
        width=int(S * 0.005),
    )
    rd.ellipse(
        [cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner],
        outline=pal["ring_inner"],
        width=int(S * 0.0045),
    )
    canvas.alpha_composite(ring)

    return canvas.resize((OUT, OUT), Image.Resampling.LANCZOS)


def build_all_avatars(out_size: int = 512, ss: int = 4, theme: str = "dark") -> dict:
    """Возвращает словарь {avatar_key: PIL.Image} в круглых студийных рамках для заданной темы."""
    return {
        mod.AVATAR_KEY: frame_avatar_circle(mod.build_avatar(out_size=out_size, ss=ss), theme=theme)
        for mod in AVATAR_MODULES
    }
