"""Аватар 9: кудрявая чиби-рокерша в чёрной косухе, рваных джинсах и с красной электрогитарой (HD 512x512)."""

import math
from PIL import Image, ImageDraw, ImageFilter

AVATAR_KEY = "studio_avatar_9"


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


def _draw_outlined_shape(canvas, pts, fill, ink, width=11, shadow_fn=None, hi_fn=None):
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


def draw_avatar_9(S: int) -> Image.Image:
    """Художественная 4x SSAA отрисовка кудрявой чиби-рокерши (S = 2048 -> 512)."""
    k = S / 1024.0
    cx, cy = S * 0.5, S * 0.5
    bx = cx - 10 * k

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    INK = (34, 22, 20, 255)
    W_OUT = max(4, int(11 * k))
    W_MID = max(3, int(8 * k))
    W_THIN = max(2, int(5 * k))

    SKIN = (252, 214, 190, 255)
    SKIN_SH = (232, 174, 148, 255)
    CHEEK = (242, 152, 144, 120)

    CURL_DARK = (54, 32, 24, 255)
    CURL_MID = (94, 58, 42, 255)
    CURL_HI = (146, 98, 72, 255)

    LEATHER = (36, 38, 46, 255)
    LEATHER_SH = (20, 22, 28, 255)
    LEATHER_HI = (86, 92, 108, 255)

    JEANS = (46, 48, 56, 255)
    JEANS_SH = (28, 30, 36, 255)

    GUITAR_RED = (208, 28, 44, 255)
    GUITAR_DARK = (142, 16, 26, 255)
    GUITAR_HI = (246, 86, 98, 255)

    # 1. Мягкая тень под ногами
    sh_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh_layer).ellipse(
        [bx - 195 * k, cy + 408 * k, bx + 215 * k, cy + 448 * k],
        fill=(0, 0, 0, 75),
    )
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(int(12 * k)))
    canvas.alpha_composite(sh_layer)
    d = ImageDraw.Draw(canvas)

    # 2. Задняя пышная облачная масса каштановых кудрей (рисуется позади фигуры)
    back_curls = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bcd = ImageDraw.Draw(back_curls)

    # Основной облачный объём кудрей вокруг головы и плеч
    curl_blobs = [
        # Верхний венец кудрей
        (bx - 148 * k, cy - 352 * k, 96 * k),
        (bx - 64 * k, cy - 388 * k, 104 * k),
        (bx + 34 * k, cy - 388 * k, 106 * k),
        (bx + 132 * k, cy - 356 * k, 98 * k),
        # Верхне-боковые локоны
        (bx - 232 * k, cy - 286 * k, 102 * k),
        (bx + 224 * k, cy - 288 * k, 104 * k),
        (bx - 282 * k, cy - 196 * k, 106 * k),
        (bx + 278 * k, cy - 198 * k, 106 * k),
        # Средне-боковые локоны
        (bx - 304 * k, cy - 98 * k, 108 * k),
        (bx + 302 * k, cy - 98 * k, 108 * k),
        (bx - 286 * k, cy + 4 * k, 104 * k),
        (bx + 286 * k, cy + 4 * k, 104 * k),
        # Нижние кудри за спиной и плечами
        (bx - 236 * k, cy + 96 * k, 96 * k),
        (bx + 236 * k, cy + 96 * k, 96 * k),
        (bx - 166 * k, cy + 156 * k, 88 * k),
        (bx + 166 * k, cy + 156 * k, 88 * k),
        (bx, cy + 148 * k, 145 * k),
    ]

    # Тёмная обводка всего облака кудрей
    for cx_b, cy_b, r_b in curl_blobs:
        bcd.ellipse([cx_b - r_b - W_OUT, cy_b - r_b - W_OUT, cx_b + r_b + W_OUT, cy_b + r_b + W_OUT], fill=INK)
    # Базовый тёмно-каштановый тон
    for cx_b, cy_b, r_b in curl_blobs:
        bcd.ellipse([cx_b - r_b, cy_b - r_b, cx_b + r_b, cy_b + r_b], fill=CURL_DARK)
    # Объёмные средние завитки и блики на верхних кудрях
    for cx_b, cy_b, r_b in curl_blobs[:-3]:
        bcd.ellipse([cx_b - r_b * 0.78, cy_b - r_b * 0.84, cx_b + r_b * 0.72, cy_b + r_b * 0.66], fill=CURL_MID)
        bcd.arc(
            [cx_b - r_b * 0.68, cy_b - r_b * 0.72, cx_b + r_b * 0.62, cy_b + r_b * 0.58],
            start=195,
            end=335,
            fill=CURL_HI,
            width=max(3, int(9 * k)),
        )
        bcd.arc(
            [cx_b - r_b * 0.86, cy_b - r_b * 0.86, cx_b + r_b * 0.86, cy_b + r_b * 0.86],
            start=25,
            end=165,
            fill=INK,
            width=W_THIN,
        )

    canvas.alpha_composite(back_curls)
    d = ImageDraw.Draw(canvas)

    # 3. Ноги в чёрных обтягивающих рваных джинсах и высоких рок-ботинках
    legs_pts = _smooth_poly([
        [(bx - 96 * k, cy + 216 * k), (bx + 96 * k, cy + 216 * k)],
        [(bx + 146 * k, cy + 356 * k), (bx + 76 * k, cy + 356 * k)],
        _quad_bezier((bx + 76 * k, cy + 356 * k), (bx + 34 * k, cy + 292 * k), (bx, cy + 272 * k)),
        _quad_bezier((bx, cy + 272 * k), (bx - 34 * k, cy + 292 * k), (bx - 76 * k, cy + 356 * k)),
        [(bx - 146 * k, cy + 356 * k)],
    ])
    _draw_outlined_shape(
        canvas,
        legs_pts,
        fill=JEANS,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.rectangle([bx - 140 * k, cy + 216 * k, bx + 140 * k, cy + 256 * k], fill=JEANS_SH),
    )
    d = ImageDraw.Draw(canvas)

    # Рваные прорези на коленях и бёдрах с нитками
    for rx_r, ry_r in [(bx - 104 * k, cy + 286 * k), (bx + 104 * k, cy + 286 * k)]:
        d.ellipse([rx_r - 22 * k, ry_r - 12 * k, rx_r + 22 * k, ry_r + 12 * k], fill=SKIN_SH, outline=INK, width=max(2, int(3.5 * k)))
        d.line([(rx_r - 18 * k, ry_r), (rx_r + 18 * k, ry_r)], fill=(215, 220, 228, 220), width=max(2, int(2.5 * k)))

    # Высокие чёрные рок-ботинки со шнуровкой
    l_boot = _smooth_poly([
        [(bx - 146 * k, cy + 324 * k)],
        _quad_bezier((bx - 146 * k, cy + 324 * k), (bx - 182 * k, cy + 362 * k), (bx - 192 * k, cy + 410 * k)),
        _quad_bezier((bx - 192 * k, cy + 410 * k), (bx - 126 * k, cy + 430 * k), (bx - 62 * k, cy + 412 * k)),
        [(bx - 66 * k, cy + 324 * k)],
    ])
    _draw_outlined_shape(
        canvas,
        l_boot,
        fill=LEATHER,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: ld.ellipse([bx - 180 * k, cy + 374 * k, bx - 122 * k, cy + 398 * k], fill=LEATHER_HI),
    )

    r_boot = _smooth_poly([
        [(bx + 66 * k, cy + 324 * k)],
        [(bx + 62 * k, cy + 412 * k)],
        _quad_bezier((bx + 62 * k, cy + 412 * k), (bx + 128 * k, cy + 430 * k), (bx + 196 * k, cy + 410 * k)),
        _quad_bezier((bx + 196 * k, cy + 410 * k), (bx + 186 * k, cy + 362 * k), (bx + 146 * k, cy + 324 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        r_boot,
        fill=LEATHER,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: ld.ellipse([bx + 126 * k, cy + 374 * k, bx + 184 * k, cy + 398 * k], fill=LEATHER_HI),
    )
    d = ImageDraw.Draw(canvas)
    d.line([(bx - 190 * k, cy + 402 * k), (bx - 64 * k, cy + 404 * k)], fill=INK, width=W_MID)
    d.line([(bx + 64 * k, cy + 404 * k), (bx + 194 * k, cy + 402 * k)], fill=INK, width=W_MID)
    for ly in (cy + 340 * k, cy + 356 * k, cy + 372 * k):
        d.line([(bx - 134 * k, ly), (bx - 96 * k, ly)], fill=(150, 158, 172, 255), width=W_THIN)
        d.line([(bx + 96 * k, ly), (bx + 134 * k, ly)], fill=(150, 158, 172, 255), width=W_THIN)

    # 4. Торс: тёмно-серая футболка + приталенная чёрная косуха с серебряными заклёпками
    torso_pts = _smooth_poly([
        [(bx - 94 * k, cy + 46 * k), (bx + 94 * k, cy + 46 * k)],
        _quad_bezier((bx + 94 * k, cy + 46 * k), (bx + 106 * k, cy + 136 * k), (bx + 96 * k, cy + 222 * k)),
        [(bx - 96 * k, cy + 222 * k)],
        _quad_bezier((bx - 96 * k, cy + 222 * k), (bx - 106 * k, cy + 136 * k), (bx - 94 * k, cy + 46 * k)),
    ])
    _draw_outlined_shape(canvas, torso_pts, fill=(68, 72, 82, 255), ink=INK, width=W_OUT)

    l_jacket = [(bx - 98 * k, cy + 44 * k), (bx - 28 * k, cy + 50 * k), (bx - 34 * k, cy + 222 * k), (bx - 100 * k, cy + 220 * k)]
    r_jacket = [(bx + 28 * k, cy + 50 * k), (bx + 98 * k, cy + 44 * k), (bx + 100 * k, cy + 220 * k), (bx + 34 * k, cy + 222 * k)]
    _draw_outlined_shape(canvas, l_jacket, fill=LEATHER, ink=INK, width=W_OUT)
    _draw_outlined_shape(canvas, r_jacket, fill=LEATHER, ink=INK, width=W_OUT)

    _draw_outlined_shape(
        canvas,
        [(bx - 78 * k, cy + 46 * k), (bx - 22 * k, cy + 74 * k), (bx - 48 * k, cy + 118 * k), (bx - 92 * k, cy + 80 * k)],
        fill=LEATHER_HI,
        ink=INK,
        width=W_MID,
    )
    _draw_outlined_shape(
        canvas,
        [(bx + 78 * k, cy + 46 * k), (bx + 22 * k, cy + 74 * k), (bx + 48 * k, cy + 118 * k), (bx + 92 * k, cy + 80 * k)],
        fill=LEATHER_HI,
        ink=INK,
        width=W_MID,
    )
    d = ImageDraw.Draw(canvas)
    for kx, ky in [(bx - 70 * k, cy + 62 * k), (bx + 70 * k, cy + 62 * k), (bx - 48 * k, cy + 102 * k), (bx + 48 * k, cy + 102 * k)]:
        d.ellipse([kx - 4.5 * k, ky - 4.5 * k, kx + 4.5 * k, ky + 4.5 * k], fill=(215, 224, 236, 255))

    # 5. Шея и милое личико чиби-девушки
    d.rounded_rectangle([bx - 26 * k, cy - 8 * k, bx + 26 * k, cy + 54 * k], radius=int(13 * k), fill=SKIN, outline=INK, width=W_OUT)
    d.pieslice([bx - 30 * k, cy + 2 * k, bx + 30 * k, cy + 40 * k], start=0, end=180, fill=SKIN_SH)

    head_pts = _smooth_poly([
        _cubic_bezier((bx - 166 * k, cy - 168 * k), (bx - 178 * k, cy - 42 * k), (bx - 108 * k, cy + 18 * k), (bx, cy + 20 * k)),
        _cubic_bezier((bx, cy + 20 * k), (bx + 108 * k, cy + 18 * k), (bx + 178 * k, cy - 42 * k), (bx + 166 * k, cy - 168 * k)),
        _cubic_bezier((bx + 166 * k, cy - 168 * k), (bx + 150 * k, cy - 296 * k), (bx + 76 * k, cy - 324 * k), (bx, cy - 324 * k)),
        _cubic_bezier((bx, cy - 324 * k), (bx - 76 * k, cy - 324 * k), (bx - 150 * k, cy - 296 * k), (bx - 166 * k, cy - 168 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        head_pts,
        fill=SKIN,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: (
            ld.pieslice([bx - 168 * k, cy - 88 * k, bx + 168 * k, cy + 22 * k], start=6, end=174, fill=SKIN_SH),
            ld.ellipse([bx - 156 * k, cy - 204 * k, bx + 156 * k, cy + 4 * k], fill=SKIN),
        ),
        hi_fn=lambda ld: (
            ld.ellipse([bx - 134 * k, cy - 64 * k, bx - 84 * k, cy - 38 * k], fill=CHEEK),
            ld.ellipse([bx + 84 * k, cy - 64 * k, bx + 134 * k, cy - 38 * k], fill=CHEEK),
        ),
    )
    d = ImageDraw.Draw(canvas)

    # 6. Выразительные брови, большие тёмно-карие глаза со стрелками и лёгкая улыбка
    l_brow = _quad_bezier((bx - 122 * k, cy - 168 * k), (bx - 82 * k, cy - 188 * k), (bx - 42 * k, cy - 166 * k)) + [
        (bx - 46 * k, cy - 154 * k),
        (bx - 120 * k, cy - 156 * k),
    ]
    r_brow = _quad_bezier((bx + 122 * k, cy - 168 * k), (bx + 82 * k, cy - 188 * k), (bx + 42 * k, cy - 166 * k)) + [
        (bx + 46 * k, cy - 154 * k),
        (bx + 120 * k, cy - 156 * k),
    ]
    d.polygon(l_brow, fill=CURL_DARK)
    d.polygon(r_brow, fill=CURL_DARK)

    for ex, s_dir in [(bx - 78 * k, -1), (bx + 78 * k, 1)]:
        ey = cy - 108 * k
        rx_w, ry_h = 40 * k, 42 * k
        d.ellipse([ex - rx_w, ey - ry_h, ex + rx_w, ey + ry_h], fill=(252, 254, 255, 255), outline=INK, width=W_MID)
        # Густые подводка и реснички по внешнему краю
        d.arc([ex - rx_w - 3 * k, ey - ry_h - 3 * k, ex + rx_w + 3 * k, ey + ry_h * 0.72], start=188, end=352, fill=INK, width=int(15 * k))
        d.line([(ex + s_dir * 38 * k, ey - 16 * k), (ex + s_dir * 52 * k, ey - 28 * k)], fill=INK, width=W_MID)
        # Тёмно-каряя радужка
        ir = 29 * k
        d.ellipse([ex - ir, ey - ir, ex + ir, ey + ir], fill=(42, 26, 20, 255))
        d.pieslice([ex - ir * 0.85, ey - ir * 0.25, ex + ir * 0.85, ey + ir * 0.92], start=10, end=170, fill=(104, 66, 46, 255))
        d.ellipse([ex - 14 * k, ey - 14 * k, ex + 14 * k, ey + 14 * k], fill=(16, 12, 10, 255))
        # Яркие световые блики
        d.ellipse([ex - 20 * k, ey - 22 * k, ex - 3 * k, ey - 5 * k], fill=(255, 255, 255, 255))
        d.ellipse([ex + 7 * k, ey + 8 * k, ex + 16 * k, ey + 17 * k], fill=(255, 255, 255, 240))

    # Аккуратный носик и уверенная полуулыбка
    d.arc([bx - 6 * k, cy - 72 * k, bx + 8 * k, cy - 60 * k], start=20, end=160, fill=SKIN_SH, width=max(2, int(4 * k)))
    smile_pts = _quad_bezier((bx - 28 * k, cy - 44 * k), (bx, cy - 26 * k), (bx + 28 * k, cy - 44 * k), steps=20)
    d.line(smile_pts, fill=INK, width=W_THIN, joint="curve")

    # 7. Передние кудрявые пряди, обрамляющие лицо и лоб (поверх головы)
    front_curls = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    fcd = ImageDraw.Draw(front_curls)
    front_blobs = [
        # Объёмный локон чёлки в центре-слева
        (bx - 42 * k, cy - 268 * k, 58 * k),
        (bx - 16 * k, cy - 232 * k, 38 * k),
        (bx + 36 * k, cy - 264 * k, 54 * k),
        # Боковые каскадные локоны вдоль щёк
        (bx - 178 * k, cy - 204 * k, 62 * k),
        (bx + 178 * k, cy - 204 * k, 62 * k),
        (bx - 196 * k, cy - 116 * k, 64 * k),
        (bx + 196 * k, cy - 116 * k, 64 * k),
        (bx - 188 * k, cy - 28 * k, 60 * k),
        (bx + 188 * k, cy - 28 * k, 60 * k),
        (bx - 164 * k, cy + 48 * k, 52 * k),
        (bx + 164 * k, cy + 48 * k, 52 * k),
    ]

    for cx_f, cy_f, r_f in front_blobs:
        fcd.ellipse([cx_f - r_f - W_MID, cy_f - r_f - W_MID, cx_f + r_f + W_MID, cy_f + r_f + W_MID], fill=INK)
    for cx_f, cy_f, r_f in front_blobs:
        fcd.ellipse([cx_f - r_f, cy_f - r_f, cx_f + r_f, cy_f + r_f], fill=CURL_MID)
        fcd.arc(
            [cx_f - r_f * 0.72, cy_f - r_f * 0.76, cx_f + r_f * 0.68, cy_f + r_f * 0.64],
            start=195,
            end=335,
            fill=CURL_HI,
            width=max(3, int(7 * k)),
        )
        fcd.arc(
            [cx_f - r_f * 0.85, cy_f - r_f * 0.85, cx_f + r_f * 0.85, cy_f + r_f * 0.85],
            start=30,
            end=160,
            fill=INK,
            width=max(2, int(4 * k)),
        )

    canvas.alpha_composite(front_curls)

    # 8. Красная электрогитара Stratocaster с чёрным пикгардом
    g_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gx, gy = bx + 12 * k, cy + 162 * k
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
        fill=GUITAR_RED,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.ellipse([gx - 220 * k, gy + 24 * k, gx + 140 * k, gy + 145 * k], fill=GUITAR_DARK),
        hi_fn=lambda ld: ld.ellipse([gx - 196 * k, gy - 108 * k, gx + 65 * k, gy - 32 * k], fill=GUITAR_HI),
    )
    gd = ImageDraw.Draw(g_layer)
    # Чёрный пикгард с белой окантовкой (как на референсе)
    pg_pts = _smooth_poly([
        _cubic_bezier((gx - 68 * k, gy - 62 * k), (gx - 88 * k, gy + 10 * k), (gx - 42 * k, gy + 78 * k), (gx + 46 * k, gy + 76 * k)),
        _cubic_bezier((gx + 46 * k, gy + 76 * k), (gx + 92 * k, gy + 74 * k), (gx + 106 * k, gy + 48 * k), (gx + 104 * k, gy - 32 * k)),
        _cubic_bezier((gx + 104 * k, gy - 32 * k), (gx + 65 * k, gy - 68 * k), (gx - 18 * k, gy - 82 * k), (gx - 68 * k, gy - 62 * k)),
    ])
    gd.polygon(pg_pts, fill=(28, 30, 36, 255), outline=(232, 236, 244, 255))
    gd.line(pg_pts + [pg_pts[0]], fill=(232, 236, 244, 255), width=max(2, int(3.5 * k)))
    # Бридж, 3 белых звукоснимателя и ручки
    gd.rounded_rectangle([gx - 128 * k, gy - 42 * k, gx - 92 * k, gy + 42 * k], radius=int(6 * k), fill=(210, 218, 228, 255), outline=INK, width=W_THIN)
    for px in (gx - 46 * k, gx - 10 * k, gx + 26 * k):
        gd.rounded_rectangle([px - 9 * k, gy - 36 * k, px + 9 * k, gy + 36 * k], radius=int(4 * k), fill=(238, 242, 248, 255), outline=INK, width=max(2, int(4 * k)))
    for kx, ky in [(gx - 28 * k, gy + 54 * k), (gx + 8 * k, gy + 54 * k), (gx + 42 * k, gy + 46 * k)]:
        gd.ellipse([kx - 9 * k, ky - 9 * k, kx + 9 * k, ky + 9 * k], fill=(242, 244, 248, 255), outline=INK, width=max(2, int(4 * k)))
    # Гриф, лады, красная голова грифа с колками и 6 струн
    gd.rectangle([gx + 102 * k, gy - 22 * k, gx + 382 * k, gy + 22 * k], fill=(78, 50, 42, 255), outline=INK, width=W_MID)
    for fx in range(int(gx + 136 * k), int(gx + 372 * k), max(1, int(36 * k))):
        gd.line([(fx, gy - 18 * k), (fx, gy + 18 * k)], fill=(225, 228, 236, 255), width=max(2, int(4 * k)))
    head_pts = _smooth_poly([
        [(gx + 380 * k, gy - 28 * k)],
        _quad_bezier((gx + 380 * k, gy - 28 * k), (gx + 435 * k, gy - 36 * k), (gx + 476 * k, gy - 16 * k)),
        _quad_bezier((gx + 476 * k, gy - 16 * k), (gx + 482 * k, gy + 18 * k), (gx + 448 * k, gy + 32 * k)),
        _quad_bezier((gx + 448 * k, gy + 32 * k), (gx + 412 * k, gy + 34 * k), (gx + 380 * k, gy + 26 * k)),
    ])
    _draw_outlined_shape(g_layer, head_pts, fill=GUITAR_RED, ink=INK, width=W_MID)
    gd = ImageDraw.Draw(g_layer)
    for tx in range(int(gx + 392 * k), int(gx + 462 * k), max(1, int(17 * k))):
        gd.ellipse([tx - 6 * k, gy - 42 * k, tx + 6 * k, gy - 28 * k], fill=(215, 224, 234, 255), outline=INK, width=max(2, int(3 * k)))
    for sy in (-13 * k, -6.5 * k, 0, 6.5 * k, 13 * k):
        gd.line([(gx - 108 * k, gy + sy), (gx + 380 * k, gy + sy)], fill=(242, 246, 250, 225), width=max(2, int(3 * k)))
    g_rot = g_layer.rotate(24, resample=Image.Resampling.BICUBIC, center=(gx, gy))
    canvas.alpha_composite(g_rot)

    # 9. Руки в чёрных кожаных рукавах поверх гитары
    d = ImageDraw.Draw(canvas)
    # Правая рука (над струнами)
    d.rounded_rectangle([bx - 144 * k, cy + 62 * k, bx - 86 * k, cy + 162 * k], radius=int(24 * k), fill=LEATHER, outline=INK, width=W_OUT)
    d.rounded_rectangle([bx - 134 * k, cy + 138 * k, bx - 78 * k, cy + 166 * k], radius=int(10 * k), fill=LEATHER_HI, outline=INK, width=W_THIN)
    d.ellipse([bx - 114 * k, cy + 154 * k, bx - 54 * k, cy + 202 * k], fill=SKIN, outline=INK, width=W_MID)
    # Левая рука (на грифе)
    d.rounded_rectangle([bx + 104 * k, cy + 56 * k, bx + 186 * k, cy + 108 * k], radius=int(22 * k), fill=LEATHER, outline=INK, width=W_OUT)
    d.ellipse([bx + 176 * k, cy + 38 * k, bx + 234 * k, cy + 92 * k], fill=SKIN, outline=INK, width=W_MID)

    return canvas


def build_avatar(out_size: int = 512, ss: int = 4) -> Image.Image:
    """Рендерит аватар в высоком разрешении (2048x2048 -> 512x512)."""
    img = draw_avatar_9(out_size * ss)
    return img.resize((out_size, out_size), Image.Resampling.LANCZOS)