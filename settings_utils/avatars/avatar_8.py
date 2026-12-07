"""Аватар 8: мультяшный Санта-Клаус в красном колпаке с белой бородой и гитарой (HD 512x512)."""

from PIL import Image, ImageDraw, ImageFilter

AVATAR_KEY = "studio_avatar_8"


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


def draw_avatar_8(S: int) -> Image.Image:
    """Художественная 4x SSAA отрисовка Санты с гитарой (S = 2048 -> 512)."""
    k = S / 1024.0
    cx, cy = S * 0.5, S * 0.5
    bx = cx - 10 * k

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    INK = (42, 26, 28, 255)
    W_OUT = max(4, int(11 * k))
    W_MID = max(3, int(8 * k))
    W_THIN = max(2, int(5 * k))

    SKIN = (254, 218, 198, 255)
    SKIN_SH = (234, 180, 158, 255)
    CHEEK = (244, 154, 150, 155)

    RED_MAIN = (218, 42, 48, 255)
    RED_DARK = (164, 22, 30, 255)
    RED_HI = (246, 86, 92, 255)

    FUR_WHITE = (248, 250, 254, 255)
    FUR_SH = (204, 216, 232, 255)

    BELT_DARK = (46, 32, 34, 255)
    GOLD = (238, 184, 68, 255)
    GOLD_HI = (254, 226, 134, 255)
    BOOT_DARK = (52, 32, 36, 255)

    GUITAR_RED = (226, 38, 52, 255)
    GUITAR_DARK = (154, 18, 28, 255)
    GUITAR_HI = (250, 96, 108, 255)

    # 1. Мягкая тень под ногами
    sh_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh_layer).ellipse(
        [bx - 165 * k, cy + 408 * k, bx + 185 * k, cy + 448 * k],
        fill=(0, 0, 0, 70),
    )
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(int(12 * k)))
    canvas.alpha_composite(sh_layer)
    d = ImageDraw.Draw(canvas)

    # 2. Красные штанишки и тёмные сапожки с белой опушкой
    l_leg = [(bx - 102 * k, cy + 258 * k), (bx - 14 * k, cy + 258 * k), (bx - 22 * k, cy + 368 * k), (bx - 96 * k, cy + 368 * k)]
    r_leg = [(bx + 14 * k, cy + 258 * k), (bx + 102 * k, cy + 258 * k), (bx + 96 * k, cy + 368 * k), (bx + 22 * k, cy + 368 * k)]
    _draw_outlined_shape(canvas, l_leg, fill=RED_MAIN, ink=INK, width=W_OUT)
    _draw_outlined_shape(canvas, r_leg, fill=RED_MAIN, ink=INK, width=W_OUT)

    # Сапожки и белая меховая опушка
    for sx, dir_s in [(bx - 118 * k, -1), (bx + 14 * k, 1)]:
        w_b = 104 * k
        boot_pts = _smooth_poly([
            [(sx + 12 * k, cy + 364 * k)],
            _quad_bezier((sx + 12 * k, cy + 364 * k), (sx - 8 * k, cy + 394 * k), (sx, cy + 422 * k)),
            _quad_bezier((sx, cy + 422 * k), (sx + w_b * 0.5, cy + 432 * k), (sx + w_b, cy + 422 * k)),
            _quad_bezier((sx + w_b, cy + 422 * k), (sx + w_b + 8 * k, cy + 394 * k), (sx + w_b - 12 * k, cy + 364 * k)),
        ])
        _draw_outlined_shape(canvas, boot_pts, fill=BOOT_DARK, ink=INK, width=W_OUT)
        d = ImageDraw.Draw(canvas)
        d.rounded_rectangle(
            [sx + 8 * k, cy + 350 * k, sx + w_b - 8 * k, cy + 376 * k],
            radius=int(12 * k),
            fill=FUR_WHITE,
            outline=INK,
            width=W_MID,
        )

    # 3. Пухлый красный тулуп Санты с белой опушкой по низу и чёрным ремнём с золотой пряжкой
    coat_pts = _smooth_poly([
        _cubic_bezier((bx - 126 * k, cy + 56 * k), (bx - 168 * k, cy + 146 * k), (bx - 166 * k, cy + 258 * k), (bx - 134 * k, cy + 298 * k)),
        [(bx + 134 * k, cy + 298 * k)],
        _cubic_bezier((bx + 134 * k, cy + 298 * k), (bx + 166 * k, cy + 258 * k), (bx + 168 * k, cy + 146 * k), (bx + 126 * k, cy + 56 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        coat_pts,
        fill=RED_MAIN,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.rectangle([bx - 170 * k, cy + 236 * k, bx + 170 * k, cy + 305 * k], fill=RED_DARK),
        hi_fn=lambda ld: ld.ellipse([bx - 118 * k, cy + 68 * k, bx + 98 * k, cy + 176 * k], fill=RED_HI),
    )

    # Белая меховая полоса по низу тулупа
    fur_hem = _smooth_poly([
        _quad_bezier((bx - 144 * k, cy + 276 * k), (bx, cy + 294 * k), (bx + 144 * k, cy + 276 * k)),
        _quad_bezier((bx + 144 * k, cy + 276 * k), (bx + 154 * k, cy + 298 * k), (bx + 138 * k, cy + 314 * k)),
        _quad_bezier((bx + 138 * k, cy + 314 * k), (bx, cy + 332 * k), (bx - 138 * k, cy + 314 * k)),
        _quad_bezier((bx - 138 * k, cy + 314 * k), (bx - 154 * k, cy + 298 * k), (bx - 144 * k, cy + 276 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        fur_hem,
        fill=FUR_WHITE,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.rectangle([bx - 160 * k, cy + 304 * k, bx + 160 * k, cy + 336 * k], fill=FUR_SH),
    )

    # Чёрный пояс и золотая пряжка
    belt_pts = _smooth_poly([
        _quad_bezier((bx - 154 * k, cy + 188 * k), (bx, cy + 206 * k), (bx + 154 * k, cy + 188 * k)),
        [(bx + 150 * k, cy + 238 * k)],
        _quad_bezier((bx + 150 * k, cy + 238 * k), (bx, cy + 256 * k), (bx - 150 * k, cy + 238 * k)),
    ])
    _draw_outlined_shape(canvas, belt_pts, fill=BELT_DARK, ink=INK, width=W_MID)
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([bx - 34 * k, cy + 188 * k, bx + 34 * k, cy + 252 * k], radius=int(12 * k), fill=GOLD, outline=INK, width=W_MID)
    d.rounded_rectangle([bx - 16 * k, cy + 204 * k, bx + 16 * k, cy + 236 * k], radius=int(6 * k), fill=BELT_DARK, outline=INK, width=W_THIN)

    # 4. Ушки и добродушная круглая голова Санты
    for ex_ear, s_dir in [(bx - 168 * k, -1), (bx + 168 * k, 1)]:
        d.ellipse([ex_ear - 30 * k, cy - 138 * k, ex_ear + 30 * k, cy - 64 * k], fill=SKIN, outline=INK, width=W_OUT)
        d.ellipse([ex_ear - 14 * k + s_dir * 4 * k, cy - 118 * k, ex_ear + 14 * k + s_dir * 4 * k, cy - 82 * k], fill=SKIN_SH)

    head_pts = _smooth_poly([
        _cubic_bezier((bx - 158 * k, cy - 178 * k), (bx - 168 * k, cy - 58 * k), (bx - 104 * k, cy - 4 * k), (bx, cy - 2 * k)),
        _cubic_bezier((bx, cy - 2 * k), (bx + 104 * k, cy - 4 * k), (bx + 168 * k, cy - 58 * k), (bx + 158 * k, cy - 178 * k)),
        _cubic_bezier((bx + 158 * k, cy - 178 * k), (bx + 142 * k, cy - 294 * k), (bx + 72 * k, cy - 318 * k), (bx, cy - 318 * k)),
        _cubic_bezier((bx, cy - 318 * k), (bx - 72 * k, cy - 318 * k), (bx - 142 * k, cy - 294 * k), (bx - 158 * k, cy - 178 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        head_pts,
        fill=SKIN,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: (
            ld.ellipse([bx - 136 * k, cy - 92 * k, bx - 84 * k, cy - 66 * k], fill=CHEEK),
            ld.ellipse([bx + 84 * k, cy - 92 * k, bx + 136 * k, cy - 66 * k], fill=CHEEK),
        ),
    )

    # 5. Пышная кудрявая белая борода Санты (облачко из волн)
    beard_pts = _smooth_poly([
        _quad_bezier((bx - 148 * k, cy - 122 * k), (bx - 196 * k, cy - 106 * k), (bx - 204 * k, cy - 64 * k)),
        _quad_bezier((bx - 204 * k, cy - 64 * k), (bx - 224 * k, cy - 22 * k), (bx - 192 * k, cy + 16 * k)),
        _quad_bezier((bx - 192 * k, cy + 16 * k), (bx - 198 * k, cy + 68 * k), (bx - 148 * k, cy + 92 * k)),
        _quad_bezier((bx - 148 * k, cy + 92 * k), (bx - 134 * k, cy + 148 * k), (bx - 74 * k, cy + 154 * k)),
        _quad_bezier((bx - 74 * k, cy + 154 * k), (bx - 36 * k, cy + 194 * k), (bx, cy + 194 * k)),
        _quad_bezier((bx, cy + 194 * k), (bx + 36 * k, cy + 194 * k), (bx + 74 * k, cy + 154 * k)),
        _quad_bezier((bx + 74 * k, cy + 154 * k), (bx + 134 * k, cy + 148 * k), (bx + 148 * k, cy + 92 * k)),
        _quad_bezier((bx + 148 * k, cy + 92 * k), (bx + 198 * k, cy + 68 * k), (bx + 192 * k, cy + 16 * k)),
        _quad_bezier((bx + 192 * k, cy + 16 * k), (bx + 224 * k, cy - 22 * k), (bx + 204 * k, cy - 64 * k)),
        _quad_bezier((bx + 204 * k, cy - 64 * k), (bx + 196 * k, cy - 106 * k), (bx + 148 * k, cy - 122 * k)),
        _quad_bezier((bx + 148 * k, cy - 122 * k), (bx + 122 * k, cy - 58 * k), (bx, cy - 54 * k)),
        _quad_bezier((bx, cy - 54 * k), (bx - 122 * k, cy - 58 * k), (bx - 148 * k, cy - 122 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        beard_pts,
        fill=FUR_WHITE,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.ellipse([bx - 188 * k, cy + 72 * k, bx + 188 * k, cy + 204 * k], fill=FUR_SH),
    )

    # 6. Глазки-бусинки с бликами, пушистые белые брови, круглый носик и пышные белые усы
    d = ImageDraw.Draw(canvas)
    # Пушистые белые брови
    l_brow = _smooth_poly([
        _quad_bezier((bx - 118 * k, cy - 178 * k), (bx - 82 * k, cy - 208 * k), (bx - 42 * k, cy - 182 * k)),
        _quad_bezier((bx - 42 * k, cy - 182 * k), (bx - 48 * k, cy - 162 * k), (bx - 118 * k, cy - 162 * k)),
    ])
    r_brow = _smooth_poly([
        _quad_bezier((bx + 118 * k, cy - 178 * k), (bx + 82 * k, cy - 208 * k), (bx + 42 * k, cy - 182 * k)),
        _quad_bezier((bx + 42 * k, cy - 182 * k), (bx + 48 * k, cy - 162 * k), (bx + 118 * k, cy - 162 * k)),
    ])
    _draw_outlined_shape(canvas, l_brow, fill=FUR_WHITE, ink=INK, width=W_THIN)
    _draw_outlined_shape(canvas, r_brow, fill=FUR_WHITE, ink=INK, width=W_THIN)
    d = ImageDraw.Draw(canvas)

    # Добрые чёрные глазки с белыми бликами
    for ex in (bx - 74 * k, bx + 74 * k):
        ey = cy - 134 * k
        d.ellipse([ex - 20 * k, ey - 22 * k, ex + 20 * k, ey + 22 * k], fill=INK)
        d.ellipse([ex - 11 * k, ey - 13 * k, ex - 1 * k, ey - 3 * k], fill=(255, 255, 255, 255))

    # Пышные закрученные белые усы
    l_stache = _smooth_poly([
        _quad_bezier((bx, cy - 88 * k), (bx - 64 * k, cy - 104 * k), (bx - 122 * k, cy - 76 * k)),
        _quad_bezier((bx - 122 * k, cy - 76 * k), (bx - 126 * k, cy - 42 * k), (bx - 74 * k, cy - 38 * k)),
        _quad_bezier((bx - 74 * k, cy - 38 * k), (bx - 32 * k, cy - 38 * k), (bx, cy - 64 * k)),
    ])
    r_stache = _smooth_poly([
        _quad_bezier((bx, cy - 88 * k), (bx + 64 * k, cy - 104 * k), (bx + 122 * k, cy - 76 * k)),
        _quad_bezier((bx + 122 * k, cy - 76 * k), (bx + 126 * k, cy - 42 * k), (bx + 74 * k, cy - 38 * k)),
        _quad_bezier((bx + 74 * k, cy - 38 * k), (bx + 32 * k, cy - 38 * k), (bx, cy - 64 * k)),
    ])
    _draw_outlined_shape(canvas, l_stache, fill=FUR_WHITE, ink=INK, width=W_MID)
    _draw_outlined_shape(canvas, r_stache, fill=FUR_WHITE, ink=INK, width=W_MID)
    d = ImageDraw.Draw(canvas)

    # Круглый румяный носик поверх усов
    d.ellipse([bx - 24 * k, cy - 108 * k, bx + 24 * k, cy - 74 * k], fill=SKIN, outline=INK, width=W_MID)
    d.ellipse([bx - 12 * k, cy - 102 * k, bx + 4 * k, cy - 90 * k], fill=(255, 240, 232, 230))

    # 7. Фирменный красный колпак Санты со свисающим влево хвостом, белым помпоном и меховой опушкой
    hat_pts = _smooth_poly([
        _cubic_bezier((bx - 178 * k, cy - 224 * k), (bx - 166 * k, cy - 368 * k), (bx - 82 * k, cy - 446 * k), (bx + 26 * k, cy - 444 * k)),
        _cubic_bezier((bx + 26 * k, cy - 444 * k), (bx + 134 * k, cy - 442 * k), (bx + 188 * k, cy - 348 * k), (bx + 184 * k, cy - 224 * k)),
        [(bx - 178 * k, cy - 224 * k)],
    ])
    # Свисающая левая часть колпака
    hat_tail = _smooth_poly([
        _cubic_bezier((bx - 88 * k, cy - 424 * k), (bx - 216 * k, cy - 418 * k), (bx - 266 * k, cy - 304 * k), (bx - 278 * k, cy - 208 * k)),
        [(bx - 228 * k, cy - 204 * k)],
        _cubic_bezier((bx - 228 * k, cy - 204 * k), (bx - 214 * k, cy - 268 * k), (bx - 176 * k, cy - 314 * k), (bx - 134 * k, cy - 318 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        hat_tail,
        fill=RED_MAIN,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.rectangle([bx - 285 * k, cy - 246 * k, bx - 215 * k, cy - 196 * k], fill=RED_DARK),
    )
    _draw_outlined_shape(
        canvas,
        hat_pts,
        fill=RED_MAIN,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: ld.ellipse([bx - 88 * k, cy - 428 * k, bx + 98 * k, cy - 348 * k], fill=RED_HI),
    )
    # Белый пушистый помпон слева
    d = ImageDraw.Draw(canvas)
    d.ellipse([bx - 294 * k, cy - 224 * k, bx - 222 * k, cy - 152 * k], fill=FUR_WHITE, outline=INK, width=W_OUT)
    # Широкая белая меховая опушка колпака над бровями
    brim_pts = _smooth_poly([
        _quad_bezier((bx - 192 * k, cy - 196 * k), (bx - 202 * k, cy - 242 * k), (bx - 158 * k, cy - 252 * k)),
        _quad_bezier((bx - 158 * k, cy - 252 * k), (bx, cy - 272 * k), (bx + 158 * k, cy - 252 * k)),
        _quad_bezier((bx + 158 * k, cy - 252 * k), (bx + 202 * k, cy - 242 * k), (bx + 192 * k, cy - 196 * k)),
        _quad_bezier((bx + 192 * k, cy - 196 * k), (bx + 188 * k, cy - 168 * k), (bx + 158 * k, cy - 174 * k)),
        _quad_bezier((bx + 158 * k, cy - 174 * k), (bx, cy - 198 * k), (bx - 158 * k, cy - 174 * k)),
        _quad_bezier((bx - 158 * k, cy - 174 * k), (bx - 188 * k, cy - 168 * k), (bx - 192 * k, cy - 196 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        brim_pts,
        fill=FUR_WHITE,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.rectangle([bx - 200 * k, cy - 194 * k, bx + 200 * k, cy - 166 * k], fill=FUR_SH),
    )

    # 8. Красная электрогитара Stratocaster в руках у Санты
    g_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gx, gy = bx + 12 * k, cy + 168 * k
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
    # Белый пикгард, бридж, звукосниматели и золотистые ручки
    pg_pts = _smooth_poly([
        _cubic_bezier((gx - 68 * k, gy - 62 * k), (gx - 88 * k, gy + 10 * k), (gx - 42 * k, gy + 78 * k), (gx + 46 * k, gy + 76 * k)),
        _cubic_bezier((gx + 46 * k, gy + 76 * k), (gx + 92 * k, gy + 74 * k), (gx + 106 * k, gy + 48 * k), (gx + 104 * k, gy - 32 * k)),
        _cubic_bezier((gx + 104 * k, gy - 32 * k), (gx + 65 * k, gy - 68 * k), (gx - 18 * k, gy - 82 * k), (gx - 68 * k, gy - 62 * k)),
    ])
    gd.polygon(pg_pts, fill=(248, 250, 254, 255), outline=INK)
    gd.line(pg_pts + [pg_pts[0]], fill=INK, width=W_THIN, joint="curve")
    gd.rounded_rectangle([gx - 128 * k, gy - 42 * k, gx - 92 * k, gy + 42 * k], radius=int(6 * k), fill=(210, 218, 228, 255), outline=INK, width=W_THIN)
    for px in (gx - 46 * k, gx - 10 * k, gx + 26 * k):
        gd.rounded_rectangle([px - 9 * k, gy - 36 * k, px + 9 * k, gy + 36 * k], radius=int(4 * k), fill=(228, 232, 240, 255), outline=INK, width=max(2, int(4 * k)))
    for kx, ky in [(gx - 28 * k, gy + 54 * k), (gx + 8 * k, gy + 54 * k), (gx + 42 * k, gy + 46 * k)]:
        gd.ellipse([kx - 9 * k, ky - 9 * k, kx + 9 * k, ky + 9 * k], fill=GOLD_HI, outline=INK, width=max(2, int(4 * k)))
    # Гриф, лады, красная голова грифа с колками и 6 струн
    gd.rectangle([gx + 102 * k, gy - 22 * k, gx + 382 * k, gy + 22 * k], fill=(86, 54, 42, 255), outline=INK, width=W_MID)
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
    g_rot = g_layer.rotate(22, resample=Image.Resampling.BICUBIC, center=(gx, gy))
    canvas.alpha_composite(g_rot)

    # 9. Рукава красного тулупа с белыми меховыми манжетами и руки Санты
    d = ImageDraw.Draw(canvas)
    # Правая рука (над струнами)
    d.rounded_rectangle([bx - 168 * k, cy + 68 * k, bx - 106 * k, cy + 168 * k], radius=int(26 * k), fill=RED_MAIN, outline=INK, width=W_OUT)
    d.rounded_rectangle([bx - 162 * k, cy + 144 * k, bx - 96 * k, cy + 174 * k], radius=int(12 * k), fill=FUR_WHITE, outline=INK, width=W_MID)
    d.ellipse([bx - 138 * k, cy + 162 * k, bx - 76 * k, cy + 212 * k], fill=SKIN, outline=INK, width=W_MID)
    # Левая рука (на грифе)
    d.rounded_rectangle([bx + 124 * k, cy + 64 * k, bx + 206 * k, cy + 118 * k], radius=int(24 * k), fill=RED_MAIN, outline=INK, width=W_OUT)
    d.rounded_rectangle([bx + 174 * k, cy + 56 * k, bx + 208 * k, cy + 114 * k], radius=int(12 * k), fill=FUR_WHITE, outline=INK, width=W_MID)
    d.ellipse([bx + 196 * k, cy + 46 * k, bx + 256 * k, cy + 102 * k], fill=SKIN, outline=INK, width=W_MID)

    return canvas


def build_avatar(out_size: int = 512, ss: int = 4) -> Image.Image:
    """Рендерит аватар в высоком разрешении (2048x2048 -> 512x512)."""
    img = draw_avatar_8(out_size * ss)
    return img.resize((out_size, out_size), Image.Resampling.LANCZOS)