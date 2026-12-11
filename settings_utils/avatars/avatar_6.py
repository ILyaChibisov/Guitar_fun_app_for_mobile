"""Аватар 6: крутой рок-кот в чёрных очках, косухе и с синей электрогитарой (HD 512x512)."""

from PIL import Image, ImageDraw, ImageFilter

AVATAR_KEY = "studio_avatar_6"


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


def draw_avatar_6(S: int) -> Image.Image:
    """Художественная 4x SSAA отрисовка рок-кота в чёрных очках с синей гитарой (S = 2048 -> 512)."""
    k = S / 1024.0
    cx, cy = S * 0.5, S * 0.5
    bx = cx - 20 * k

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    INK = (26, 26, 30, 255)
    W_OUT = max(4, int(13 * k))
    W_MID = max(3, int(9 * k))
    W_THIN = max(2, int(5 * k))

    FUR_GRAY = (164, 168, 174, 255)
    FUR_GRAY_SH = (132, 136, 142, 255)
    FUR_WHITE = (248, 248, 250, 255)
    EAR_PINK = (232, 164, 172, 255)
    NOSE_PINK = (236, 142, 158, 255)

    LEATHER = (36, 38, 44, 255)
    LEATHER_HI = (96, 102, 114, 255)

    # Насыщенный кобальтово-синий корпус электрогитары с объёмной тенью и бликом
    GUITAR_BLUE = (28, 92, 198, 255)
    GUITAR_DARK = (16, 52, 126, 255)
    GUITAR_HI = (78, 152, 248, 255)

    # 1. Мягкая тень под лапами
    sh_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh_layer).ellipse(
        [bx - 210 * k, cy + 404 * k, bx + 245 * k, cy + 448 * k],
        fill=(0, 0, 0, 75),
    )
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(int(12 * k)))
    canvas.alpha_composite(sh_layer)
    d = ImageDraw.Draw(canvas)

    # 2. Изогнутый серый кошачий хвост слева
    tail_pts = _smooth_poly([
        _cubic_bezier((bx - 125 * k, cy + 255 * k), (bx - 235 * k, cy + 245 * k), (bx - 275 * k, cy + 165 * k),
                      (bx - 252 * k, cy + 115 * k)),
        _cubic_bezier((bx - 252 * k, cy + 115 * k), (bx - 236 * k, cy + 94 * k), (bx - 208 * k, cy + 104 * k),
                      (bx - 206 * k, cy + 128 * k)),
        _cubic_bezier((bx - 206 * k, cy + 128 * k), (bx - 216 * k, cy + 168 * k), (bx - 186 * k, cy + 204 * k),
                      (bx - 118 * k, cy + 206 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        tail_pts,
        fill=FUR_GRAY,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.rectangle([bx - 280 * k, cy + 185 * k, bx - 110 * k, cy + 275 * k], fill=FUR_GRAY_SH),
    )

    # 3. Непрерывные ноги в чёрных кожаных штанах (плавный цельный контур без разрывов)
    legs_pts = _smooth_poly([
        [(bx - 118 * k, cy + 220 * k), (bx + 118 * k, cy + 220 * k)],
        _quad_bezier((bx + 118 * k, cy + 220 * k), (bx + 144 * k, cy + 290 * k), (bx + 158 * k, cy + 356 * k)),
        [(bx + 76 * k, cy + 356 * k)],
        _quad_bezier((bx + 76 * k, cy + 356 * k), (bx + 36 * k, cy + 292 * k), (bx, cy + 272 * k)),
        _quad_bezier((bx, cy + 272 * k), (bx - 36 * k, cy + 292 * k), (bx - 76 * k, cy + 356 * k)),
        [(bx - 158 * k, cy + 356 * k)],
        _quad_bezier((bx - 158 * k, cy + 356 * k), (bx - 144 * k, cy + 290 * k), (bx - 118 * k, cy + 220 * k)),
    ])
    _draw_outlined_shape(canvas, legs_pts, fill=LEATHER, ink=INK, width=W_OUT)

    # Лёгкий серый блик по внешнему краю левой и правой штанины для чёткой читаемости силуэта
    d = ImageDraw.Draw(canvas)
    d.line(
        _quad_bezier((bx - 114 * k, cy + 246 * k), (bx - 130 * k, cy + 290 * k), (bx - 140 * k, cy + 324 * k)),
        fill=LEATHER_HI,
        width=W_THIN,
    )
    d.line(
        _quad_bezier((bx + 114 * k, cy + 246 * k), (bx + 130 * k, cy + 290 * k), (bx + 140 * k, cy + 324 * k)),
        fill=LEATHER_HI,
        width=W_THIN,
    )

    # Левый высокий рок-ботинок (смотрит влево)
    l_boot = _smooth_poly([
        [(bx - 156 * k, cy + 322 * k)],
        _quad_bezier((bx - 156 * k, cy + 322 * k), (bx - 196 * k, cy + 358 * k), (bx - 206 * k, cy + 406 * k)),
        _quad_bezier((bx - 206 * k, cy + 406 * k), (bx - 134 * k, cy + 428 * k), (bx - 64 * k, cy + 410 * k)),
        [(bx - 68 * k, cy + 322 * k)],
    ])
    _draw_outlined_shape(
        canvas,
        l_boot,
        fill=LEATHER,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: ld.line([(bx - 202 * k, cy + 394 * k), (bx - 68 * k, cy + 398 * k)], fill=LEATHER_HI,
                                 width=W_MID),
    )

    # Правый высокий рок-ботинок (смотрит вправо)
    r_boot = _smooth_poly([
        [(bx + 68 * k, cy + 322 * k)],
        [(bx + 64 * k, cy + 410 * k)],
        _quad_bezier((bx + 64 * k, cy + 410 * k), (bx + 138 * k, cy + 428 * k), (bx + 212 * k, cy + 406 * k)),
        _quad_bezier((bx + 212 * k, cy + 406 * k), (bx + 202 * k, cy + 358 * k), (bx + 156 * k, cy + 322 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        r_boot,
        fill=LEATHER,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: ld.line([(bx + 68 * k, cy + 398 * k), (bx + 208 * k, cy + 394 * k)], fill=LEATHER_HI,
                                 width=W_MID),
    )

    d = ImageDraw.Draw(canvas)
    # Белые шнурки и вертикальные молнии на ботинках
    for ly in (cy + 340 * k, cy + 356 * k, cy + 372 * k):
        d.line([(bx - 154 * k, ly - 3 * k), (bx - 114 * k, ly + 4 * k)], fill=(230, 234, 240, 255), width=W_THIN)
        d.line([(bx + 114 * k, ly + 4 * k), (bx + 154 * k, ly - 3 * k)], fill=(230, 234, 240, 255), width=W_THIN)
    d.line([(bx + 84 * k, cy + 332 * k), (bx + 88 * k, cy + 392 * k)], fill=(210, 216, 224, 255), width=W_THIN)

    # 4. Торс в чёрной кожаной косухе с белыми бликами на лацканах
    jacket_pts = _smooth_poly([
        [(bx - 122 * k, cy + 34 * k), (bx + 122 * k, cy + 34 * k)],
        _quad_bezier((bx + 122 * k, cy + 34 * k), (bx + 136 * k, cy + 136 * k), (bx + 120 * k, cy + 234 * k)),
        [(bx - 120 * k, cy + 234 * k)],
        _quad_bezier((bx - 120 * k, cy + 234 * k), (bx - 136 * k, cy + 136 * k), (bx - 122 * k, cy + 34 * k)),
    ])
    _draw_outlined_shape(canvas, jacket_pts, fill=LEATHER, ink=INK, width=W_OUT)
    d = ImageDraw.Draw(canvas)
    # Белая грудка котика в вырезе косухи и светлые линии лацканов
    d.polygon([(bx - 34 * k, cy + 38 * k), (bx + 34 * k, cy + 38 * k), (bx, cy + 96 * k)], fill=FUR_WHITE,
              outline=INK)
    d.line([(bx - 96 * k, cy + 44 * k), (bx - 34 * k, cy + 84 * k), (bx - 64 * k, cy + 126 * k)], fill=LEATHER_HI,
           width=W_THIN)
    d.line([(bx + 96 * k, cy + 44 * k), (bx + 34 * k, cy + 84 * k), (bx + 64 * k, cy + 126 * k)], fill=LEATHER_HI,
           width=W_THIN)

    # 5. Большие острые кошачьи уши с розовой серединкой
    l_ear = _smooth_poly([
        _quad_bezier((bx - 196 * k, cy - 186 * k), (bx - 216 * k, cy - 304 * k), (bx - 194 * k, cy - 368 * k)),
        _quad_bezier((bx - 194 * k, cy - 368 * k), (bx - 132 * k, cy - 354 * k), (bx - 74 * k, cy - 308 * k)),
    ])
    r_ear = _smooth_poly([
        _quad_bezier((bx + 74 * k, cy - 308 * k), (bx + 132 * k, cy - 354 * k), (bx + 194 * k, cy - 368 * k)),
        _quad_bezier((bx + 194 * k, cy - 368 * k), (bx + 216 * k, cy - 304 * k), (bx + 196 * k, cy - 186 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        l_ear,
        fill=FUR_GRAY,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: ld.polygon([(bx - 178 * k, cy - 224 * k), (bx - 176 * k, cy - 328 * k),
                                     (bx - 104 * k, cy - 294 * k)], fill=EAR_PINK),
    )
    _draw_outlined_shape(
        canvas,
        r_ear,
        fill=FUR_GRAY,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: ld.polygon([(bx + 178 * k, cy - 224 * k), (bx + 176 * k, cy - 328 * k),
                                     (bx + 104 * k, cy - 294 * k)], fill=EAR_PINK),
    )

    # 6. Крупная чиби-голова кота с серой макушкой, белой мордочкой и пушистыми щёчками
    head_pts = _smooth_poly([
        _cubic_bezier((bx - 198 * k, cy - 196 * k), (bx - 208 * k, cy - 156 * k), (bx - 226 * k, cy - 134 * k),
                      (bx - 238 * k, cy - 122 * k)),
        _quad_bezier((bx - 238 * k, cy - 122 * k), (bx - 212 * k, cy - 108 * k), (bx - 196 * k, cy - 104 * k)),
        _quad_bezier((bx - 196 * k, cy - 104 * k), (bx - 224 * k, cy - 78 * k), (bx - 218 * k, cy - 62 * k)),
        _quad_bezier((bx - 218 * k, cy - 62 * k), (bx - 196 * k, cy - 58 * k), (bx - 184 * k, cy - 58 * k)),
        # Округлая нижняя часть мордочки
        _cubic_bezier((bx - 184 * k, cy - 58 * k), (bx - 148 * k, cy + 44 * k), (bx + 148 * k, cy + 44 * k),
                      (bx + 184 * k, cy - 58 * k)),
        # Пушистые бакенбарды справа
        _quad_bezier((bx + 184 * k, cy - 58 * k), (bx + 196 * k, cy - 58 * k), (bx + 218 * k, cy - 62 * k)),
        _quad_bezier((bx + 218 * k, cy - 62 * k), (bx + 224 * k, cy - 78 * k), (bx + 196 * k, cy - 104 * k)),
        _quad_bezier((bx + 196 * k, cy - 104 * k), (bx + 212 * k, cy - 108 * k), (bx + 238 * k, cy - 122 * k)),
        _cubic_bezier((bx + 238 * k, cy - 122 * k), (bx + 226 * k, cy - 134 * k), (bx + 208 * k, cy - 156 * k),
                      (bx + 198 * k, cy - 196 * k)),
        # Верхняя линия головы
        _cubic_bezier((bx + 198 * k, cy - 196 * k), (bx + 178 * k, cy - 308 * k), (bx + 88 * k, cy - 332 * k),
                      (bx, cy - 332 * k)),
        _cubic_bezier((bx, cy - 332 * k), (bx - 88 * k, cy - 332 * k), (bx - 178 * k, cy - 308 * k),
                      (bx - 198 * k, cy - 196 * k)),
    ])

    def _cat_fur_pattern(ld):
        # Белая нижняя половина мордочки
        white_mask = _smooth_poly([
            [(bx - 245 * k, cy - 158 * k)],
            _quad_bezier((bx - 245 * k, cy - 158 * k), (bx - 112 * k, cy - 154 * k), (bx - 56 * k, cy - 198 * k)),
            _quad_bezier((bx - 56 * k, cy - 198 * k), (bx - 24 * k, cy - 224 * k), (bx, cy - 208 * k)),
            _quad_bezier((bx, cy - 208 * k), (bx + 24 * k, cy - 224 * k), (bx + 56 * k, cy - 198 * k)),
            _quad_bezier((bx + 56 * k, cy - 198 * k), (bx + 112 * k, cy - 154 * k), (bx + 245 * k, cy - 158 * k)),
            [(bx + 245 * k, cy + 60 * k), (bx - 245 * k, cy + 60 * k)],
        ])
        ld.polygon(white_mask, fill=FUR_WHITE)

    _draw_outlined_shape(
        canvas,
        head_pts,
        fill=FUR_GRAY,
        ink=INK,
        width=W_OUT,
        shadow_fn=_cat_fur_pattern,
    )

    # Фирменный серый вихор / чёлка между ушками на макушке
    tuft_pts = _smooth_poly([
        _quad_bezier((bx - 64 * k, cy - 318 * k), (bx - 42 * k, cy - 368 * k), (bx - 12 * k, cy - 368 * k)),
        _quad_bezier((bx - 12 * k, cy - 368 * k), (bx - 22 * k, cy - 338 * k), (bx - 8 * k, cy - 324 * k)),
        _quad_bezier((bx - 8 * k, cy - 324 * k), (bx + 24 * k, cy - 346 * k), (bx + 54 * k, cy - 332 * k)),
        _quad_bezier((bx + 54 * k, cy - 332 * k), (bx + 36 * k, cy - 294 * k), (bx + 8 * k, cy - 278 * k)),
        _quad_bezier((bx + 8 * k, cy - 278 * k), (bx - 16 * k, cy - 282 * k), (bx - 24 * k, cy - 298 * k)),
        _quad_bezier((bx - 24 * k, cy - 298 * k), (bx - 52 * k, cy - 274 * k), (bx - 76 * k, cy - 284 * k)),
        _quad_bezier((bx - 76 * k, cy - 284 * k), (bx - 76 * k, cy - 304 * k), (bx - 64 * k, cy - 318 * k)),
    ])
    _draw_outlined_shape(canvas, tuft_pts, fill=FUR_GRAY, ink=INK, width=W_MID)

    # 7. Бровки над очками, большие чёрные очки и кошачий носик
    d = ImageDraw.Draw(canvas)
    d.polygon([(bx - 116 * k, cy - 178 * k), (bx - 42 * k, cy - 158 * k), (bx - 48 * k, cy - 176 * k),
               (bx - 114 * k, cy - 192 * k)], fill=INK)
    d.polygon([(bx + 116 * k, cy - 186 * k), (bx + 42 * k, cy - 162 * k), (bx + 48 * k, cy - 180 * k),
               (bx + 114 * k, cy - 198 * k)], fill=INK)
    nose_pts = [(bx - 18 * k, cy - 52 * k), (bx + 18 * k, cy - 52 * k), (bx, cy - 32 * k)]
    d.polygon(nose_pts, fill=NOSE_PINK, outline=INK)
    d.line(nose_pts + [nose_pts[0]], fill=INK, width=W_THIN, joint="curve")
    d.line([(bx, cy - 32 * k), (bx, cy - 16 * k)], fill=INK, width=W_THIN)
    d.arc([bx - 32 * k, cy - 30 * k, bx, cy - 8 * k], start=10, end=165, fill=INK, width=W_THIN)
    d.arc([bx, cy - 30 * k, bx + 32 * k, cy - 8 * k], start=15, end=170, fill=INK, width=W_THIN)

    # Очки
    g_glasses = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd_g = ImageDraw.Draw(g_glasses)
    gy_gl = cy - 102 * k
    gd_g.line([(bx - 208 * k, gy_gl - 34 * k), (bx - 164 * k, gy_gl - 16 * k)], fill=INK, width=int(15 * k))
    gd_g.line([(bx + 164 * k, gy_gl - 16 * k), (bx + 208 * k, gy_gl - 34 * k)], fill=INK, width=int(15 * k))
    gd_g.rounded_rectangle([bx - 34 * k, gy_gl - 44 * k, bx + 34 * k, gy_gl - 18 * k], radius=int(8 * k), fill=INK)
    for lx_c in (bx - 96 * k, bx + 96 * k):
        lens_pts = _smooth_poly([
            _quad_bezier((lx_c - 76 * k, gy_gl - 48 * k), (lx_c, gy_gl - 54 * k), (lx_c + 76 * k, gy_gl - 48 * k)),
            _quad_bezier((lx_c + 76 * k, gy_gl - 48 * k), (lx_c + 82 * k, gy_gl + 12 * k), (lx_c + 64 * k, gy_gl + 48 * k)),
            _quad_bezier((lx_c + 64 * k, gy_gl + 48 * k), (lx_c, gy_gl + 64 * k), (lx_c - 64 * k, gy_gl + 48 * k)),
            _quad_bezier((lx_c - 64 * k, gy_gl + 48 * k), (lx_c - 82 * k, gy_gl + 12 * k), (lx_c - 76 * k, gy_gl - 48 * k)),
        ])
        gd_g.polygon(lens_pts, fill=(18, 20, 24, 255), outline=INK)
        gd_g.line(lens_pts + [lens_pts[0]], fill=(54, 58, 66, 255), width=max(2, int(5 * k)), joint="curve")
        gd_g.polygon(
            [(lx_c - 44 * k, gy_gl - 36 * k), (lx_c - 18 * k, gy_gl - 36 * k), (lx_c - 46 * k, gy_gl + 34 * k),
             (lx_c - 62 * k, gy_gl + 34 * k)],
            fill=(255, 255, 255, 34),
        )
    glasses_rot = g_glasses.rotate(6, resample=Image.Resampling.BICUBIC, center=(bx, gy_gl))
    canvas.alpha_composite(glasses_rot)

    # 8. Синяя электрогитара с белым пикгардом и хромированными звукоснимателями
    # Приподнята и слегка сдвинута вправо, чтобы не перекрывать левую ногу
    g_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gx, gy = bx + 26 * k, cy + 150 * k
    strat_pts = _smooth_poly([
        _cubic_bezier((gx - 95 * k, gy - 114 * k), (gx - 224 * k, gy - 118 * k), (gx - 224 * k, gy + 118 * k),
                      (gx - 95 * k, gy + 114 * k)),
        _cubic_bezier((gx - 95 * k, gy + 114 * k), (gx + 10 * k, gy + 110 * k), (gx + 85 * k, gy + 124 * k),
                      (gx + 124 * k, gy + 94 * k)),
        _cubic_bezier((gx + 124 * k, gy + 94 * k), (gx + 138 * k, gy + 74 * k), (gx + 108 * k, gy + 58 * k),
                      (gx + 104 * k, gy + 32 * k)),
        [(gx + 104 * k, gy - 32 * k)],
        _cubic_bezier((gx + 104 * k, gy - 32 * k), (gx + 112 * k, gy - 68 * k), (gx + 162 * k, gy - 84 * k),
                      (gx + 148 * k, gy - 106 * k)),
        _cubic_bezier((gx + 148 * k, gy - 106 * k), (gx + 128 * k, gy - 126 * k), (gx + 22 * k, gy - 106 * k),
                      (gx - 95 * k, gy - 114 * k)),
    ])
    _draw_outlined_shape(
        g_layer,
        strat_pts,
        fill=GUITAR_BLUE,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.ellipse([gx - 220 * k, gy + 24 * k, gx + 140 * k, gy + 145 * k], fill=GUITAR_DARK),
        hi_fn=lambda ld: ld.ellipse([gx - 196 * k, gy - 108 * k, gx + 65 * k, gy - 32 * k], fill=GUITAR_HI),
    )
    gd = ImageDraw.Draw(g_layer)
    # Белый перламутровый пикгард
    pg_pts = _smooth_poly([
        _cubic_bezier((gx - 68 * k, gy - 62 * k), (gx - 88 * k, gy + 10 * k), (gx - 42 * k, gy + 78 * k),
                      (gx + 46 * k, gy + 76 * k)),
        _cubic_bezier((gx + 46 * k, gy + 76 * k), (gx + 92 * k, gy + 74 * k), (gx + 106 * k, gy + 48 * k),
                      (gx + 104 * k, gy - 32 * k)),
        _cubic_bezier((gx + 104 * k, gy - 32 * k), (gx + 65 * k, gy - 68 * k), (gx - 18 * k, gy - 82 * k),
                      (gx - 68 * k, gy - 62 * k)),
    ])
    gd.polygon(pg_pts, fill=(244, 246, 250, 255), outline=INK)
    gd.line(pg_pts + [pg_pts[0]], fill=INK, width=W_THIN, joint="curve")
    # Хромированный бридж, 2 хамбакера и белые ручки громкости
    gd.rounded_rectangle([gx - 128 * k, gy - 42 * k, gx - 92 * k, gy + 42 * k], radius=int(6 * k),
                         fill=(208, 216, 226, 255), outline=INK, width=W_THIN)
    for px in (gx - 44 * k, gx + 24 * k):
        gd.rounded_rectangle([px - 14 * k, gy - 36 * k, px + 14 * k, gy + 36 * k], radius=int(4 * k),
                             fill=(186, 194, 206, 255), outline=INK, width=max(2, int(4 * k)))
        gd.line([(px, gy - 32 * k), (px, gy + 32 * k)], fill=INK, width=max(2, int(3 * k)))
    for kx, ky in [(gx - 28 * k, gy + 54 * k), (gx + 8 * k, gy + 54 * k), (gx - 118 * k, gy + 82 * k)]:
        gd.ellipse([kx - 10 * k, ky - 10 * k, kx + 10 * k, ky + 10 * k], fill=(248, 250, 254, 255), outline=INK,
                   width=max(2, int(4 * k)))
    # Гриф, лады, синяя голова грифа с колками и 6 струн
    gd.rectangle([gx + 102 * k, gy - 22 * k, gx + 382 * k, gy + 22 * k], fill=(42, 38, 44, 255), outline=INK,
                 width=W_MID)
    for fx in range(int(gx + 136 * k), int(gx + 372 * k), max(1, int(36 * k))):
        gd.line([(fx, gy - 18 * k), (fx, gy + 18 * k)], fill=(225, 228, 236, 255), width=max(2, int(4 * k)))
    head_pts = _smooth_poly([
        [(gx + 380 * k, gy - 28 * k)],
        _quad_bezier((gx + 380 * k, gy - 28 * k), (gx + 435 * k, gy - 36 * k), (gx + 476 * k, gy - 16 * k)),
        _quad_bezier((gx + 476 * k, gy - 16 * k), (gx + 482 * k, gy + 18 * k), (gx + 448 * k, gy + 32 * k)),
        _quad_bezier((gx + 448 * k, gy + 32 * k), (gx + 412 * k, gy + 34 * k), (gx + 380 * k, gy + 26 * k)),
    ])
    _draw_outlined_shape(g_layer, head_pts, fill=GUITAR_BLUE, ink=INK, width=W_MID)
    gd = ImageDraw.Draw(g_layer)
    for tx in range(int(gx + 392 * k), int(gx + 462 * k), max(1, int(17 * k))):
        gd.ellipse([tx - 6 * k, gy - 42 * k, tx + 6 * k, gy - 28 * k], fill=(215, 224, 234, 255), outline=INK,
                   width=max(2, int(3 * k)))
    for sy in (-13 * k, -6.5 * k, 0, 6.5 * k, 13 * k):
        gd.line([(gx - 108 * k, gy + sy), (gx + 380 * k, gy + sy)], fill=(242, 246, 250, 230),
                width=max(2, int(3 * k)))
    g_rot = g_layer.rotate(28, resample=Image.Resampling.BICUBIC, center=(gx, gy))
    canvas.alpha_composite(g_rot)

    # 9. Руки косухи с белыми пушистыми лапками поверх гитары
    d = ImageDraw.Draw(canvas)
    # Правая лапа (на корпусе у звукоснимателей)
    d.rounded_rectangle([bx - 168 * k, cy + 56 * k, bx - 104 * k, cy + 164 * k], radius=int(26 * k), fill=LEATHER,
                        outline=INK, width=W_OUT)
    d.line([(bx - 158 * k, cy + 144 * k), (bx - 106 * k, cy + 144 * k)], fill=LEATHER_HI, width=W_THIN)
    d.ellipse([bx - 134 * k, cy + 146 * k, bx - 68 * k, cy + 204 * k], fill=FUR_WHITE, outline=INK, width=W_OUT)
    # Левая лапа (держит гриф справа)
    d.rounded_rectangle([bx + 124 * k, cy + 54 * k, bx + 206 * k, cy + 108 * k], radius=int(24 * k), fill=LEATHER,
                        outline=INK, width=W_OUT)
    d.ellipse([bx + 188 * k, cy + 36 * k, bx + 252 * k, cy + 94 * k], fill=FUR_WHITE, outline=INK, width=W_OUT)
    return canvas


def build_avatar(out_size: int = 512, ss: int = 4) -> Image.Image:
    """Рендерит аватар в высоком разрешении (2048x2048 -> 512x512)."""
    img = draw_avatar_6(out_size * ss)
    return img.resize((out_size, out_size), Image.Resampling.LANCZOS)