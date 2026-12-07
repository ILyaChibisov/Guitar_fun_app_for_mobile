"""Аватар 2: чиби-гитарист с тёмными волосами, в коричневой рубашке и с акустической гитарой (HD 512x512)."""

import math
from PIL import Image, ImageDraw, ImageFilter

AVATAR_KEY = "studio_avatar_2"


def _cubic_bezier(p0, p1, p2, p3, steps=36):
    pts = []
    for i in range(steps + 1):
        t = i / float(steps)
        mt = 1.0 - t
        x = (
            mt ** 3 * p0[0]
            + 3 * (mt ** 2) * t * p1[0]
            + 3 * mt * (t ** 2) * p2[0]
            + t ** 3 * p3[0]
        )
        y = (
            mt ** 3 * p0[1]
            + 3 * (mt ** 2) * t * p1[1]
            + 3 * mt * (t ** 2) * p2[1]
            + t ** 3 * p3[1]
        )
        pts.append((x, y))
    return pts


def _quad_bezier(p0, p1, p2, steps=28):
    pts = []
    for i in range(steps + 1):
        t = i / float(steps)
        mt = 1.0 - t
        x = mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0]
        y = mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    return pts


def _smooth_poly(segments):
    poly = []
    for seg in segments:
        if poly and seg:
            poly.extend(seg[1:])
        else:
            poly.extend(seg)
    return poly


def _draw_outlined_shape(canvas, pts, fill, ink, width=14, shadow_fn=None, hi_fn=None):
    """Рисует замкнутую фигуру по кривым Безье с внутренними тенями, бликами и ровной обводкой."""
    S = canvas.width
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)

    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.polygon(pts, fill=fill)

    if shadow_fn:
        shadow_fn(ld)
    if hi_fn:
        hi_fn(ld)

    layer_clipped = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    layer_clipped.paste(layer, (0, 0), mask)
    canvas.alpha_composite(layer_clipped)

    od = ImageDraw.Draw(canvas)
    od.line(pts + [pts[0]], fill=ink, width=width, joint="curve")


