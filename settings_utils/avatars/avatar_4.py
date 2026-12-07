"""Аватар 4: чиби-девушка с розовыми волосами, в джинсовой куртке и с фиолетово-розовой электрогитарой (HD 512x512)."""

from PIL import Image, ImageDraw, ImageFilter

AVATAR_KEY = "studio_avatar_4"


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


def draw_avatar_4(S: int) -> Image.Image:
    """Художественная 4x SSAA отрисовка чиби-девушки в джинсовке (S = 2048 -> 512)."""
    k = S / 1024.0
    cx, cy = S * 0.5, S * 0.5
    bx = cx - 18 * k

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    INK = (68, 42, 54, 255)
    W_OUT = max(4, int(11 * k))
    W_MID = max(3, int(8 * k))
    W_THIN = max(2, int(5 * k))

    SKIN = (254, 222, 206, 255)
    SKIN_SH = (238, 186, 168, 255)
    CHEEK = (246, 156, 152, 130)

    HAIR_DARK = (186, 118, 142, 255)
    HAIR_MID = (232, 166, 178, 255)
    HAIR_HI = (252, 212, 214, 255)

    DENIM = (108, 156, 198, 255)
    DENIM_SH = (76, 118, 158, 255)
    DENIM_HI = (156, 198, 232, 255)
    CUFF = (186, 178, 208, 255)

    SHOE_PINK = (218, 128, 168, 255)
    SHOE_WHITE = (250, 248, 252, 255)

    GUITAR_PURP = (96, 42, 92, 255)
    GUITAR_PINK = (224, 108, 168, 255)
    GUITAR_DARK = (62, 24, 62, 255)

    # 1. Мягкая тень под ногами
    sh_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh_layer).ellipse(
        [bx - 165 * k, cy + 412 * k, bx + 195 * k, cy + 448 * k],
        fill=(0, 0, 0, 65),
    )
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(int(12 * k)))
    canvas.alpha_composite(sh_layer)
    d = ImageDraw.Draw(canvas)

    # 2. Ноги в голубых джинсах с заплатками, сиреневыми отворотами и розово-белыми кедами
    l_leg = _smooth_poly([
        [(bx - 96 * k, cy + 232 * k), (bx - 18 * k, cy + 232 * k), (bx - 48 * k, cy + 365 * k), (bx - 124 * k, cy + 365 * k)],
    ])
    _draw_outlined_shape(
        canvas,
        l_leg,
        fill=DENIM,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.rectangle([bx - 120 * k, cy + 232 * k, bx - 15 * k, cy + 272 * k], fill=DENIM_SH),
    )
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([bx - 128 * k, cy + 348 * k, bx - 44 * k, cy + 372 * k], radius=int(8 * k), fill=CUFF, outline=INK, width=W_MID)
    # Розовая заплатка на левом колене
    d.rounded_rectangle([bx - 104 * k, cy + 298 * k, bx - 64 * k, cy + 322 * k], radius=int(5 * k), fill=(238, 168, 188, 255), outline=INK, width=max(2, int(3.5 * k)))

    r_leg = _smooth_poly([
        [(bx - 18 * k, cy + 232 * k), (bx + 82 * k, cy + 232 * k), (bx + 114 * k, cy + 365 * k), (bx + 36 * k, cy + 365 * k), (bx + 6 * k, cy + 286 * k)],
    ])
    _draw_outlined_shape(
        canvas,
        r_leg,
        fill=DENIM,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.rectangle([bx - 15 * k, cy + 232 * k, bx + 90 * k, cy + 272 * k], fill=DENIM_SH),
    )
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([bx + 32 * k, cy + 348 * k, bx + 118 * k, cy + 372 * k], radius=int(8 * k), fill=CUFF, outline=INK, width=W_MID)
    d.rounded_rectangle([bx + 54 * k, cy + 296 * k, bx + 94 * k, cy + 320 * k], radius=int(5 * k), fill=(238, 168, 188, 255), outline=INK, width=max(2, int(3.5 * k)))

    # Розово-белые кеды (вполоборота вправо)
    for sx, sy in [(bx - 122 * k, cy + 368 * k), (bx + 38 * k, cy + 366 * k)]:
        shoe_pts = _smooth_poly([
            [(sx, sy)],
            _quad_bezier((sx, sy), (sx - 8 * k, sy + 40 * k), (sx + 6 * k, sy + 62 * k)),
            _quad_bezier((sx + 6 * k, sy + 62 * k), (sx + 74 * k, sy + 70 * k), (sx + 126 * k, sy + 54 * k)),
            _quad_bezier((sx + 126 * k, sy + 54 * k), (sx + 136 * k, sy + 18 * k), (sx + 94 * k, sy + 10 * k)),
            [(sx + 72 * k, sy)],
        ])
        _draw_outlined_shape(
            canvas,
            shoe_pts,
            fill=SHOE_PINK,
            ink=INK,
            width=W_OUT,
            hi_fn=lambda ld, ox=sx, oy=sy: (
                ld.ellipse([ox + 78 * k, oy + 10 * k, ox + 136 * k, oy + 60 * k], fill=SHOE_WHITE),
                ld.rectangle([ox - 4 * k, oy + 44 * k, ox + 138 * k, oy + 70 * k], fill=SHOE_WHITE),
            ),
        )
        d = ImageDraw.Draw(canvas)
        d.line([(sx + 4 * k, sy + 46 * k), (sx + 126 * k, sy + 46 * k)], fill=INK, width=W_THIN)
        for lx in (sx + 50 * k, sx + 68 * k):
            d.line([(lx, sy + 16 * k), (lx + 12 * k, sy + 6 * k)], fill=SHOE_WHITE, width=W_THIN)

    # 3. Торс: полосатая розово-белая кофточка + голубая джинсовая куртка
    torso_pts = _smooth_poly([
        [(bx - 88 * k, cy + 56 * k), (bx + 88 * k, cy + 56 * k)],
        _quad_bezier((bx + 88 * k, cy + 56 * k), (bx + 104 * k, cy + 148 * k), (bx + 94 * k, cy + 236 * k)),
        [(bx - 94 * k, cy + 236 * k)],
        _quad_bezier((bx - 94 * k, cy + 236 * k), (bx - 104 * k, cy + 148 * k), (bx - 88 * k, cy + 56 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        torso_pts,
        fill=SHOE_WHITE,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: [
            ld.rectangle([bx - 100 * k, sy_bar, bx + 100 * k, sy_bar + 12 * k], fill=(238, 162, 186, 255))
            for sy_bar in range(int(cy + 72 * k), int(cy + 225 * k), max(1, int(24 * k)))
        ],
    )

    # Полы голубой джинсовой куртки
    l_jacket = [(bx - 96 * k, cy + 52 * k), (bx - 26 * k, cy + 58 * k), (bx - 32 * k, cy + 236 * k), (bx - 100 * k, cy + 234 * k)]
    r_jacket = [(bx + 26 * k, cy + 58 * k), (bx + 96 * k, cy + 52 * k), (bx + 100 * k, cy + 234 * k), (bx + 32 * k, cy + 236 * k)]
    _draw_outlined_shape(canvas, l_jacket, fill=DENIM, ink=INK, width=W_OUT)
    _draw_outlined_shape(canvas, r_jacket, fill=DENIM, ink=INK, width=W_OUT)

    # Отложной воротник джинсовки
    _draw_outlined_shape(
        canvas,
        [(bx - 74 * k, cy + 52 * k), (bx - 20 * k, cy + 78 * k), (bx - 44 * k, cy + 116 * k), (bx - 88 * k, cy + 82 * k)],
        fill=DENIM_HI,
        ink=INK,
        width=W_MID,
    )
    _draw_outlined_shape(
        canvas,
        [(bx + 74 * k, cy + 52 * k), (bx + 20 * k, cy + 78 * k), (bx + 44 * k, cy + 116 * k), (bx + 88 * k, cy + 82 * k)],
        fill=DENIM_HI,
        ink=INK,
        width=W_MID,
    )

    # Тёмный гитарный ремень через плечо
    strap_pts = [(bx + 48 * k, cy + 52 * k), (bx + 82 * k, cy + 56 * k), (bx + 68 * k, cy + 168 * k), (bx + 34 * k, cy + 164 * k)]
    _draw_outlined_shape(canvas, strap_pts, fill=(56, 44, 58, 255), ink=INK, width=W_MID)

    # 4. Шея, левое ушко и округлая чиби-голова вполоборота вправо
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([bx - 26 * k, cy - 2 * k, bx + 26 * k, cy + 62 * k], radius=int(14 * k), fill=SKIN, outline=INK, width=W_OUT)
    d.pieslice([bx - 30 * k, cy + 8 * k, bx + 30 * k, cy + 48 * k], start=0, end=180, fill=SKIN_SH)

    # Ушко слева
    d.ellipse([bx - 196 * k, cy - 116 * k, bx - 128 * k, cy - 34 * k], fill=SKIN, outline=INK, width=W_OUT)
    d.ellipse([bx - 178 * k, cy - 94 * k, bx - 144 * k, cy - 54 * k], fill=SKIN_SH)

    head_pts = _smooth_poly([
        _cubic_bezier((bx - 164 * k, cy - 165 * k), (bx - 176 * k, cy - 36 * k), (bx - 94 * k, cy + 26 * k), (bx + 24 * k, cy + 22 * k)),
        _cubic_bezier((bx + 24 * k, cy + 22 * k), (bx + 148 * k, cy + 16 * k), (bx + 208 * k, cy - 48 * k), (bx + 194 * k, cy - 168 * k)),
        _cubic_bezier((bx + 194 * k, cy - 168 * k), (bx + 174 * k, cy - 302 * k), (bx + 88 * k, cy - 332 * k), (bx + 8 * k, cy - 332 * k)),
        _cubic_bezier((bx + 8 * k, cy - 332 * k), (bx - 76 * k, cy - 332 * k), (bx - 150 * k, cy - 302 * k), (bx - 164 * k, cy - 165 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        head_pts,
        fill=SKIN,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: (
            ld.pieslice([bx - 166 * k, cy - 86 * k, bx + 204 * k, cy + 26 * k], start=6, end=174, fill=SKIN_SH),
            ld.ellipse([bx - 152 * k, cy - 208 * k, bx + 188 * k, cy + 6 * k], fill=SKIN),
        ),
        hi_fn=lambda ld: (
            ld.ellipse([bx - 114 * k, cy - 58 * k, bx - 54 * k, cy - 28 * k], fill=CHEEK),
            ld.ellipse([bx + 114 * k, cy - 66 * k, bx + 168 * k, cy - 36 * k], fill=CHEEK),
        ),
    )
    d = ImageDraw.Draw(canvas)

    # 5. Мягкие розово-коричневые брови, большие сине-голубые глаза и милая улыбка
    l_brow = _quad_bezier((bx - 112 * k, cy - 178 * k), (bx - 72 * k, cy - 194 * k), (bx - 36 * k, cy - 176 * k)) + [
        (bx - 40 * k, cy - 166 * k),
        (bx - 110 * k, cy - 168 * k),
    ]
    r_brow = _quad_bezier((bx + 158 * k, cy - 184 * k), (bx + 122 * k, cy - 200 * k), (bx + 88 * k, cy - 182 * k)) + [
        (bx + 92 * k, cy - 172 * k),
        (bx + 156 * k, cy - 174 * k),
    ]
    d.polygon(l_brow, fill=HAIR_DARK)
    d.polygon(r_brow, fill=HAIR_DARK)

    for ex, ey, rx_w in [(bx - 64 * k, cy - 112 * k, 46 * k), (bx + 116 * k, cy - 120 * k, 40 * k)]:
        ry_h = 50 * k

        # Белок глаза
        d.ellipse([ex - rx_w, ey - ry_h, ex + rx_w, ey + ry_h], fill=(252, 254, 255, 255), outline=INK, width=W_MID)

        # Верхняя ресница (толстая дуга)
        d.arc([ex - rx_w - 2 * k, ey - ry_h - 2 * k, ex + rx_w + 2 * k, ey + ry_h * 0.72], start=188, end=352, fill=INK,
              width=int(15 * k))

        # Параметры радужки
        ix, iy = ex + 4 * k, ey - 2 * k
        irx, iry = rx_w * 0.76, ry_h * 0.78

        # Основной тёмно-синий фон радужки
        d.ellipse([ix - irx, iy - iry, ix + irx, iy + iry], fill=(22, 46, 86, 255))

        # Синее свечение снизу
        d.pieslice([ix - irx * 0.86, iy - iry * 0.25, ix + irx * 0.86, iy + iry * 0.94], start=10, end=170,
                   fill=(56, 128, 206, 255))

        # Голубой блик внизу
        d.pieslice([ix - irx * 0.62, iy + iry * 0.05, ix + irx * 0.62, iy + iry * 0.82], start=20, end=160,
                   fill=(134, 198, 248, 255))

        # Зрачок
        d.ellipse([ix - irx * 0.46, iy - iry * 0.44, ix + irx * 0.46, iy + iry * 0.44], fill=(16, 24, 42, 255))

        # Крупный блик сверху-слева
        d.ellipse([ix - irx * 0.72, iy - iry * 0.78, ix - irx * 0.14, iy - iry * 0.18], fill=(255, 255, 255, 255))
        # Малый блик снизу-справа
        d.ellipse([ix + irx * 0.22, iy + iry * 0.32, ix + irx * 0.48, iy + iry * 0.58], fill=(255, 255, 255, 240))

    # Носик и милая маленькая улыбка дугой
    d.arc([bx + 36 * k, cy - 82 * k, bx + 50 * k, cy - 70 * k], start=20, end=160, fill=SKIN_SH,
          width=max(2, int(4 * k)))

    smile_pts = _quad_bezier((bx + 20 * k, cy - 54 * k), (bx + 42 * k, cy - 34 * k), (bx + 62 * k, cy - 54 * k),
                             steps=20)
    d.line(smile_pts, fill=INK, width=W_THIN, joint="curve")

    # 6. Пышная мягкая розово-персиковая причёска с длинной волной слева и боковым пробором
    hair_outer = _smooth_poly([
        # Нижние закруглённые пряди каре слева
        [(bx - 122 * k, cy - 28 * k)],
        _quad_bezier((bx - 122 * k, cy - 28 * k), (bx - 168 * k, cy + 16 * k), (bx - 216 * k, cy + 12 * k)),
        _quad_bezier((bx - 216 * k, cy + 12 * k), (bx - 208 * k, cy - 12 * k), (bx - 196 * k, cy - 24 * k)),
        _quad_bezier((bx - 196 * k, cy - 24 * k), (bx - 252 * k, cy + 2 * k), (bx - 294 * k, cy - 22 * k)),
        _quad_bezier((bx - 294 * k, cy - 22 * k), (bx - 274 * k, cy - 48 * k), (bx - 256 * k, cy - 64 * k)),
        _quad_bezier((bx - 256 * k, cy - 64 * k), (bx - 318 * k, cy - 62 * k), (bx - 354 * k, cy - 94 * k)),
        _quad_bezier((bx - 354 * k, cy - 94 * k), (bx - 314 * k, cy - 118 * k), (bx - 286 * k, cy - 132 * k)),
        # Пышная объёмная волна слева и купол макушки
        _quad_bezier((bx - 286 * k, cy - 132 * k), (bx - 342 * k, cy - 156 * k), (bx - 364 * k, cy - 196 * k)),
        _quad_bezier((bx - 364 * k, cy - 196 * k), (bx - 318 * k, cy - 206 * k), (bx - 292 * k, cy - 206 * k)),
        _cubic_bezier((bx - 292 * k, cy - 206 * k), (bx - 306 * k, cy - 348 * k), (bx - 178 * k, cy - 442 * k), (bx - 26 * k, cy - 444 * k)),
        _quad_bezier((bx - 26 * k, cy - 444 * k), (bx + 36 * k, cy - 444 * k), (bx + 76 * k, cy - 406 * k)),
        # Волна чёлки на правую сторону
        _cubic_bezier((bx + 76 * k, cy - 406 * k), (bx + 178 * k, cy - 418 * k), (bx + 248 * k, cy - 346 * k), (bx + 246 * k, cy - 248 * k)),
        _quad_bezier((bx + 246 * k, cy - 248 * k), (bx + 244 * k, cy - 198 * k), (bx + 216 * k, cy - 176 * k)),
        _quad_bezier((bx + 216 * k, cy - 176 * k), (bx + 216 * k, cy - 224 * k), (bx + 188 * k, cy - 246 * k)),
        # Внутренняя дуга чёлки, открывающая лоб
        _cubic_bezier((bx + 188 * k, cy - 246 * k), (bx + 158 * k, cy - 322 * k), (bx + 94 * k, cy - 354 * k), (bx + 28 * k, cy - 352 * k)),
        _cubic_bezier((bx + 28 * k, cy - 352 * k), (bx - 16 * k, cy - 282 * k), (bx - 68 * k, cy - 244 * k), (bx - 122 * k, cy - 238 * k)),
        _quad_bezier((bx - 122 * k, cy - 238 * k), (bx - 148 * k, cy - 186 * k), (bx - 144 * k, cy - 118 * k)),
        _quad_bezier((bx - 144 * k, cy - 118 * k), (bx - 188 * k, cy - 112 * k), (bx - 196 * k, cy - 74 * k)),
        _quad_bezier((bx - 196 * k, cy - 74 * k), (bx - 188 * k, cy - 36 * k), (bx - 122 * k, cy - 28 * k)),
    ])

    def _hair_shading(ld):
        # Нежно-розовый верхний объём волос
        mid_dome = _smooth_poly([
            _cubic_bezier((bx - 278 * k, cy - 196 * k), (bx - 286 * k, cy - 332 * k), (bx - 166 * k, cy - 422 * k), (bx - 22 * k, cy - 426 * k)),
            _cubic_bezier((bx - 22 * k, cy - 426 * k), (bx + 118 * k, cy - 426 * k), (bx + 224 * k, cy - 352 * k), (bx + 228 * k, cy - 236 * k)),
            _cubic_bezier((bx + 228 * k, cy - 236 * k), (bx + 178 * k, cy - 326 * k), (bx + 96 * k, cy - 362 * k), (bx + 24 * k, cy - 358 * k)),
            _cubic_bezier((bx + 24 * k, cy - 358 * k), (bx - 24 * k, cy - 286 * k), (bx - 76 * k, cy - 246 * k), (bx - 146 * k, cy - 236 * k)),
            _quad_bezier((bx - 146 * k, cy - 236 * k), (bx - 216 * k, cy - 226 * k), (bx - 278 * k, cy - 196 * k)),
        ])
        ld.polygon(mid_dome, fill=HAIR_MID)

    def _hair_highlights(ld):
        # Персиково-розовые шелковистые блики сверху
        hi1 = _smooth_poly([
            _quad_bezier((bx - 224 * k, cy - 318 * k), (bx - 142 * k, cy - 388 * k), (bx - 36 * k, cy - 394 * k)),
            _quad_bezier((bx - 36 * k, cy - 394 * k), (bx - 134 * k, cy - 354 * k), (bx - 224 * k, cy - 318 * k)),
        ])
        hi2 = _smooth_poly([
            _quad_bezier((bx + 68 * k, cy - 382 * k), (bx + 148 * k, cy - 368 * k), (bx + 206 * k, cy - 304 * k)),
            _quad_bezier((bx + 206 * k, cy - 304 * k), (bx + 144 * k, cy - 336 * k), (bx + 68 * k, cy - 382 * k)),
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

    # Внутренние линии мягких прядей
    d = ImageDraw.Draw(canvas)
    d.line(_quad_bezier((bx + 54 * k, cy - 398 * k), (bx + 12 * k, cy - 318 * k), (bx - 56 * k, cy - 266 * k)), fill=INK, width=W_THIN)
    d.line(_quad_bezier((bx - 48 * k, cy - 352 * k), (bx - 124 * k, cy - 312 * k), (bx - 218 * k, cy - 278 * k)), fill=INK, width=W_THIN)

    # 7. Фиолетово-розовая электрогитара Stratocaster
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
        fill=GUITAR_PURP,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.ellipse([gx - 220 * k, gy + 24 * k, gx + 140 * k, gy + 145 * k], fill=GUITAR_DARK),
        hi_fn=lambda ld: ld.ellipse([gx - 156 * k, gy - 106 * k, gx + 135 * k, gy - 16 * k], fill=GUITAR_PINK),
    )
    gd = ImageDraw.Draw(g_layer)
    # Белый перламутровый пикгард
    pg_pts = _smooth_poly([
        _cubic_bezier((gx - 68 * k, gy - 62 * k), (gx - 88 * k, gy + 10 * k), (gx - 42 * k, gy + 78 * k), (gx + 46 * k, gy + 76 * k)),
        _cubic_bezier((gx + 46 * k, gy + 76 * k), (gx + 92 * k, gy + 74 * k), (gx + 106 * k, gy + 48 * k), (gx + 104 * k, gy - 32 * k)),
        _cubic_bezier((gx + 104 * k, gy - 32 * k), (gx + 65 * k, gy - 68 * k), (gx - 18 * k, gy - 82 * k), (gx - 68 * k, gy - 62 * k)),
    ])
    gd.polygon(pg_pts, fill=(248, 246, 252, 255), outline=INK)
    gd.line(pg_pts + [pg_pts[0]], fill=INK, width=W_THIN, joint="curve")
    # Золотистый бридж, звукосниматели и 3 ручки
    gd.rounded_rectangle([gx - 128 * k, gy - 42 * k, gx - 92 * k, gy + 42 * k], radius=int(6 * k), fill=(214, 174, 108, 255), outline=INK, width=W_THIN)
    for px in (gx - 46 * k, gx - 10 * k, gx + 26 * k):
        gd.rounded_rectangle([px - 9 * k, gy - 36 * k, px + 9 * k, gy + 36 * k], radius=int(4 * k), fill=(228, 230, 238, 255), outline=INK, width=max(2, int(4 * k)))
    for kx, ky in [(gx - 28 * k, gy + 54 * k), (gx + 8 * k, gy + 54 * k), (gx + 42 * k, gy + 46 * k)]:
        gd.ellipse([kx - 9 * k, ky - 9 * k, kx + 9 * k, ky + 9 * k], fill=(255, 255, 255, 255), outline=INK, width=max(2, int(4 * k)))
    # Гриф, лады, фиолетовая голова грифа с колками и 6 струн
    gd.rectangle([gx + 102 * k, gy - 22 * k, gx + 382 * k, gy + 22 * k], fill=(88, 56, 52, 255), outline=INK, width=W_MID)
    for fx in range(int(gx + 136 * k), int(gx + 372 * k), max(1, int(36 * k))):
        gd.line([(fx, gy - 18 * k), (fx, gy + 18 * k)], fill=(228, 224, 234, 255), width=max(2, int(4 * k)))
    head_pts = _smooth_poly([
        [(gx + 380 * k, gy - 28 * k)],
        _quad_bezier((gx + 380 * k, gy - 28 * k), (gx + 435 * k, gy - 36 * k), (gx + 476 * k, gy - 16 * k)),
        _quad_bezier((gx + 476 * k, gy - 16 * k), (gx + 482 * k, gy + 18 * k), (gx + 448 * k, gy + 32 * k)),
        _quad_bezier((gx + 448 * k, gy + 32 * k), (gx + 412 * k, gy + 34 * k), (gx + 380 * k, gy + 26 * k)),
    ])
    _draw_outlined_shape(g_layer, head_pts, fill=GUITAR_PURP, ink=INK, width=W_MID)
    gd = ImageDraw.Draw(g_layer)
    for tx in range(int(gx + 392 * k), int(gx + 462 * k), max(1, int(17 * k))):
        gd.ellipse([tx - 6 * k, gy - 42 * k, tx + 6 * k, gy - 28 * k], fill=(225, 224, 234, 255), outline=INK, width=max(2, int(3 * k)))
    for sy in (-13 * k, -6.5 * k, 0, 6.5 * k, 13 * k):
        gd.line([(gx - 108 * k, gy + sy), (gx + 380 * k, gy + sy)], fill=(244, 242, 250, 225), width=max(2, int(3 * k)))
    g_rot = g_layer.rotate(26, resample=Image.Resampling.BICUBIC, center=(gx, gy))
    canvas.alpha_composite(g_rot)

    # 8. Руки в голубых джинсовых рукавах с оранжевым значком на плече
    d = ImageDraw.Draw(canvas)
    # Правая рука (медиатор)
    d.rounded_rectangle([bx - 138 * k, cy + 76 * k, bx - 78 * k, cy + 178 * k], radius=int(24 * k), fill=DENIM, outline=INK, width=W_OUT)
    # Оранжевый круглый значок на правом рукаве
    d.ellipse([bx - 124 * k, cy + 92 * k, bx - 94 * k, cy + 122 * k], fill=(242, 152, 72, 255), outline=INK, width=max(2, int(3.5 * k)))
    # Светло-голубой манжет
    d.rounded_rectangle([bx - 128 * k, cy + 152 * k, bx - 68 * k, cy + 182 * k], radius=int(10 * k), fill=DENIM_HI, outline=INK, width=W_THIN)
    d.ellipse([bx - 108 * k, cy + 168 * k, bx - 48 * k, cy + 214 * k], fill=SKIN, outline=INK, width=W_MID)
    # Левая рука (на грифе)
    d.rounded_rectangle([bx + 108 * k, cy + 68 * k, bx + 188 * k, cy + 118 * k], radius=int(22 * k), fill=DENIM, outline=INK, width=W_OUT)
    d.ellipse([bx + 182 * k, cy + 48 * k, bx + 238 * k, cy + 102 * k], fill=SKIN, outline=INK, width=W_MID)

    return canvas


def build_avatar(out_size: int = 512, ss: int = 4) -> Image.Image:
    """Рендерит аватар в высоком разрешении (2048x2048 -> 512x512)."""
    img = draw_avatar_4(out_size * ss)
    return img.resize((out_size, out_size), Image.Resampling.LANCZOS)