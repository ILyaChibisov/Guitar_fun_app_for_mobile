"""Аватар 3: чиби-рокер с волнистыми русыми волосами, бирюзовыми глазами и розовой электрогитарой (HD 512x512)."""

import math
from PIL import Image, ImageDraw, ImageFilter

AVATAR_KEY = "studio_avatar_3"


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


def _draw_outlined_shape(canvas, pts, fill, ink, width=12, shadow_fn=None, hi_fn=None):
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


def draw_avatar_3(S: int) -> Image.Image:
    """Художественная 4x SSAA отрисовка чиби-рокера с розовой гитарой (S = 2048 -> 512)."""
    k = S / 1024.0
    cx, cy = S * 0.5, S * 0.5
    bx = cx - 16 * k

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    INK = (44, 28, 30, 255)
    W_OUT = max(4, int(11 * k))
    W_MID = max(3, int(8 * k))
    W_THIN = max(2, int(5 * k))

    SKIN = (252, 212, 190, 255)
    SKIN_SH = (232, 172, 148, 255)
    CHEEK = (244, 142, 134, 165)

    HAIR_DARK = (118, 76, 66, 255)
    HAIR_MID = (168, 118, 98, 255)
    HAIR_HI = (218, 174, 148, 255)

    LEATHER = (42, 44, 52, 255)
    LEATHER_SH = (24, 26, 32, 255)
    LEATHER_HI = (88, 94, 108, 255)
    TEE_GOLD = (212, 168, 114, 255)

    JEANS = (56, 86, 112, 255)
    JEANS_SH = (36, 58, 78, 255)
    CUFF = (112, 146, 172, 255)

    SHOE_DARK = (48, 42, 48, 255)
    SHOE_PINK = (236, 186, 198, 255)
    SHOE_WHITE = (248, 246, 248, 255)

    GUITAR_PINK = (236, 126, 168, 255)
    GUITAR_DARK = (186, 76, 120, 255)
    GUITAR_HI = (252, 178, 206, 255)

    # 1. Мягкая тень под ногами
    sh_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh_layer).ellipse(
        [bx - 165 * k, cy + 412 * k, bx + 205 * k, cy + 450 * k],
        fill=(0, 0, 0, 70),
    )
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(int(12 * k)))
    canvas.alpha_composite(sh_layer)
    d = ImageDraw.Draw(canvas)

    # 2. Ноги в синих джинсах с подворотами и чёрно-розовых кедах
    l_leg = _smooth_poly([
        [(bx - 104 * k, cy + 225 * k), (bx - 22 * k, cy + 225 * k), (bx - 42 * k, cy + 365 * k), (bx - 122 * k, cy + 365 * k)],
    ])
    _draw_outlined_shape(
        canvas,
        l_leg,
        fill=JEANS,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.rectangle([bx - 120 * k, cy + 225 * k, bx - 20 * k, cy + 268 * k], fill=JEANS_SH),
    )
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([bx - 126 * k, cy + 348 * k, bx - 38 * k, cy + 372 * k], radius=int(8 * k), fill=CUFF, outline=INK, width=W_MID)

    r_leg = _smooth_poly([
        [(bx - 22 * k, cy + 225 * k), (bx + 84 * k, cy + 225 * k), (bx + 144 * k, cy + 348 * k), (bx + 68 * k, cy + 365 * k), (bx + 10 * k, cy + 280 * k)],
    ])
    _draw_outlined_shape(
        canvas,
        r_leg,
        fill=JEANS,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.rectangle([bx - 20 * k, cy + 225 * k, bx + 95 * k, cy + 268 * k], fill=JEANS_SH),
    )
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([bx + 62 * k, cy + 342 * k, bx + 148 * k, cy + 366 * k], radius=int(8 * k), fill=CUFF, outline=INK, width=W_MID)

    # Кеды (вполоборота вправо, с розовыми мысками и шнурками)
    for sx, sy in [(bx - 116 * k, cy + 366 * k), (bx + 68 * k, cy + 360 * k)]:
        shoe_pts = _smooth_poly([
            [(sx, sy)],
            _quad_bezier((sx, sy), (sx - 8 * k, sy + 42 * k), (sx + 6 * k, sy + 64 * k)),
            _quad_bezier((sx + 6 * k, sy + 64 * k), (sx + 78 * k, sy + 72 * k), (sx + 132 * k, sy + 56 * k)),
            _quad_bezier((sx + 132 * k, sy + 56 * k), (sx + 142 * k, sy + 20 * k), (sx + 98 * k, sy + 12 * k)),
            [(sx + 76 * k, sy)],
        ])
        _draw_outlined_shape(
            canvas,
            shoe_pts,
            fill=SHOE_DARK,
            ink=INK,
            width=W_OUT,
            hi_fn=lambda ld, ox=sx, oy=sy: (
                ld.ellipse([ox + 82 * k, oy + 12 * k, ox + 142 * k, oy + 62 * k], fill=SHOE_PINK),
                ld.rectangle([ox - 4 * k, oy + 46 * k, ox + 144 * k, oy + 72 * k], fill=SHOE_WHITE),
            ),
        )
        d = ImageDraw.Draw(canvas)
        d.line([(sx + 4 * k, sy + 48 * k), (sx + 132 * k, sy + 48 * k)], fill=INK, width=W_THIN)
        for lx in (sx + 54 * k, sx + 72 * k):
            d.line([(lx, sy + 16 * k), (lx + 12 * k, sy + 6 * k)], fill=SHOE_PINK, width=W_THIN)

    # 3. Торс: золотисто-бежевая футболка с эмблемой + чёрная кожаная косуха с лацканами
    torso_pts = _smooth_poly([
        [(bx - 96 * k, cy + 52 * k), (bx + 96 * k, cy + 52 * k)],
        _quad_bezier((bx + 96 * k, cy + 52 * k), (bx + 112 * k, cy + 145 * k), (bx + 102 * k, cy + 234 * k)),
        [(bx - 102 * k, cy + 234 * k)],
        _quad_bezier((bx - 102 * k, cy + 234 * k), (bx - 112 * k, cy + 145 * k), (bx - 96 * k, cy + 52 * k)),
    ])
    _draw_outlined_shape(canvas, torso_pts, fill=TEE_GOLD, ink=INK, width=W_OUT)
    d = ImageDraw.Draw(canvas)
    # Декоративный принт на футболке
    d.ellipse([bx - 26 * k, cy + 86 * k, bx + 26 * k, cy + 134 * k], fill=(154, 108, 66, 255), outline=INK, width=W_THIN)
    d.ellipse([bx - 12 * k, cy + 98 * k, bx + 12 * k, cy + 122 * k], fill=(246, 232, 206, 255))

    # Полы чёрной косухи
    l_jacket = [(bx - 104 * k, cy + 48 * k), (bx - 32 * k, cy + 54 * k), (bx - 38 * k, cy + 236 * k), (bx - 108 * k, cy + 234 * k)]
    r_jacket = [(bx + 32 * k, cy + 54 * k), (bx + 104 * k, cy + 48 * k), (bx + 108 * k, cy + 234 * k), (bx + 38 * k, cy + 236 * k)]
    _draw_outlined_shape(canvas, l_jacket, fill=LEATHER, ink=INK, width=W_OUT)
    _draw_outlined_shape(canvas, r_jacket, fill=LEATHER, ink=INK, width=W_OUT)

    # Широкие лацканы с золотистыми заклёпками
    _draw_outlined_shape(
        canvas,
        [(bx - 82 * k, cy + 50 * k), (bx - 24 * k, cy + 78 * k), (bx - 52 * k, cy + 124 * k), (bx - 98 * k, cy + 84 * k)],
        fill=LEATHER_HI,
        ink=INK,
        width=W_MID,
    )
    _draw_outlined_shape(
        canvas,
        [(bx + 82 * k, cy + 50 * k), (bx + 24 * k, cy + 78 * k), (bx + 52 * k, cy + 124 * k), (bx + 98 * k, cy + 84 * k)],
        fill=LEATHER_HI,
        ink=INK,
        width=W_MID,
    )
    d = ImageDraw.Draw(canvas)
    for kx, ky in [(bx - 74 * k, cy + 66 * k), (bx + 74 * k, cy + 66 * k), (bx - 52 * k, cy + 108 * k), (bx + 52 * k, cy + 108 * k)]:
        d.ellipse([kx - 5 * k, ky - 5 * k, kx + 5 * k, ky + 5 * k], fill=(226, 198, 148, 255))

    # 4. Шея, левое ушко и чиби-голова вполоборота вправо-вверх
    d.rounded_rectangle([bx - 26 * k, cy - 4 * k, bx + 28 * k, cy + 58 * k], radius=int(14 * k), fill=SKIN, outline=INK, width=W_OUT)
    d.pieslice([bx - 32 * k, cy + 6 * k, bx + 32 * k, cy + 46 * k], start=0, end=180, fill=SKIN_SH)

    # Ухо слева (правое закрыто волосами)
    d.ellipse([bx - 196 * k, cy - 118 * k, bx - 128 * k, cy - 36 * k], fill=SKIN, outline=INK, width=W_OUT)
    d.ellipse([bx - 178 * k, cy - 96 * k, bx - 144 * k, cy - 56 * k], fill=SKIN_SH)

    head_pts = _smooth_poly([
        _cubic_bezier((bx - 166 * k, cy - 165 * k), (bx - 178 * k, cy - 38 * k), (bx - 96 * k, cy + 24 * k), (bx + 24 * k, cy + 20 * k)),
        _cubic_bezier((bx + 24 * k, cy + 20 * k), (bx + 148 * k, cy + 14 * k), (bx + 208 * k, cy - 52 * k), (bx + 194 * k, cy - 172 * k)),
        _cubic_bezier((bx + 194 * k, cy - 172 * k), (bx + 174 * k, cy - 304 * k), (bx + 88 * k, cy - 332 * k), (bx + 8 * k, cy - 332 * k)),
        _cubic_bezier((bx + 8 * k, cy - 332 * k), (bx - 76 * k, cy - 332 * k), (bx - 152 * k, cy - 302 * k), (bx - 166 * k, cy - 165 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        head_pts,
        fill=SKIN,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: (
            ld.pieslice([bx - 168 * k, cy - 88 * k, bx + 204 * k, cy + 24 * k], start=6, end=174, fill=SKIN_SH),
            ld.ellipse([bx - 154 * k, cy - 208 * k, bx + 188 * k, cy + 4 * k], fill=SKIN),
        ),
        hi_fn=lambda ld: (
            ld.ellipse([bx - 116 * k, cy - 56 * k, bx - 56 * k, cy - 26 * k], fill=CHEEK),
            ld.ellipse([bx + 114 * k, cy - 66 * k, bx + 168 * k, cy - 36 * k], fill=CHEEK),
        ),
    )
    d = ImageDraw.Draw(canvas)

    # 5. Большие бирюзово-синие глаза (взгляд направлен вверх-вправо) и милая улыбка
    l_brow = _quad_bezier((bx - 112 * k, cy - 178 * k), (bx - 72 * k, cy - 196 * k), (bx - 36 * k, cy - 176 * k)) + [
        (bx - 40 * k, cy - 164 * k),
        (bx - 110 * k, cy - 166 * k),
    ]
    r_brow = _quad_bezier((bx + 158 * k, cy - 186 * k), (bx + 122 * k, cy - 204 * k), (bx + 88 * k, cy - 184 * k)) + [
        (bx + 92 * k, cy - 172 * k),
        (bx + 156 * k, cy - 174 * k),
    ]
    d.polygon(l_brow, fill=INK)
    d.polygon(r_brow, fill=INK)

    for ex, ey, rx_w in [(bx - 64 * k, cy - 112 * k, 46 * k), (bx + 116 * k, cy - 122 * k, 40 * k)]:
        ry_h = 50 * k
        # Белок глаза и густая верхняя ресница
        d.ellipse([ex - rx_w, ey - ry_h, ex + rx_w, ey + ry_h], fill=(252, 254, 255, 255), outline=INK, width=W_MID)
        d.arc([ex - rx_w - 2 * k, ey - ry_h - 2 * k, ex + rx_w + 2 * k, ey + ry_h * 0.7], start=188, end=352, fill=INK, width=int(15 * k))
        # Сдвиг радужки вверх-вправо (взгляд наверх)
        ix, iy = ex + 6 * k, ey - 5 * k
        irx, iry = rx_w * 0.76, ry_h * 0.78
        d.ellipse([ix - irx, iy - iry, ix + irx, iy + iry], fill=(18, 48, 66, 255))
        d.pieslice([ix - irx * 0.86, iy - iry * 0.25, ix + irx * 0.86, iy + iry * 0.94], start=10, end=170, fill=(38, 146, 168, 255))
        d.pieslice([ix - irx * 0.62, iy + iry * 0.05, ix + irx * 0.62, iy + iry * 0.82], start=20, end=160, fill=(104, 214, 224, 255))
        # Зрачок
        d.ellipse([ix - irx * 0.46, iy - iry * 0.44, ix + irx * 0.46, iy + iry * 0.44], fill=(16, 22, 28, 255))
        # Крупный блик сверху-слева + малый блик снизу
        d.ellipse([ix - irx * 0.72, iy - iry * 0.78, ix - irx * 0.14, iy - iry * 0.18], fill=(255, 255, 255, 255))
        d.ellipse([ix + irx * 0.22, iy + iry * 0.32, ix + irx * 0.48, iy + iry * 0.58], fill=(255, 255, 255, 240))

    # Носик и кокетливая улыбка
    d.arc([bx + 36 * k, cy - 82 * k, bx + 50 * k, cy - 70 * k], start=210, end=350, fill=INK, width=max(2, int(4 * k)))
    smile_pts = _quad_bezier((bx + 14 * k, cy - 52 * k), (bx + 42 * k, cy - 30 * k), (bx + 68 * k, cy - 54 * k), steps=20)
    d.line(smile_pts, fill=INK, width=W_THIN, joint="curve")

    # 6. Пышная волнистая русо-каштановая причёска до плеч (плавные кривые Безье)
    hair_outer = _smooth_poly([
        # Нижние волнистые локоны за шеей и спиной слева
        [(bx - 122 * k, cy - 28 * k)],
        _quad_bezier((bx - 122 * k, cy - 28 * k), (bx - 154 * k, cy + 28 * k), (bx - 196 * k, cy + 36 * k)),
        _quad_bezier((bx - 196 * k, cy + 36 * k), (bx - 192 * k, cy + 12 * k), (bx - 186 * k, cy + 2 * k)),
        _quad_bezier((bx - 186 * k, cy + 2 * k), (bx - 236 * k, cy + 12 * k), (bx - 274 * k, cy - 14 * k)),
        _quad_bezier((bx - 274 * k, cy - 14 * k), (bx - 252 * k, cy - 34 * k), (bx - 238 * k, cy - 44 * k)),
        _quad_bezier((bx - 238 * k, cy - 44 * k), (bx - 294 * k, cy - 42 * k), (bx - 328 * k, cy - 76 * k)),
        _quad_bezier((bx - 328 * k, cy - 76 * k), (bx - 294 * k, cy - 96 * k), (bx - 272 * k, cy - 104 * k)),
        # Боковые мягкие волны слева
        _quad_bezier((bx - 272 * k, cy - 104 * k), (bx - 332 * k, cy - 118 * k), (bx - 364 * k, cy - 166 * k)),
        _quad_bezier((bx - 364 * k, cy - 166 * k), (bx - 324 * k, cy - 178 * k), (bx - 296 * k, cy - 178 * k)),
        _quad_bezier((bx - 296 * k, cy - 178 * k), (bx - 338 * k, cy - 208 * k), (bx - 344 * k, cy - 246 * k)),
        _quad_bezier((bx - 344 * k, cy - 246 * k), (bx - 304 * k, cy - 254 * k), (bx - 278 * k, cy - 252 * k)),
        # Пышная макушка с пробором и летящими прядями
        _cubic_bezier((bx - 278 * k, cy - 252 * k), (bx - 274 * k, cy - 368 * k), (bx - 168 * k, cy - 434 * k), (bx - 48 * k, cy - 424 * k)),
        _quad_bezier((bx - 48 * k, cy - 424 * k), (bx - 28 * k, cy - 452 * k), (bx + 2 * k, cy - 454 * k)),
        _quad_bezier((bx + 2 * k, cy - 454 * k), (bx + 4 * k, cy - 432 * k), (bx + 18 * k, cy - 424 * k)),
        _cubic_bezier((bx + 18 * k, cy - 424 * k), (bx + 128 * k, cy - 434 * k), (bx + 224 * k, cy - 368 * k), (bx + 236 * k, cy - 266 * k)),
        # Игривые кончики чёлки справа
        _quad_bezier((bx + 236 * k, cy - 266 * k), (bx + 266 * k, cy - 268 * k), (bx + 288 * k, cy - 254 * k)),
        _quad_bezier((bx + 288 * k, cy - 254 * k), (bx + 258 * k, cy - 234 * k), (bx + 236 * k, cy - 226 * k)),
        _quad_bezier((bx + 236 * k, cy - 226 * k), (bx + 258 * k, cy - 204 * k), (bx + 254 * k, cy - 178 * k)),
        _quad_bezier((bx + 254 * k, cy - 178 * k), (bx + 228 * k, cy - 182 * k), (bx + 206 * k, cy - 192 * k)),
        # Волна чёлки над лбом
        _quad_bezier((bx + 206 * k, cy - 192 * k), (bx + 158 * k, cy - 228 * k), (bx + 104 * k, cy - 238 * k)),
        _quad_bezier((bx + 104 * k, cy - 238 * k), (bx + 56 * k, cy - 246 * k), (bx + 12 * k, cy - 278 * k)),
        _quad_bezier((bx + 12 * k, cy - 278 * k), (bx - 42 * k, cy - 232 * k), (bx - 96 * k, cy - 226 * k)),
        _quad_bezier((bx - 96 * k, cy - 226 * k), (bx - 138 * k, cy - 186 * k), (bx - 144 * k, cy - 118 * k)),
        _quad_bezier((bx - 144 * k, cy - 118 * k), (bx - 188 * k, cy - 114 * k), (bx - 196 * k, cy - 76 * k)),
        _quad_bezier((bx - 196 * k, cy - 76 * k), (bx - 188 * k, cy - 36 * k), (bx - 122 * k, cy - 28 * k)),
    ])

    def _hair_shading(ld):
        # Светло-русый верхний объём волос
        mid_dome = _smooth_poly([
            _cubic_bezier((bx - 262 * k, cy - 236 * k), (bx - 256 * k, cy - 348 * k), (bx - 156 * k, cy - 412 * k), (bx - 36 * k, cy - 406 * k)),
            _cubic_bezier((bx - 36 * k, cy - 406 * k), (bx + 96 * k, cy - 416 * k), (bx + 204 * k, cy - 348 * k), (bx + 216 * k, cy - 236 * k)),
            _quad_bezier((bx + 216 * k, cy - 236 * k), (bx + 114 * k, cy - 224 * k), (bx + 12 * k, cy - 284 * k)),
            _quad_bezier((bx + 12 * k, cy - 284 * k), (bx - 96 * k, cy - 216 * k), (bx - 168 * k, cy - 156 * k)),
            _quad_bezier((bx - 168 * k, cy - 156 * k), (bx - 228 * k, cy - 168 * k), (bx - 262 * k, cy - 236 * k)),
        ])
        ld.polygon(mid_dome, fill=HAIR_MID)

    def _hair_highlights(ld):
        # Мягкие шелковистые блики на волнах причёски
        hi1 = _smooth_poly([
            _quad_bezier((bx - 196 * k, cy - 328 * k), (bx - 128 * k, cy - 366 * k), (bx - 48 * k, cy - 346 * k)),
            _quad_bezier((bx - 48 * k, cy - 346 * k), (bx - 124 * k, cy - 332 * k), (bx - 196 * k, cy - 328 * k)),
        ])
        hi2 = _smooth_poly([
            _quad_bezier((bx + 24 * k, cy - 356 * k), (bx + 104 * k, cy - 368 * k), (bx + 178 * k, cy - 322 * k)),
            _quad_bezier((bx + 178 * k, cy - 322 * k), (bx + 102 * k, cy - 334 * k), (bx + 24 * k, cy - 356 * k)),
        ])
        ld.polygon(hi1, fill=HAIR_HI)
        ld.polygon(hi2, fill=HAIR_HI)

    _draw_outlined_shape(
        canvas,
        hair_outer,
        fill=HAIR_DARK,
        ink=INK,
        width=W_OUT,
        shadow_fn=_hair_shading,
        hi_fn=_hair_highlights,
    )

    # Внутренние линии пробора и волн
    d = ImageDraw.Draw(canvas)
    d.line(_quad_bezier((bx + 6 * k, cy - 418 * k), (bx + 2 * k, cy - 342 * k), (bx + 12 * k, cy - 278 * k)), fill=INK, width=W_THIN)
    d.line(_quad_bezier((bx - 12 * k, cy - 362 * k), (bx - 64 * k, cy - 308 * k), (bx - 96 * k, cy - 226 * k)), fill=INK, width=W_THIN)
    d.line(_quad_bezier((bx + 28 * k, cy - 354 * k), (bx + 86 * k, cy - 294 * k), (bx + 148 * k, cy - 246 * k)), fill=INK, width=W_THIN)

    # 7. Розовая электрогитара Stratocaster
    g_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gx, gy = bx + 14 * k, cy + 166 * k
    strat_pts = _smooth_poly([
        _cubic_bezier((gx - 95 * k, gy - 114 * k), (gx - 224 * k, gy - 118 * k), (gx - 224 * k, gy + 118 * k), (gx - 95 * k, gy + 114 * k)),
        _cubic_bezier((gx - 95 * k, gy + 114 * k), (gx + 10 * k, gy + 110 * k), (gx + 85 * k, gy + 124 * k), (gx + 124 * k, gy + 94 * k)),
        _cubic_bezier((gx + 124 * k, gy + 94 * k), (gx + 138 * k, gy + 74 * k), (gx + 108 * k, gy + 58 * k), (gx + 104 * k, gy + 32 * k)),
        [(gx + 104 * k, gy - 32 * k)],
        _cubic_bezier((gx + 104 * k, gy - 32 * k), (gx + 112 * k, gy - 68 * k), (gx + 162 * k, gy - 84 * k), (gx + 148 * k, gy - 106 * k)),
        _cubic_bezier((gx + 148 * k, gy - 106 * k), (gx + 128 * k, gy - 126 * k), (gx + 22 * k, gy - 106 * k), (gx - 95 * k, gy - 114 * k)),
    ])
    _draw_outlined_shape(
        g_layer,
        strat_pts,
        fill=GUITAR_PINK,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.ellipse([gx - 220 * k, gy + 24 * k, gx + 140 * k, gy + 145 * k], fill=GUITAR_DARK),
        hi_fn=lambda ld: ld.ellipse([gx - 196 * k, gy - 108 * k, gx + 65 * k, gy - 32 * k], fill=GUITAR_HI),
    )
    gd = ImageDraw.Draw(g_layer)
    # Белый пикгард
    pg_pts = _smooth_poly([
        _cubic_bezier((gx - 68 * k, gy - 62 * k), (gx - 88 * k, gy + 10 * k), (gx - 42 * k, gy + 78 * k), (gx + 46 * k, gy + 76 * k)),
        _cubic_bezier((gx + 46 * k, gy + 76 * k), (gx + 92 * k, gy + 74 * k), (gx + 106 * k, gy + 48 * k), (gx + 104 * k, gy - 32 * k)),
        _cubic_bezier((gx + 104 * k, gy - 32 * k), (gx + 65 * k, gy - 68 * k), (gx - 18 * k, gy - 82 * k), (gx - 68 * k, gy - 62 * k)),
    ])
    gd.polygon(pg_pts, fill=(248, 246, 250, 255), outline=INK)
    gd.line(pg_pts + [pg_pts[0]], fill=INK, width=W_THIN, joint="curve")
    # Бридж, 3 звукоснимателя и 3 ручки
    gd.rounded_rectangle([gx - 128 * k, gy - 42 * k, gx - 92 * k, gy + 42 * k], radius=int(6 * k), fill=(212, 218, 226, 255), outline=INK, width=W_THIN)
    for px in (gx - 46 * k, gx - 10 * k, gx + 26 * k):
        gd.rounded_rectangle([px - 9 * k, gy - 36 * k, px + 9 * k, gy + 36 * k], radius=int(4 * k), fill=(228, 232, 240, 255), outline=INK, width=max(2, int(4 * k)))
    for kx, ky in [(gx - 28 * k, gy + 54 * k), (gx + 8 * k, gy + 54 * k), (gx + 42 * k, gy + 46 * k)]:
        gd.ellipse([kx - 9 * k, ky - 9 * k, kx + 9 * k, ky + 9 * k], fill=(255, 255, 255, 255), outline=INK, width=max(2, int(4 * k)))
    # Гриф, лады, светло-кленовая голова грифа с колками и 6 струн
    gd.rectangle([gx + 102 * k, gy - 22 * k, gx + 382 * k, gy + 22 * k], fill=(86, 56, 46, 255), outline=INK, width=W_MID)
    for fx in range(int(gx + 136 * k), int(gx + 372 * k), max(1, int(36 * k))):
        gd.line([(fx, gy - 18 * k), (fx, gy + 18 * k)], fill=(225, 230, 238, 255), width=max(2, int(4 * k)))
    head_pts = _smooth_poly([
        [(gx + 380 * k, gy - 28 * k)],
        _quad_bezier((gx + 380 * k, gy - 28 * k), (gx + 435 * k, gy - 36 * k), (gx + 476 * k, gy - 16 * k)),
        _quad_bezier((gx + 476 * k, gy - 16 * k), (gx + 482 * k, gy + 18 * k), (gx + 448 * k, gy + 32 * k)),
        _quad_bezier((gx + 448 * k, gy + 32 * k), (gx + 412 * k, gy + 34 * k), (gx + 380 * k, gy + 26 * k)),
    ])
    _draw_outlined_shape(g_layer, head_pts, fill=(224, 174, 126, 255), ink=INK, width=W_MID)
    gd = ImageDraw.Draw(g_layer)
    for tx in range(int(gx + 392 * k), int(gx + 462 * k), max(1, int(17 * k))):
        gd.ellipse([tx - 6 * k, gy - 42 * k, tx + 6 * k, gy - 28 * k], fill=(215, 224, 234, 255), outline=INK, width=max(2, int(3 * k)))
    for sy in (-13 * k, -6.5 * k, 0, 6.5 * k, 13 * k):
        gd.line([(gx - 108 * k, gy + sy), (gx + 380 * k, gy + sy)], fill=(242, 246, 250, 225), width=max(2, int(3 * k)))
    g_rot = g_layer.rotate(26, resample=Image.Resampling.BICUBIC, center=(gx, gy))
    canvas.alpha_composite(g_rot)

    # 8. Руки в кожаных рукавах с орнаментом на манжетах
    d = ImageDraw.Draw(canvas)
    # Правая рука (медиатор)
    d.rounded_rectangle([bx - 144 * k, cy + 74 * k, bx - 84 * k, cy + 178 * k], radius=int(24 * k), fill=LEATHER, outline=INK, width=W_OUT)
    d.rounded_rectangle([bx - 134 * k, cy + 152 * k, bx - 74 * k, cy + 184 * k], radius=int(10 * k), fill=LEATHER_HI, outline=INK, width=W_THIN)
    d.ellipse([bx - 114 * k, cy + 170 * k, bx - 54 * k, cy + 216 * k], fill=SKIN, outline=INK, width=W_MID)
    # Левая рука (на грифе)
    d.rounded_rectangle([bx + 114 * k, cy + 66 * k, bx + 196 * k, cy + 118 * k], radius=int(22 * k), fill=LEATHER, outline=INK, width=W_OUT)
    d.ellipse([bx + 188 * k, cy + 46 * k, bx + 246 * k, cy + 100 * k], fill=SKIN, outline=INK, width=W_MID)

    return canvas


def build_avatar(out_size: int = 512, ss: int = 4) -> Image.Image:
    """Рендерит аватар в высоком разрешении (2048x2048 -> 512x512)."""
    img = draw_avatar_3(out_size * ss)
    return img.resize((out_size, out_size), Image.Resampling.LANCZOS)