def draw_avatar_2(S: int) -> Image.Image:
    """Художественная 4x SSAA отрисовка чиби-акустика (S = 2048 -> 512)."""
    k = S / 1024.0
    cx, cy = S * 0.5, S * 0.5
    bx = cx - 12 * k

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    INK = (42, 28, 22, 255)
    W_OUT = max(4, int(11 * k))
    W_MID = max(3, int(8 * k))
    W_THIN = max(2, int(5 * k))

    SKIN = (252, 214, 190, 255)
    SKIN_SH = (232, 174, 148, 255)
    CHEEK = (244, 152, 136, 150)

    HAIR_DARK = (46, 32, 26, 255)
    HAIR_MID = (78, 54, 42, 255)
    HAIR_HI = (134, 98, 76, 255)
    HAIR_RIM = (158, 194, 214, 150)

    SHIRT = (116, 76, 52, 255)
    SHIRT_SH = (84, 52, 34, 255)
    SHIRT_HI = (152, 106, 76, 255)
    TEE = (244, 244, 246, 255)

    JEANS = (76, 114, 142, 255)
    JEANS_SH = (52, 82, 106, 255)
    CUFF = (164, 188, 206, 255)

    SHOE_DARK = (54, 46, 44, 255)
    SHOE_WHITE = (246, 246, 248, 255)

    WOOD_TOP = (226, 176, 108, 255)
    WOOD_HI = (246, 206, 144, 255)
    WOOD_EDGE = (168, 108, 54, 255)
    WOOD_DARK = (112, 68, 36, 255)

    # 1. Мягкая тень под ногами
    sh_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh_layer).ellipse(
        [bx - 165 * k, cy + 412 * k, bx + 215 * k, cy + 452 * k],
        fill=(0, 0, 0, 70),
    )
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(int(12 * k)))
    canvas.alpha_composite(sh_layer)
    d = ImageDraw.Draw(canvas)

    # 2. Ноги в синих джинсах с подворотами и чёрно-белых кедах
    # Левая опорная нога
    l_leg = _smooth_poly([
        [(bx - 102 * k, cy + 220 * k), (bx - 16 * k, cy + 220 * k), (bx - 22 * k, cy + 355 * k), (bx - 108 * k, cy + 355 * k)],
    ])
    _draw_outlined_shape(
        canvas,
        l_leg,
        fill=JEANS,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.rectangle([bx - 110 * k, cy + 220 * k, bx - 10 * k, cy + 265 * k], fill=JEANS_SH),
    )
    # Подворот левой штанины
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([bx - 112 * k, cy + 338 * k, bx - 18 * k, cy + 362 * k], radius=int(8 * k), fill=CUFF, outline=INK, width=W_MID)

    # Правая приподнятая нога
    r_leg = _smooth_poly([
        [(bx - 16 * k, cy + 220 * k), (bx + 92 * k, cy + 220 * k), (bx + 154 * k, cy + 324 * k), (bx + 84 * k, cy + 362 * k), (bx + 12 * k, cy + 272 * k)],
    ])
    _draw_outlined_shape(
        canvas,
        r_leg,
        fill=JEANS,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.rectangle([bx - 20 * k, cy + 220 * k, bx + 100 * k, cy + 265 * k], fill=JEANS_SH),
    )
    d = ImageDraw.Draw(canvas)
    # Подворот правой штанины (наклонный)
    r_cuff = [(bx + 78 * k, cy + 346 * k), (bx + 148 * k, cy + 308 * k), (bx + 162 * k, cy + 328 * k), (bx + 92 * k, cy + 368 * k)]
    d.polygon(r_cuff, fill=CUFF, outline=INK)
    d.line(r_cuff + [r_cuff[0]], fill=INK, width=W_MID, joint="curve")

    # Левый кед (смотрит вперёд)
    l_shoe = _smooth_poly([
        [(bx - 102 * k, cy + 358 * k)],
        _quad_bezier((bx - 102 * k, cy + 358 * k), (bx - 114 * k, cy + 395 * k), (bx - 110 * k, cy + 432 * k)),
        _quad_bezier((bx - 110 * k, cy + 432 * k), (bx - 64 * k, cy + 444 * k), (bx - 18 * k, cy + 432 * k)),
        _quad_bezier((bx - 18 * k, cy + 432 * k), (bx - 14 * k, cy + 395 * k), (bx - 26 * k, cy + 358 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        l_shoe,
        fill=SHOE_DARK,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: (
            ld.ellipse([bx - 106 * k, cy + 394 * k, bx - 22 * k, cy + 438 * k], fill=SHOE_WHITE),
            ld.rectangle([bx - 114 * k, cy + 422 * k, bx - 14 * k, cy + 444 * k], fill=SHOE_WHITE),
        ),
    )
    d = ImageDraw.Draw(canvas)
    d.line([(bx - 108 * k, cy + 424 * k), (bx - 20 * k, cy + 424 * k)], fill=INK, width=W_THIN)
    for ly in (cy + 374 * k, cy + 388 * k):
        d.line([(bx - 82 * k, ly), (bx - 46 * k, ly)], fill=SHOE_WHITE, width=W_THIN)

    # Правый кед (вполоборота вправо, приподнят)
    r_shoe = _smooth_poly([
        [(bx + 94 * k, cy + 358 * k)],
        _quad_bezier((bx + 94 * k, cy + 358 * k), (bx + 104 * k, cy + 398 * k), (bx + 124 * k, cy + 414 * k)),
        _quad_bezier((bx + 124 * k, cy + 414 * k), (bx + 188 * k, cy + 416 * k), (bx + 234 * k, cy + 382 * k)),
        _quad_bezier((bx + 234 * k, cy + 382 * k), (bx + 236 * k, cy + 344 * k), (bx + 194 * k, cy + 334 * k)),
        [(bx + 150 * k, cy + 324 * k)],
    ])
    _draw_outlined_shape(
        canvas,
        r_shoe,
        fill=SHOE_DARK,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: (
            ld.ellipse([bx + 178 * k, cy + 332 * k, bx + 240 * k, cy + 388 * k], fill=SHOE_WHITE),
            ld.polygon([(bx + 114 * k, cy + 402 * k), (bx + 238 * k, cy + 368 * k), (bx + 244 * k, cy + 390 * k), (bx + 122 * k, cy + 424 * k)], fill=SHOE_WHITE),
        ),
    )
    d = ImageDraw.Draw(canvas)
    d.line([(bx + 120 * k, cy + 404 * k), (bx + 234 * k, cy + 372 * k)], fill=INK, width=W_THIN)
    for lx, ly in [(bx + 148 * k, cy + 344 * k), (bx + 166 * k, cy + 352 * k)]:
        d.line([(lx, ly), (lx + 14 * k, ly - 14 * k)], fill=SHOE_WHITE, width=W_THIN)

    # 3. Торс: белая футболка + коричневая расстёгнутая рубашка с воротником
    torso_pts = _smooth_poly([
        [(bx - 102 * k, cy + 46 * k), (bx + 102 * k, cy + 46 * k)],
        _quad_bezier((bx + 102 * k, cy + 46 * k), (bx + 118 * k, cy + 145 * k), (bx + 108 * k, cy + 232 * k)),
        [(bx - 108 * k, cy + 232 * k)],
        _quad_bezier((bx - 108 * k, cy + 232 * k), (bx - 118 * k, cy + 145 * k), (bx - 102 * k, cy + 46 * k)),
    ])
    _draw_outlined_shape(canvas, torso_pts, fill=TEE, ink=INK, width=W_OUT)

    # Левая и правая полы коричневой рубашки
    l_shirt = _smooth_poly([
        [(bx - 108 * k, cy + 44 * k), (bx - 36 * k, cy + 48 * k), (bx - 42 * k, cy + 236 * k), (bx - 114 * k, cy + 234 * k)],
    ])
    r_shirt = _smooth_poly([
        [(bx + 36 * k, cy + 48 * k), (bx + 108 * k, cy + 44 * k), (bx + 114 * k, cy + 234 * k), (bx + 42 * k, cy + 236 * k)],
    ])
    _draw_outlined_shape(
        canvas,
        l_shirt,
        fill=SHIRT,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: ld.rectangle([bx - 106 * k, cy + 50 * k, bx - 84 * k, cy + 228 * k], fill=SHIRT_HI),
    )
    _draw_outlined_shape(
        canvas,
        r_shirt,
        fill=SHIRT,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.rectangle([bx + 84 * k, cy + 50 * k, bx + 114 * k, cy + 228 * k], fill=SHIRT_SH),
    )

    # Воротник рубашки
    _draw_outlined_shape(
        canvas,
        [(bx - 74 * k, cy + 42 * k), (bx - 28 * k, cy + 58 * k), (bx - 48 * k, cy + 92 * k), (bx - 88 * k, cy + 68 * k)],
        fill=SHIRT_HI,
        ink=INK,
        width=W_MID,
    )
    _draw_outlined_shape(
        canvas,
        [(bx + 74 * k, cy + 42 * k), (bx + 28 * k, cy + 58 * k), (bx + 48 * k, cy + 92 * k), (bx + 88 * k, cy + 68 * k)],
        fill=SHIRT_HI,
        ink=INK,
        width=W_MID,
    )

    # 4. Шея, уши и мягкая круглая чиби-голова
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([bx - 30 * k, cy - 10 * k, bx + 30 * k, cy + 56 * k], radius=int(14 * k), fill=SKIN, outline=INK, width=W_OUT)
    d.pieslice([bx - 36 * k, cy + 2 * k, bx + 36 * k, cy + 44 * k], start=0, end=180, fill=SKIN_SH)

    for ex_ear, s_dir in [(bx - 186 * k, -1), (bx + 186 * k, 1)]:
        d.ellipse([ex_ear - 34 * k, cy - 122 * k, ex_ear + 34 * k, cy - 42 * k], fill=SKIN, outline=INK, width=W_OUT)
        d.ellipse([ex_ear - 16 * k + s_dir * 4 * k, cy - 100 * k, ex_ear + 16 * k + s_dir * 4 * k, cy - 62 * k], fill=SKIN_SH)

    head_pts = _smooth_poly([
        _cubic_bezier((bx - 184 * k, cy - 165 * k), (bx - 196 * k, cy - 42 * k), (bx - 122 * k, cy + 16 * k), (bx, cy + 18 * k)),
        _cubic_bezier((bx, cy + 18 * k), (bx + 122 * k, cy + 16 * k), (bx + 196 * k, cy - 42 * k), (bx + 184 * k, cy - 165 * k)),
        _cubic_bezier((bx + 184 * k, cy - 165 * k), (bx + 168 * k, cy - 305 * k), (bx + 84 * k, cy - 335 * k), (bx, cy - 335 * k)),
        _cubic_bezier((bx, cy - 335 * k), (bx - 84 * k, cy - 335 * k), (bx - 168 * k, cy - 305 * k), (bx - 184 * k, cy - 165 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        head_pts,
        fill=SKIN,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: (
            ld.pieslice([bx - 184 * k, cy - 95 * k, bx + 184 * k, cy + 20 * k], start=6, end=174, fill=SKIN_SH),
            ld.ellipse([bx - 172 * k, cy - 210 * k, bx + 172 * k, cy + 2 * k], fill=SKIN),
        ),
        hi_fn=lambda ld: (
            ld.ellipse([bx - 142 * k, cy - 62 * k, bx - 88 * k, cy - 38 * k], fill=CHEEK),
            ld.ellipse([bx + 88 * k, cy - 62 * k, bx + 142 * k, cy - 38 * k], fill=CHEEK),
        ),
    )
    d = ImageDraw.Draw(canvas)
    # Штрихи румянца на щёчках (как на референсе)
    for rx in (bx - 118 * k, bx - 108 * k, bx - 98 * k, bx + 98 * k, bx + 108 * k, bx + 118 * k):
        d.line([(rx, cy - 46 * k), (rx - 4 * k, cy - 55 * k)], fill=(214, 118, 108, 220), width=max(2, int(3.5 * k)))

    # 5. Большие выразительные карие аниме-глаза с золотистым градиентом и искрящимися бликами
    # Мягкие тёмные брови
    l_brow = _quad_bezier((bx - 134 * k, cy - 166 * k), (bx - 92 * k, cy - 184 * k), (bx - 52 * k, cy - 164 * k)) + [
        (bx - 56 * k, cy - 152 * k),
        (bx - 132 * k, cy - 154 * k),
    ]
    r_brow = _quad_bezier((bx + 134 * k, cy - 166 * k), (bx + 92 * k, cy - 184 * k), (bx + 52 * k, cy - 164 * k)) + [
        (bx + 56 * k, cy - 152 * k),
        (bx + 132 * k, cy - 154 * k),
    ]
    d.polygon(l_brow, fill=HAIR_DARK)
    d.polygon(r_brow, fill=HAIR_DARK)

    for ex in (bx - 88 * k, bx + 88 * k):
        ey = cy - 102 * k
        # Белок глаза и толстая верхняя ресница
        d.ellipse([ex - 44 * k, ey - 46 * k, ex + 44 * k, ey + 46 * k], fill=(252, 252, 254, 255), outline=INK, width=W_MID)
        d.arc([ex - 46 * k, ey - 48 * k, ex + 46 * k, ey + 36 * k], start=190, end=350, fill=INK, width=int(15 * k))
        # Тёмно-каряя радужка + тёплое янтарно-золотое свечение снизу
        d.ellipse([ex - 33 * k, ey - 35 * k, ex + 33 * k, ey + 37 * k], fill=(56, 30, 18, 255))
        d.pieslice([ex - 28 * k, ey - 12 * k, ex + 28 * k, ey + 34 * k], start=10, end=170, fill=(168, 106, 48, 255))
        d.pieslice([ex - 20 * k, ey - 2 * k, ex + 20 * k, ey + 30 * k], start=20, end=160, fill=(226, 164, 84, 255))
        # Зрачок
        d.ellipse([ex - 16 * k, ey - 16 * k, ex + 16 * k, ey + 16 * k], fill=(24, 14, 10, 255))
        # Крупный белый блик сверху-слева + два маленьких блика
        d.ellipse([ex - 24 * k, ey - 28 * k, ex - 4 * k, ey - 8 * k], fill=(255, 255, 255, 255))
        d.ellipse([ex + 10 * k, ey - 16 * k, ex + 19 * k, ey - 7 * k], fill=(255, 255, 255, 235))
        d.ellipse([ex + 6 * k, ey + 12 * k, ex + 16 * k, ey + 22 * k], fill=(255, 255, 255, 240))

    # Маленький носик и добрая полуулыбка
    d.arc([bx - 6 * k, cy - 66 * k, bx + 6 * k, cy - 56 * k], start=20, end=160, fill=SKIN_SH, width=max(2, int(4 * k)))
    smile_pts = _quad_bezier((bx - 24 * k, cy - 38 * k), (bx, cy - 26 * k), (bx + 24 * k, cy - 38 * k), steps=20)
    d.line(smile_pts, fill=INK, width=W_THIN, joint="curve")

    # 6. Пышная тёмно-коричневая объёмная причёска с многослойной чёлкой (плавные кривые Безье)
    hair_outer = _smooth_poly([
        # Нижние пряди за ушами и шеей
        [(bx - 135 * k, cy - 35 * k)],
        _quad_bezier((bx - 135 * k, cy - 35 * k), (bx - 168 * k, cy - 18 * k), (bx - 196 * k, cy - 32 * k)),
        _quad_bezier((bx - 196 * k, cy - 32 * k), (bx - 188 * k, cy - 56 * k), (bx - 178 * k, cy - 72 * k)),
        # Боковые мягкие пряди слева
        _quad_bezier((bx - 178 * k, cy - 72 * k), (bx - 216 * k, cy - 68 * k), (bx - 238 * k, cy - 86 * k)),
        _quad_bezier((bx - 238 * k, cy - 86 * k), (bx - 216 * k, cy - 114 * k), (bx - 198 * k, cy - 126 * k)),
        _quad_bezier((bx - 198 * k, cy - 126 * k), (bx - 244 * k, cy - 138 * k), (bx - 268 * k, cy - 166 * k)),
        _quad_bezier((bx - 268 * k, cy - 166 * k), (bx - 234 * k, cy - 184 * k), (bx - 210 * k, cy - 188 * k)),
        # Пышная куполообразная макушка с лёгкими вихрами
        _cubic_bezier((bx - 210 * k, cy - 188 * k), (bx - 232 * k, cy - 320 * k), (bx - 155 * k, cy - 418 * k), (bx - 42 * k, cy - 432 * k)),
        _quad_bezier((bx - 42 * k, cy - 432 * k), (bx + 15 * k, cy - 456 * k), (bx + 88 * k, cy - 436 * k)),
        _cubic_bezier((bx + 88 * k, cy - 436 * k), (bx + 188 * k, cy - 410 * k), (bx + 244 * k, cy - 326 * k), (bx + 236 * k, cy - 236 * k)),
        # Правые мягкие пряди
        _quad_bezier((bx + 236 * k, cy - 236 * k), (bx + 266 * k, cy - 224 * k), (bx + 282 * k, cy - 196 * k)),
        _quad_bezier((bx + 282 * k, cy - 196 * k), (bx + 252 * k, cy - 182 * k), (bx + 228 * k, cy - 178 * k)),
        _quad_bezier((bx + 228 * k, cy - 178 * k), (bx + 258 * k, cy - 158 * k), (bx + 268 * k, cy - 132 * k)),
        _quad_bezier((bx + 268 * k, cy - 132 * k), (bx + 238 * k, cy - 122 * k), (bx + 214 * k, cy - 122 * k)),
        _quad_bezier((bx + 214 * k, cy - 122 * k), (bx + 232 * k, cy - 92 * k), (bx + 222 * k, cy - 66 * k)),
        _quad_bezier((bx + 222 * k, cy - 66 * k), (bx + 194 * k, cy - 68 * k), (bx + 178 * k, cy - 78 * k)),
        # Пряди на затылке снизу справа
        _quad_bezier((bx + 178 * k, cy - 78 * k), (bx + 176 * k, cy - 40 * k), (bx + 152 * k, cy - 24 * k)),
        _quad_bezier((bx + 152 * k, cy - 24 * k), (bx + 134 * k, cy - 38 * k), (bx + 118 * k, cy - 22 * k)),
        _quad_bezier((bx + 118 * k, cy - 22 * k), (bx + 94 * k, cy - 32 * k), (bx + 76 * k, cy - 14 * k)),
        # Переход в объёмную асимметричную чёлку над лбом
        _quad_bezier((bx + 76 * k, cy - 14 * k), (bx + 152 * k, cy - 58 * k), (bx + 154 * k, cy - 146 * k)),
        _quad_bezier((bx + 154 * k, cy - 146 * k), (bx + 118 * k, cy - 188 * k), (bx + 68 * k, cy - 196 * k)),
        _quad_bezier((bx + 68 * k, cy - 196 * k), (bx + 96 * k, cy - 166 * k), (bx + 104 * k, cy - 148 * k)),
        _quad_bezier((bx + 104 * k, cy - 148 * k), (bx + 36 * k, cy - 162 * k), (bx - 16 * k, cy - 188 * k)),
        _quad_bezier((bx - 16 * k, cy - 188 * k), (bx - 22 * k, cy - 164 * k), (bx - 12 * k, cy - 148 * k)),
        _quad_bezier((bx - 12 * k, cy - 148 * k), (bx - 56 * k, cy - 172 * k), (bx - 78 * k, cy - 216 * k)),
        _quad_bezier((bx - 78 * k, cy - 216 * k), (bx - 128 * k, cy - 182 * k), (bx - 148 * k, cy - 118 * k)),
        _quad_bezier((bx - 148 * k, cy - 118 * k), (bx - 156 * k, cy - 68 * k), (bx - 135 * k, cy - 35 * k)),
    ])

    def _hair_shading(ld):
        # Тёплый каштановый объём на прядях
        mid_dome = _smooth_poly([
            _cubic_bezier((bx - 178 * k, cy - 175 * k), (bx - 196 * k, cy - 295 * k), (bx - 128 * k, cy - 388 * k), (bx - 22 * k, cy - 404 * k)),
            _cubic_bezier((bx - 22 * k, cy - 404 * k), (bx + 98 * k, cy - 418 * k), (bx + 194 * k, cy - 342 * k), (bx + 198 * k, cy - 216 * k)),
            _quad_bezier((bx + 198 * k, cy - 216 * k), (bx + 112 * k, cy - 184 * k), (bx - 16 * k, cy - 218 * k)),
            _quad_bezier((bx - 16 * k, cy - 218 * k), (bx - 112 * k, cy - 216 * k), (bx - 178 * k, cy - 175 * k)),
        ])
        ld.polygon(mid_dome, fill=HAIR_MID)

    def _hair_highlights(ld):
        # Мягкие световые блики на волнах волос и холодный контровой свет по верхнему краю
        hi_wave1 = _smooth_poly([
            _quad_bezier((bx - 42 * k, cy - 356 * k), (bx + 32 * k, cy - 378 * k), (bx + 114 * k, cy - 332 * k)),
            _quad_bezier((bx + 114 * k, cy - 332 * k), (bx + 36 * k, cy - 344 * k), (bx - 42 * k, cy - 356 * k)),
        ])
        hi_wave2 = _smooth_poly([
            _quad_bezier((bx - 64 * k, cy - 294 * k), (bx + 18 * k, cy - 314 * k), (bx + 108 * k, cy - 266 * k)),
            _quad_bezier((bx + 108 * k, cy - 266 * k), (bx + 24 * k, cy - 278 * k), (bx - 64 * k, cy - 294 * k)),
        ])
        ld.polygon(hi_wave1, fill=HAIR_HI)
        ld.polygon(hi_wave2, fill=HAIR_HI)
        ld.arc([bx - 196 * k, cy - 434 * k, bx + 206 * k, cy - 160 * k], start=198, end=338, fill=HAIR_RIM, width=max(3, int(7 * k)))

    _draw_outlined_shape(
        canvas,
        hair_outer,
        fill=HAIR_DARK,
        ink=INK,
        width=W_OUT,
        shadow_fn=_hair_shading,
        hi_fn=_hair_highlights,
    )

    # Внутренние линии пробора и мягких прядей чёлки
    d = ImageDraw.Draw(canvas)
    d.line(_quad_bezier((bx - 68 * k, cy - 368 * k), (bx - 88 * k, cy - 285 * k), (bx - 78 * k, cy - 216 * k)), fill=INK, width=W_THIN)
    d.line(_quad_bezier((bx - 52 * k, cy - 336 * k), (bx - 12 * k, cy - 276 * k), (bx + 68 * k, cy - 224 * k)), fill=INK, width=W_THIN)
    d.line(_quad_bezier((bx - 66 * k, cy - 272 * k), (bx - 22 * k, cy - 224 * k), (bx + 44 * k, cy - 194 * k)), fill=INK, width=W_THIN)

    # 7. Акустическая гитара дредноут / фолк натурального тёплого дерева
    g_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gx, gy = bx + 10 * k, cy + 168 * k
    # Объёмная обечайка (боковая стенка корпуса снизу)
    dread_rim = _smooth_poly([
        _cubic_bezier((gx - 115 * k, gy - 112 * k), (gx - 222 * k, gy - 112 * k), (gx - 222 * k, gy + 132 * k), (gx - 108 * k, gy + 130 * k)),
        _cubic_bezier((gx - 108 * k, gy + 130 * k), (gx - 42 * k, gy + 128 * k), (gx - 14 * k, gy + 96 * k), (gx + 22 * k, gy + 94 * k)),
        _cubic_bezier((gx + 22 * k, gy + 94 * k), (gx + 68 * k, gy + 94 * k), (gx + 102 * k, gy + 74 * k), (gx + 104 * k, gy + 18 * k)),
        [(gx + 104 * k, gy - 24 * k)],
        _cubic_bezier((gx + 104 * k, gy - 24 * k), (gx + 98 * k, gy - 78 * k), (gx + 54 * k, gy - 92 * k), (gx + 14 * k, gy - 84 * k)),
        _cubic_bezier((gx + 14 * k, gy - 84 * k), (gx - 24 * k, gy - 78 * k), (gx - 54 * k, gy - 112 * k), (gx - 115 * k, gy - 112 * k)),
    ])
    _draw_outlined_shape(g_layer, dread_rim, fill=WOOD_DARK, ink=INK, width=W_OUT)

    # Верхняя дека акустической гитары (фигура «восьмёрка»)
    dread_top = _smooth_poly([
        _cubic_bezier((gx - 115 * k, gy - 118 * k), (gx - 216 * k, gy - 118 * k), (gx - 216 * k, gy + 114 * k), (gx - 108 * k, gy + 112 * k)),
        _cubic_bezier((gx - 108 * k, gy + 112 * k), (gx - 44 * k, gy + 110 * k), (gx - 16 * k, gy + 82 * k), (gx + 22 * k, gy + 80 * k)),
        _cubic_bezier((gx + 22 * k, gy + 80 * k), (gx + 68 * k, gy + 80 * k), (gx + 102 * k, gy + 60 * k), (gx + 102 * k, gy + 0 * k)),
        _cubic_bezier((gx + 102 * k, gy + 0 * k), (gx + 102 * k, gy - 68 * k), (gx + 58 * k, gy - 86 * k), (gx + 16 * k, gy - 78 * k)),
        _cubic_bezier((gx + 16 * k, gy - 78 * k), (gx - 22 * k, gy - 70 * k), (gx - 52 * k, gy - 118 * k), (gx - 115 * k, gy - 118 * k)),
    ])
    _draw_outlined_shape(
        g_layer,
        dread_top,
        fill=WOOD_TOP,
        ink=INK,
        width=W_MID,
        shadow_fn=lambda ld: ld.ellipse([gx - 215 * k, gy + 36 * k, gx + 110 * k, gy + 128 * k], fill=WOOD_EDGE),
        hi_fn=lambda ld: ld.ellipse([gx - 188 * k, gy - 108 * k, gx + 65 * k, gy - 26 * k], fill=WOOD_HI),
    )
    gd = ImageDraw.Draw(g_layer)
    # Резонаторное отверстие (розетка) с декоративным кольцом
    rx, ry = gx + 18 * k, gy - 2 * k
    gd.ellipse([rx - 44 * k, ry - 44 * k, rx + 44 * k, ry + 44 * k], fill=WOOD_HI, outline=INK, width=max(2, int(4 * k)))
    gd.ellipse([rx - 36 * k, ry - 36 * k, rx + 36 * k, ry + 36 * k], fill=(38, 22, 16, 255), outline=INK, width=W_THIN)
    # Чёрный каплевидный пикгард под розеткой
    pg_pts = _smooth_poly([
        _cubic_bezier((rx - 22 * k, ry + 34 * k), (rx + 18 * k, ry + 26 * k), (rx + 56 * k, ry + 36 * k), (rx + 64 * k, ry + 56 * k)),
        _cubic_bezier((rx + 64 * k, ry + 56 * k), (rx + 56 * k, ry + 78 * k), (rx - 14 * k, ry + 84 * k), (rx - 36 * k, ry + 64 * k)),
        _quad_bezier((rx - 36 * k, ry + 64 * k), (rx - 38 * k, ry + 44 * k), (rx - 22 * k, ry + 34 * k)),
    ])
    gd.polygon(pg_pts, fill=(32, 26, 24, 255), outline=INK)
    # Деревянный бридж со светлым порожком
    gd.rounded_rectangle([gx - 116 * k, gy - 38 * k, gx - 88 * k, gy + 38 * k], radius=int(6 * k), fill=WOOD_DARK, outline=INK, width=W_THIN)
    gd.line([(gx - 100 * k, gy - 32 * k), (gx - 100 * k, gy + 32 * k)], fill=(250, 246, 238, 255), width=max(2, int(4 * k)))
    # Гриф, лады, классическая голова грифа с 6 колками и 6 струнами
    gd.rectangle([gx + 86 * k, gy - 21 * k, gx + 372 * k, gy + 21 * k], fill=(82, 50, 34, 255), outline=INK, width=W_MID)
    for fx in range(int(gx + 116 * k), int(gx + 364 * k), max(1, int(32 * k))):
        gd.line([(fx, gy - 18 * k), (fx, gy + 18 * k)], fill=(215, 206, 194, 255), width=max(2, int(3.5 * k)))
    head_pts = [
        (gx + 370 * k, gy - 28 * k),
        (gx + 462 * k, gy - 32 * k),
        (gx + 468 * k, gy + 28 * k),
        (gx + 370 * k, gy + 26 * k),
    ]
    _draw_outlined_shape(g_layer, head_pts, fill=WOOD_DARK, ink=INK, width=W_MID)
    gd = ImageDraw.Draw(g_layer)
    # 3 колка сверху и 3 снизу
    for tx in (gx + 392 * k, gx + 418 * k, gx + 444 * k):
        gd.ellipse([tx - 7 * k, gy - 42 * k, tx + 7 * k, gy - 28 * k], fill=(215, 210, 202, 255), outline=INK, width=max(2, int(3 * k)))
        gd.ellipse([tx - 7 * k, gy + 26 * k, tx + 7 * k, gy + 40 * k], fill=(215, 210, 202, 255), outline=INK, width=max(2, int(3 * k)))
    for sy in (-13 * k, -7.5 * k, -2.5 * k, 2.5 * k, 7.5 * k, 13 * k):
        gd.line([(gx - 98 * k, gy + sy), (gx + 372 * k, gy + sy)], fill=(242, 236, 224, 225), width=max(2, int(2.6 * k)))
    g_rot = g_layer.rotate(20, resample=Image.Resampling.BICUBIC, center=(gx, gy))
    canvas.alpha_composite(g_rot)

    # 8. Руки с подвёрнутыми рукавами коричневой рубашки (поверх гитары)
    d = ImageDraw.Draw(canvas)
    # Правая рука (перебирает струны у розетки)
    d.rounded_rectangle([bx - 154 * k, cy + 62 * k, bx - 96 * k, cy + 162 * k], radius=int(24 * k), fill=SHIRT, outline=INK, width=W_OUT)
    # Подвёрнутый манжет правой руки
    d.rounded_rectangle([bx - 148 * k, cy + 136 * k, bx - 88 * k, cy + 164 * k], radius=int(10 * k), fill=SHIRT_HI, outline=INK, width=W_MID)
    # Предплечье и кисть правой руки
    d.rounded_rectangle([bx - 126 * k, cy + 156 * k, bx - 54 * k, cy + 202 * k], radius=int(20 * k), fill=SKIN, outline=INK, width=W_MID)
    # Левая рука (зажимает аккорд на грифе)
    d.rounded_rectangle([bx + 114 * k, cy + 60 * k, bx + 204 * k, cy + 112 * k], radius=int(22 * k), fill=SHIRT, outline=INK, width=W_OUT)
    d.rounded_rectangle([bx + 176 * k, cy + 54 * k, bx + 208 * k, cy + 108 * k], radius=int(10 * k), fill=SHIRT_HI, outline=INK, width=W_MID)
    d.ellipse([bx + 196 * k, cy + 48 * k, bx + 254 * k, cy + 102 * k], fill=SKIN, outline=INK, width=W_MID)

    return canvas


def build_avatar(out_size: int = 512, ss: int = 4) -> Image.Image:
    """Рендерит аватар в высоком разрешении (2048x2048 -> 512x512)."""
    img = draw_avatar_2(out_size * ss)
    return img.resize((out_size, out_size), Image.Resampling.LANCZOS)