"""Аватар 7: чиби-гитарист в больших студийных наушниках с малиново-красной электрогитарой (HD 512x512)."""

from PIL import Image, ImageDraw, ImageFilter

AVATAR_KEY = "studio_avatar_7"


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


def draw_avatar_7(S: int) -> Image.Image:
    """Художественная 4x SSAA отрисовка чиби-гитариста в наушниках (S = 2048 -> 512)."""
    k = S / 1024.0
    cx, cy = S * 0.5, S * 0.5
    bx = cx - 14 * k

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    INK = (44, 28, 28, 255)
    W_OUT = max(4, int(11 * k))
    W_MID = max(3, int(8 * k))
    W_THIN = max(2, int(5 * k))

    SKIN = (252, 214, 190, 255)
    SKIN_SH = (232, 174, 148, 255)
    CHEEK = (244, 146, 142, 150)

    HAIR_DARK = (118, 66, 42, 255)
    HAIR_MID = (164, 98, 62, 255)
    HAIR_HI = (206, 138, 96, 255)

    HP_BLUE = (72, 134, 184, 255)
    HP_BLUE_HI = (128, 188, 232, 255)
    HP_SILVER = (202, 212, 224, 255)
    HP_PAD = (52, 58, 72, 255)

    TEE_WHITE = (248, 248, 250, 255)
    TEE_SH = (214, 220, 232, 255)

    JEANS = (58, 128, 182, 255)
    JEANS_SH = (38, 94, 142, 255)

    SHOE_RED = (166, 46, 78, 255)
    SHOE_WHITE = (250, 248, 250, 255)

    GUITAR_CRIMSON = (224, 48, 86, 255)
    GUITAR_DARK = (162, 24, 56, 255)
    GUITAR_HI = (248, 108, 136, 255)

    # 1. Мягкая тень под ногами
    sh_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh_layer).ellipse(
        [bx - 185 * k, cy + 412 * k, bx + 205 * k, cy + 448 * k],
        fill=(0, 0, 0, 65),
    )
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(int(12 * k)))
    canvas.alpha_composite(sh_layer)
    d = ImageDraw.Draw(canvas)

    # 2. Ноги в синих джинсах и бордово-белых кедах
    l_leg = _smooth_poly([
        [(bx - 102 * k, cy + 232 * k), (bx - 16 * k, cy + 232 * k), (bx - 36 * k, cy + 372 * k), (bx - 122 * k, cy + 372 * k)],
    ])
    _draw_outlined_shape(
        canvas,
        l_leg,
        fill=JEANS,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.rectangle([bx - 120 * k, cy + 232 * k, bx - 12 * k, cy + 276 * k], fill=JEANS_SH),
    )

    r_leg = _smooth_poly([
        [(bx - 16 * k, cy + 232 * k), (bx + 94 * k, cy + 232 * k), (bx + 118 * k, cy + 372 * k), (bx + 32 * k, cy + 372 * k), (bx + 6 * k, cy + 286 * k)],
    ])
    _draw_outlined_shape(
        canvas,
        r_leg,
        fill=JEANS,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.rectangle([bx - 16 * k, cy + 232 * k, bx + 100 * k, cy + 276 * k], fill=JEANS_SH),
    )

    # Бордово-белые кеды
    for sx, sy in [(bx - 138 * k, cy + 368 * k), (bx + 28 * k, cy + 368 * k)]:
        w_s = 124 * k
        shoe_pts = _smooth_poly([
            [(sx + 16 * k, sy)],
            _quad_bezier((sx + 16 * k, sy), (sx - 6 * k, sy + 36 * k), (sx, sy + 64 * k)),
            _quad_bezier((sx, sy + 64 * k), (sx + w_s * 0.5, sy + 74 * k), (sx + w_s, sy + 64 * k)),
            _quad_bezier((sx + w_s, sy + 64 * k), (sx + w_s + 6 * k, sy + 36 * k), (sx + w_s - 16 * k, sy)),
        ])
        _draw_outlined_shape(
            canvas,
            shoe_pts,
            fill=SHOE_RED,
            ink=INK,
            width=W_OUT,
            hi_fn=lambda ld, ox=sx, oy=sy, ws=w_s: (
                ld.ellipse([ox + 68 * k, oy + 18 * k, ox + ws + 4 * k, oy + 62 * k], fill=SHOE_WHITE),
                ld.rectangle([ox - 4 * k, oy + 48 * k, ox + ws + 4 * k, oy + 74 * k], fill=SHOE_WHITE),
            ),
        )
        d = ImageDraw.Draw(canvas)
        d.line([(sx + 2 * k, sy + 50 * k), (sx + w_s - 2 * k, sy + 50 * k)], fill=INK, width=W_THIN)
        for ly in (sy + 14 * k, sy + 28 * k):
            d.line([(sx + 34 * k, ly), (sx + 68 * k, ly)], fill=SHOE_WHITE, width=W_THIN)

    # 3. Торс: свободная белая футболка и серый гитарный ремень
    torso_pts = _smooth_poly([
        [(bx - 108 * k, cy + 54 * k), (bx + 108 * k, cy + 54 * k)],
        _quad_bezier((bx + 108 * k, cy + 54 * k), (bx + 126 * k, cy + 150 * k), (bx + 116 * k, cy + 242 * k)),
        [(bx - 116 * k, cy + 242 * k)],
        _quad_bezier((bx - 116 * k, cy + 242 * k), (bx - 126 * k, cy + 150 * k), (bx - 108 * k, cy + 54 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        torso_pts,
        fill=TEE_WHITE,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.rectangle([bx - 120 * k, cy + 206 * k, bx + 120 * k, cy + 246 * k], fill=TEE_SH),
    )
    d = ImageDraw.Draw(canvas)
    # Вырез воротника футболки
    d.arc([bx - 42 * k, cy + 40 * k, bx + 42 * k, cy + 84 * k], start=10, end=170, fill=INK, width=W_MID)

    # Серый гитарный ремень через правое плечо
    strap_pts = [(bx + 54 * k, cy + 50 * k), (bx + 94 * k, cy + 54 * k), (bx + 78 * k, cy + 172 * k), (bx + 38 * k, cy + 168 * k)]
    _draw_outlined_shape(canvas, strap_pts, fill=(96, 102, 118, 255), ink=INK, width=W_MID)

    # 4. Дужка больших студийных наушников за головой
    d = ImageDraw.Draw(canvas)
    d.arc(
        [bx - 216 * k, cy - 392 * k, bx + 216 * k, cy + 20 * k],
        start=182,
        end=358,
        fill=HP_BLUE,
        width=int(26 * k),
    )
    d.arc(
        [bx - 228 * k, cy - 404 * k, bx + 228 * k, cy + 32 * k],
        start=182,
        end=358,
        fill=INK,
        width=W_OUT,
    )

    # 5. Шея и весёлая чиби-голова
    d.rounded_rectangle([bx - 30 * k, cy + 2 * k, bx + 30 * k, cy + 64 * k], radius=int(14 * k), fill=SKIN, outline=INK, width=W_OUT)
    d.pieslice([bx - 36 * k, cy + 12 * k, bx + 36 * k, cy + 52 * k], start=0, end=180, fill=SKIN_SH)

    head_pts = _smooth_poly([
        _cubic_bezier((bx - 178 * k, cy - 160 * k), (bx - 190 * k, cy - 34 * k), (bx - 118 * k, cy + 26 * k), (bx, cy + 28 * k)),
        _cubic_bezier((bx, cy + 28 * k), (bx + 118 * k, cy + 26 * k), (bx + 190 * k, cy - 34 * k), (bx + 178 * k, cy - 160 * k)),
        _cubic_bezier((bx + 178 * k, cy - 160 * k), (bx + 162 * k, cy - 300 * k), (bx + 82 * k, cy - 328 * k), (bx, cy - 328 * k)),
        _cubic_bezier((bx, cy - 328 * k), (bx - 82 * k, cy - 328 * k), (bx - 162 * k, cy - 300 * k), (bx - 178 * k, cy - 160 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        head_pts,
        fill=SKIN,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: (
            ld.pieslice([bx - 180 * k, cy - 86 * k, bx + 180 * k, cy + 30 * k], start=6, end=174, fill=SKIN_SH),
            ld.ellipse([bx - 168 * k, cy - 202 * k, bx + 168 * k, cy + 10 * k], fill=SKIN),
        ),
        hi_fn=lambda ld: (
            ld.ellipse([bx - 148 * k, cy - 92 * k, bx - 92 * k, cy - 62 * k], fill=CHEEK),
            ld.ellipse([bx + 92 * k, cy - 92 * k, bx + 148 * k, cy - 62 * k], fill=CHEEK),
        ),
    )
    d = ImageDraw.Draw(canvas)

    # 6. Приподнятые брови, жмурящиеся от смеха дуги глаз и широкий открытый смеющийся рот
    d.arc([bx - 122 * k, cy - 184 * k, bx - 54 * k, cy - 134 * k], start=200, end=340, fill=HAIR_DARK, width=int(10 * k))
    d.arc([bx + 54 * k, cy - 184 * k, bx + 122 * k, cy - 134 * k], start=200, end=340, fill=HAIR_DARK, width=int(10 * k))

    # Счастливые жмурящиеся глазки-дуги
    d.arc([bx - 118 * k, cy - 128 * k, bx - 44 * k, cy - 72 * k], start=195, end=345, fill=INK, width=int(13 * k))
    d.arc([bx + 44 * k, cy - 128 * k, bx + 118 * k, cy - 72 * k], start=195, end=345, fill=INK, width=int(13 * k))

    # Носик
    d.arc([bx - 8 * k, cy - 78 * k, bx + 10 * k, cy - 64 * k], start=250, end=110, fill=INK, width=max(2, int(4.5 * k)))

    # Широкий открытый смех
    mouth_pts = _smooth_poly([
        _quad_bezier((bx - 64 * k, cy - 52 * k), (bx, cy - 46 * k), (bx + 64 * k, cy - 52 * k)),
        _cubic_bezier((bx + 64 * k, cy - 52 * k), (bx + 58 * k, cy + 14 * k), (bx - 58 * k, cy + 14 * k), (bx - 64 * k, cy - 52 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        mouth_pts,
        fill=(146, 44, 56, 255),
        ink=INK,
        width=W_MID,
        hi_fn=lambda ld: ld.pieslice([bx - 42 * k, cy - 26 * k, bx + 42 * k, cy + 14 * k], start=0, end=180, fill=(238, 118, 128, 255)),
    )
    d = ImageDraw.Draw(canvas)
    # Белая полоска верхних зубов
    teeth_pts = _smooth_poly([
        _quad_bezier((bx - 54 * k, cy - 51 * k), (bx, cy - 46 * k), (bx + 54 * k, cy - 51 * k)),
        _quad_bezier((bx + 54 * k, cy - 51 * k), (bx, cy - 34 * k), (bx - 54 * k, cy - 51 * k)),
    ])
    d.polygon(teeth_pts, fill=(255, 255, 255, 255))

    # 7. Пышная каштановая вихрастая причёска с зачёсом вправо
    hair_outer = _smooth_poly([
        [(bx - 166 * k, cy - 144 * k)],
        _quad_bezier((bx - 166 * k, cy - 144 * k), (bx - 196 * k, cy - 216 * k), (bx - 182 * k, cy - 274 * k)),
        _quad_bezier((bx - 182 * k, cy - 274 * k), (bx - 156 * k, cy - 328 * k), (bx - 108 * k, cy - 356 * k)),
        # Главный высокий вихор сверху
        _quad_bezier((bx - 108 * k, cy - 356 * k), (bx - 76 * k, cy - 426 * k), (bx - 8 * k, cy - 456 * k)),
        _quad_bezier((bx - 8 * k, cy - 456 * k), (bx - 14 * k, cy - 418 * k), (bx - 4 * k, cy - 398 * k)),
        _quad_bezier((bx - 4 * k, cy - 398 * k), (bx + 56 * k, cy - 418 * k), (bx + 104 * k, cy - 396 * k)),
        _quad_bezier((bx + 104 * k, cy - 396 * k), (bx + 94 * k, cy - 368 * k), (bx + 84 * k, cy - 354 * k)),
        # Боковые вихры справа
        _quad_bezier((bx + 84 * k, cy - 354 * k), (bx + 148 * k, cy - 364 * k), (bx + 186 * k, cy - 336 * k)),
        _quad_bezier((bx + 186 * k, cy - 336 * k), (bx + 166 * k, cy - 304 * k), (bx + 148 * k, cy - 292 * k)),
        _quad_bezier((bx + 148 * k, cy - 292 * k), (bx + 194 * k, cy - 282 * k), (bx + 214 * k, cy - 252 * k)),
        _quad_bezier((bx + 214 * k, cy - 252 * k), (bx + 188 * k, cy - 232 * k), (bx + 168 * k, cy - 224 * k)),
        _quad_bezier((bx + 168 * k, cy - 224 * k), (bx + 184 * k, cy - 182 * k), (bx + 168 * k, cy - 144 * k)),
        # Линия мягкой чёлки над лбом
        _quad_bezier((bx + 168 * k, cy - 144 * k), (bx + 154 * k, cy - 196 * k), (bx + 118 * k, cy - 216 * k)),
        _quad_bezier((bx + 118 * k, cy - 216 * k), (bx + 76 * k, cy - 218 * k), (bx + 36 * k, cy - 204 * k)),
        _quad_bezier((bx + 36 * k, cy - 204 * k), (bx + 14 * k, cy - 224 * k), (bx - 8 * k, cy - 242 * k)),
        _quad_bezier((bx - 8 * k, cy - 242 * k), (bx - 56 * k, cy - 212 * k), (bx - 108 * k, cy - 208 * k)),
        _quad_bezier((bx - 108 * k, cy - 208 * k), (bx - 148 * k, cy - 184 * k), (bx - 166 * k, cy - 144 * k)),
    ])

    def _hair_shading(ld):
        mid_dome = _smooth_poly([
            _quad_bezier((bx - 162 * k, cy - 226 * k), (bx - 144 * k, cy - 336 * k), (bx - 22 * k, cy - 418 * k)),
            _quad_bezier((bx - 22 * k, cy - 418 * k), (bx + 68 * k, cy - 388 * k), (bx + 168 * k, cy - 294 * k)),
            _quad_bezier((bx + 168 * k, cy - 294 * k), (bx + 156 * k, cy - 216 * k), (bx + 76 * k, cy - 218 * k)),
            _quad_bezier((bx + 76 * k, cy - 218 * k), (bx - 8 * k, cy - 252 * k), (bx - 108 * k, cy - 208 * k)),
            _quad_bezier((bx - 108 * k, cy - 208 * k), (bx - 146 * k, cy - 192 * k), (bx - 162 * k, cy - 226 * k)),
        ])
        ld.polygon(mid_dome, fill=HAIR_MID)

    def _hair_highlights(ld):
        hi1 = _smooth_poly([
            _quad_bezier((bx - 96 * k, cy - 322 * k), (bx - 52 * k, cy - 376 * k), (bx - 12 * k, cy - 414 * k)),
            _quad_bezier((bx - 12 * k, cy - 414 * k), (bx - 18 * k, cy - 358 * k), (bx - 54 * k, cy - 314 * k)),
        ])
        hi2 = _smooth_poly([
            _quad_bezier((bx + 14 * k, cy - 334 * k), (bx + 56 * k, cy - 352 * k), (bx + 114 * k, cy - 318 * k)),
            _quad_bezier((bx + 114 * k, cy - 318 * k), (bx + 64 * k, cy - 316 * k), (bx + 18 * k, cy - 308 * k)),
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

    # 8. Большие сине-серебристые студийные чашки наушников поверх ушей
    d = ImageDraw.Draw(canvas)
    # Левая чашка наушников + провод
    d.rounded_rectangle([bx - 198 * k, cy - 196 * k, bx - 156 * k, cy - 64 * k], radius=int(18 * k), fill=HP_PAD, outline=INK, width=W_OUT)
    d.rounded_rectangle([bx - 224 * k, cy - 188 * k, bx - 178 * k, cy - 72 * k], radius=int(22 * k), fill=HP_SILVER, outline=INK, width=W_OUT)
    d.rounded_rectangle([bx - 242 * k, cy - 174 * k, bx - 204 * k, cy - 86 * k], radius=int(18 * k), fill=HP_BLUE, outline=INK, width=W_MID)
    d.ellipse([bx - 234 * k, cy - 156 * k, bx - 216 * k, cy - 116 * k], fill=HP_BLUE_HI)
    # Провод от левой чашки наушников
    d.line(
        _quad_bezier((bx - 204 * k, cy - 72 * k), (bx - 218 * k, cy - 22 * k), (bx - 266 * k, cy - 6 * k), steps=18),
        fill=INK,
        width=W_MID,
    )
    # Правая чашка наушников
    d.rounded_rectangle([bx + 156 * k, cy - 196 * k, bx + 198 * k, cy - 64 * k], radius=int(18 * k), fill=HP_PAD, outline=INK, width=W_OUT)
    d.rounded_rectangle([bx + 178 * k, cy - 188 * k, bx + 224 * k, cy - 72 * k], radius=int(22 * k), fill=HP_SILVER, outline=INK, width=W_OUT)
    d.rounded_rectangle([bx + 204 * k, cy - 174 * k, bx + 236 * k, cy - 86 * k], radius=int(16 * k), fill=HP_BLUE, outline=INK, width=W_MID)

    # 9. Малиново-красная электрогитара с чёрным пикгардом
    g_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gx, gy = bx + 14 * k, cy + 168 * k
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
        fill=GUITAR_CRIMSON,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.ellipse([gx - 220 * k, gy + 24 * k, gx + 140 * k, gy + 145 * k], fill=GUITAR_DARK),
        hi_fn=lambda ld: ld.ellipse([gx - 196 * k, gy - 108 * k, gx + 65 * k, gy - 32 * k], fill=GUITAR_HI),
    )
    gd = ImageDraw.Draw(g_layer)
    # Чёрный пикгард с белой окантовкой
    pg_pts = _smooth_poly([
        _cubic_bezier((gx - 68 * k, gy - 62 * k), (gx - 88 * k, gy + 10 * k), (gx - 42 * k, gy + 78 * k), (gx + 46 * k, gy + 76 * k)),
        _cubic_bezier((gx + 46 * k, gy + 76 * k), (gx + 92 * k, gy + 74 * k), (gx + 106 * k, gy + 48 * k), (gx + 104 * k, gy - 32 * k)),
        _cubic_bezier((gx + 104 * k, gy - 32 * k), (gx + 65 * k, gy - 68 * k), (gx - 18 * k, gy - 82 * k), (gx - 68 * k, gy - 62 * k)),
    ])
    gd.polygon(pg_pts, fill=(32, 34, 42, 255), outline=(238, 240, 246, 255))
    gd.line(pg_pts + [pg_pts[0]], fill=(238, 240, 246, 255), width=max(2, int(3.5 * k)))
    # Бридж, 2 хамбакера и 3 белые ручки
    gd.rounded_rectangle([gx - 128 * k, gy - 42 * k, gx - 92 * k, gy + 42 * k], radius=int(6 * k), fill=(210, 218, 228, 255), outline=INK, width=W_THIN)
    for px in (gx - 44 * k, gx + 24 * k):
        gd.rounded_rectangle([px - 13 * k, gy - 36 * k, px + 13 * k, gy + 36 * k], radius=int(4 * k), fill=(48, 52, 62, 255), outline=(210, 218, 228, 255), width=max(2, int(4 * k)))
    for kx, ky in [(gx - 28 * k, gy + 54 * k), (gx + 8 * k, gy + 54 * k), (gx + 42 * k, gy + 46 * k)]:
        gd.ellipse([kx - 9 * k, ky - 9 * k, kx + 9 * k, ky + 9 * k], fill=(255, 255, 255, 255), outline=INK, width=max(2, int(4 * k)))
    # Гриф, лады, оранжево-кленовая голова грифа с колками и 6 струн
    gd.rectangle([gx + 102 * k, gy - 22 * k, gx + 382 * k, gy + 22 * k], fill=(92, 58, 42, 255), outline=INK, width=W_MID)
    for fx in range(int(gx + 136 * k), int(gx + 372 * k), max(1, int(36 * k))):
        gd.line([(fx, gy - 18 * k), (fx, gy + 18 * k)], fill=(225, 228, 236, 255), width=max(2, int(4 * k)))
    head_pts = _smooth_poly([
        [(gx + 380 * k, gy - 28 * k)],
        _quad_bezier((gx + 380 * k, gy - 28 * k), (gx + 435 * k, gy - 36 * k), (gx + 476 * k, gy - 16 * k)),
        _quad_bezier((gx + 476 * k, gy - 16 * k), (gx + 482 * k, gy + 18 * k), (gx + 448 * k, gy + 32 * k)),
        _quad_bezier((gx + 448 * k, gy + 32 * k), (gx + 412 * k, gy + 34 * k), (gx + 380 * k, gy + 26 * k)),
    ])
    _draw_outlined_shape(g_layer, head_pts, fill=(226, 152, 68, 255), ink=INK, width=W_MID)
    gd = ImageDraw.Draw(g_layer)
    for tx in range(int(gx + 392 * k), int(gx + 462 * k), max(1, int(17 * k))):
        gd.ellipse([tx - 6 * k, gy - 42 * k, tx + 6 * k, gy - 28 * k], fill=(215, 224, 234, 255), outline=INK, width=max(2, int(3 * k)))
    for sy in (-13 * k, -6.5 * k, 0, 6.5 * k, 13 * k):
        gd.line([(gx - 108 * k, gy + sy), (gx + 380 * k, gy + sy)], fill=(242, 246, 250, 225), width=max(2, int(3 * k)))
    g_rot = g_layer.rotate(24, resample=Image.Resampling.BICUBIC, center=(gx, gy))
    canvas.alpha_composite(g_rot)

    # 10. Руки в белых рукавах футболки с тёмными браслетами на запястьях
    d = ImageDraw.Draw(canvas)
    # Правая рука (над струнами)
    d.rounded_rectangle([bx - 166 * k, cy + 62 * k, bx - 104 * k, cy + 138 * k], radius=int(24 * k), fill=TEE_WHITE, outline=INK, width=W_OUT)
    d.rounded_rectangle([bx - 154 * k, cy + 118 * k, bx - 66 * k, cy + 196 * k], radius=int(22 * k), fill=SKIN, outline=INK, width=W_MID)
    d.rounded_rectangle([bx - 152 * k, cy + 136 * k, bx - 94 * k, cy + 162 * k], radius=int(8 * k), fill=(54, 58, 72, 255), outline=INK, width=W_THIN)
    # Левая рука (на грифе)
    d.rounded_rectangle([bx + 114 * k, cy + 60 * k, bx + 190 * k, cy + 110 * k], radius=int(22 * k), fill=TEE_WHITE, outline=INK, width=W_OUT)
    d.ellipse([bx + 180 * k, cy + 48 * k, bx + 244 * k, cy + 104 * k], fill=SKIN, outline=INK, width=W_MID)
    d.rounded_rectangle([bx + 168 * k, cy + 58 * k, bx + 196 * k, cy + 102 * k], radius=int(8 * k), fill=(54, 58, 72, 255), outline=INK, width=W_THIN)

    return canvas


def build_avatar(out_size: int = 512, ss: int = 4) -> Image.Image:
    """Рендерит аватар в высоком разрешении (2048x2048 -> 512x512)."""
    img = draw_avatar_7(out_size * ss)
    return img.resize((out_size, out_size), Image.Resampling.LANCZOS)