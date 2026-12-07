"""Реестр модулей генерации аватаров в круглых студийных рамках."""

from PIL import Image, ImageDraw, ImageFilter
from . import avatar_1, avatar_2, avatar_3, avatar_4, avatar_5

AVATAR_MODULES = [
    avatar_1,
    avatar_2,
    avatar_3,
    avatar_4,
    avatar_5,
]


def frame_avatar_circle(char_img: Image.Image) -> Image.Image:
    """Помещает персонажа в круглый студийный медальон с ровным фоном и объёмной рамкой."""
    S = char_img.width
    cx, cy = S * 0.5, S * 0.5
    r_outer = S * 0.47
    r_inner = S * 0.435

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    # 1. Внешняя мягкая тень медальона
    shadow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse(
        [cx - r_outer, cy - r_outer + S * 0.012, cx + r_outer, cy + r_outer + S * 0.012],
        fill=(0, 0, 0, 145),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(max(2, int(S * 0.016))))
    canvas.alpha_composite(shadow)

    # 2. Ровный однотонный фон внутри медальона (без концентрических кругов)
    bg = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bg)
    bd.ellipse([cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner], fill=(26, 30, 38, 255))

    # 3. Вписываем персонажа внутрь круга и обрезаем по внутренней окружности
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

    # 4. Объёмная металлическая рамка вокруг медальона
    ring = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    ring_w = max(4, int(S * 0.024))
    rd.ellipse(
        [cx - r_outer + ring_w * 0.5, cy - r_outer + ring_w * 0.5, cx + r_outer - ring_w * 0.5, cy + r_outer - ring_w * 0.5],
        outline=(74, 82, 96, 255),
        width=ring_w,
    )
    rd.ellipse(
        [cx - r_outer + 2, cy - r_outer + 2, cx + r_outer - 2, cy + r_outer - 2],
        outline=(26, 30, 38, 255),
        width=max(2, int(S * 0.005)),
    )
    rd.ellipse(
        [cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner],
        outline=(135, 148, 168, 210),
        width=max(2, int(S * 0.005)),
    )
    rd.arc(
        [cx - r_outer + ring_w * 0.5, cy - r_outer + ring_w * 0.5, cx + r_outer - ring_w * 0.5, cy + r_outer - ring_w * 0.5],
        start=205,
        end=335,
        fill=(210, 222, 238, 185),
        width=max(2, int(S * 0.007)),
    )
    canvas.alpha_composite(ring)

    return canvas



def build_all_avatars(out_size: int = 512, ss: int = 4) -> dict:
    """Возвращает словарь {avatar_key: PIL.Image} в круглых студийных рамках."""
    return {
        mod.AVATAR_KEY: frame_avatar_circle(mod.build_avatar(out_size=out_size, ss=ss))
        for mod in AVATAR_MODULES
    }