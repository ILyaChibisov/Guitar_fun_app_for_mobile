"""Аватар 5: рыжий чиби-гитарист с голубыми глазами, в красной футболке и с акустической гитарой (HD 512x512)."""

from PIL import Image, ImageDraw, ImageFilter

AVATAR_KEY = "studio_avatar_5"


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


def draw_avatar_5(S: int) -> Image.Image:
    """Художественная 4x SSAA отрисовка рыжего чиби-акустика (S = 2048 -> 512)."""
    k = S / 1024.0
    cx, cy = S * 0.5, S * 0.5
    bx = cx - 14 * k

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    INK = (46, 26, 18, 255)
    W_OUT = max(4, int(11 * k))
    W_MID = max(3, int(8 * k))
    W_THIN = max(2, int(5 * k))

    SKIN = (252, 214, 188, 255)
    SKIN_SH = (232, 174, 146, 255)

    HAIR_DARK = (176, 68, 18, 255)
    HAIR_MID = (228, 108, 28, 255)
    HAIR_HI = (252, 168, 64, 255)

    TEE_RED = (218, 42, 42, 255)
    TEE_DARK = (164, 24, 28, 255)
    TEE_HI = (244, 86, 82, 255)

    JEANS = (64, 102, 142, 255)
    JEANS_SH = (42, 72, 104, 255)
    CUFF = (118, 154, 188, 255)

    SHOE_BROWN = (112, 72, 46, 255)
    SHOE_HI = (154, 104, 68, 255)
    SHOE_WHITE = (248, 246, 244, 255)

    WOOD_TOP = (228, 172, 98, 255)
    WOOD_HI = (248, 206, 138, 255)
    WOOD_EDGE = (164, 102, 48, 255)
    WOOD_DARK = (98, 56, 30, 255)

    # 1. Мягкая тень под ногами
    sh_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh_layer).ellipse(
        [bx - 165 * k, cy + 412 * k, bx + 195 * k, cy + 448 * k],
        fill=(0, 0, 0, 65),
    )
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(int(12 * k)))
    canvas.alpha_composite(sh_layer)
    d = ImageDraw.Draw(canvas)

    # 2. Ноги в синих джинсах с отворотами и коричневых кедах
    l_leg = _smooth_poly([
        [(bx - 102 * k, cy + 222 * k), (bx - 14 * k, cy + 222 * k), (bx - 22 * k, cy + 365 * k),
         (bx - 108 * k, cy + 365 * k)],
    ])
    _draw_outlined_shape(
        canvas,
        l_leg,
        fill=JEANS,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.rectangle([bx - 110 * k, cy + 222 * k, bx - 10 * k, cy + 266 * k], fill=JEANS_SH),
    )
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([bx - 112 * k, cy + 348 * k, bx - 18 * k, cy + 372 * k], radius=int(8 * k), fill=CUFF,
                        outline=INK, width=W_MID)

    r_leg = _smooth_poly([
        [(bx - 14 * k, cy + 222 * k), (bx + 96 * k, cy + 222 * k), (bx + 114 * k, cy + 365 * k),
         (bx + 26 * k, cy + 365 * k), (bx + 4 * k, cy + 278 * k)],
    ])
    _draw_outlined_shape(
        canvas,
        r_leg,
        fill=JEANS,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.rectangle([bx - 14 * k, cy + 222 * k, bx + 102 * k, cy + 266 * k], fill=JEANS_SH),
    )
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([bx + 22 * k, cy + 348 * k, bx + 118 * k, cy + 372 * k], radius=int(8 * k), fill=CUFF,
                        outline=INK, width=W_MID)

    # Коричневые кеды с белой подошвой и бежевыми шнурками
    for sx, sy, dir_s in [(bx - 122 * k, cy + 366 * k, -1), (bx + 24 * k, cy + 366 * k, 1)]:
        w_s = 116 * k
        shoe_pts = _smooth_poly([
            [(sx + 10 * k, sy)],
            _quad_bezier((sx + 10 * k, sy), (sx - 6 * k, sy + 38 * k), (sx, sy + 64 * k)),
            _quad_bezier((sx, sy + 64 * k), (sx + w_s * 0.5, sy + 74 * k), (sx + w_s, sy + 64 * k)),
            _quad_bezier((sx + w_s, sy + 64 * k), (sx + w_s + 6 * k, sy + 38 * k), (sx + w_s - 10 * k, sy)),
        ])
        _draw_outlined_shape(
            canvas,
            shoe_pts,
            fill=SHOE_BROWN,
            ink=INK,
            width=W_OUT,
            hi_fn=lambda ld, ox=sx, oy=sy, ws=w_s: (
                ld.ellipse([ox + 16 * k, oy + 26 * k, ox + ws - 16 * k, oy + 58 * k], fill=SHOE_HI),
                ld.rectangle([ox - 4 * k, oy + 48 * k, ox + ws + 4 * k, oy + 74 * k], fill=SHOE_WHITE),
            ),
        )
        d = ImageDraw.Draw(canvas)
        d.line([(sx + 2 * k, sy + 50 * k), (sx + w_s - 2 * k, sy + 50 * k)], fill=INK, width=W_THIN)
        for ly in (sy + 14 * k, sy + 28 * k):
            d.line([(sx + 34 * k, ly), (sx + w_s - 34 * k, ly)], fill=(238, 196, 134, 255), width=W_THIN)

    # 3. Торс: красная футболка и широкий коричневый гитарный ремень
    torso_pts = _smooth_poly([
        [(bx - 106 * k, cy + 44 * k), (bx + 106 * k, cy + 44 * k)],
        _quad_bezier((bx + 106 * k, cy + 44 * k), (bx + 122 * k, cy + 142 * k), (bx + 112 * k, cy + 232 * k)),
        [(bx - 112 * k, cy + 232 * k)],
        _quad_bezier((bx - 112 * k, cy + 232 * k), (bx - 122 * k, cy + 142 * k), (bx - 106 * k, cy + 44 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        torso_pts,
        fill=TEE_RED,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.rectangle([bx - 120 * k, cy + 196 * k, bx + 120 * k, cy + 238 * k], fill=TEE_DARK),
        hi_fn=lambda ld: ld.ellipse([bx - 88 * k, cy + 52 * k, bx + 64 * k, cy + 128 * k], fill=TEE_HI),
    )

    # Коричневый ремень гитары через правое плечо
    strap_pts = [(bx + 54 * k, cy + 42 * k), (bx + 94 * k, cy + 46 * k), (bx + 78 * k, cy + 168 * k),
                 (bx + 40 * k, cy + 164 * k)]
    _draw_outlined_shape(canvas, strap_pts, fill=(148, 92, 48, 255), ink=INK, width=W_MID)

    # 4. Шея, уши и округлая улыбчивая чиби-голова
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([bx - 30 * k, cy - 8 * k, bx + 30 * k, cy + 56 * k], radius=int(14 * k), fill=SKIN, outline=INK,
                        width=W_OUT)
    d.pieslice([bx - 36 * k, cy + 4 * k, bx + 36 * k, cy + 44 * k], start=0, end=180, fill=SKIN_SH)

    for ex_ear, s_dir in [(bx - 182 * k, -1), (bx + 182 * k, 1)]:
        d.ellipse([ex_ear - 34 * k, cy - 126 * k, ex_ear + 34 * k, cy - 46 * k], fill=SKIN, outline=INK, width=W_OUT)
        d.ellipse([ex_ear - 16 * k + s_dir * 4 * k, cy - 104 * k, ex_ear + 16 * k + s_dir * 4 * k, cy - 66 * k],
                  fill=SKIN_SH)

    head_pts = _smooth_poly([
        _cubic_bezier((bx - 178 * k, cy - 168 * k), (bx - 190 * k, cy - 42 * k), (bx - 118 * k, cy + 18 * k),
                      (bx, cy + 20 * k)),
        _cubic_bezier((bx, cy + 20 * k), (bx + 118 * k, cy + 18 * k), (bx + 190 * k, cy - 42 * k),
                      (bx + 178 * k, cy - 168 * k)),
        _cubic_bezier((bx + 178 * k, cy - 168 * k), (bx + 162 * k, cy - 308 * k), (bx + 82 * k, cy - 336 * k),
                      (bx, cy - 336 * k)),
        _cubic_bezier((bx, cy - 336 * k), (bx - 82 * k, cy - 336 * k), (bx - 162 * k, cy - 308 * k),
                      (bx - 178 * k, cy - 168 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        head_pts,
        fill=SKIN,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: (
            ld.pieslice([bx - 180 * k, cy - 92 * k, bx + 180 * k, cy + 22 * k], start=6, end=174, fill=SKIN_SH),
            ld.ellipse([bx - 168 * k, cy - 208 * k, bx + 168 * k, cy + 2 * k], fill=SKIN),
        ),
    )
    d = ImageDraw.Draw(canvas)

    # 5. Рыжие брови, большие голубые глаза и широкая радостная улыбка
    l_brow = _quad_bezier((bx - 134 * k, cy - 172 * k), (bx - 92 * k, cy - 192 * k), (bx - 52 * k, cy - 170 * k)) + [
        (bx - 56 * k, cy - 158 * k),
        (bx - 132 * k, cy - 160 * k),
    ]
    r_brow = _quad_bezier((bx + 134 * k, cy - 172 * k), (bx + 92 * k, cy - 192 * k), (bx + 52 * k, cy - 170 * k)) + [
        (bx + 56 * k, cy - 158 * k),
        (bx + 132 * k, cy - 160 * k),
    ]
    d.polygon(l_brow, fill=HAIR_DARK)
    d.polygon(r_brow, fill=HAIR_DARK)

    for ex in (bx - 86 * k, bx + 86 * k):
        ey = cy - 108 * k
        rx_w, ry_h = 44 * k, 46 * k
        d.ellipse([ex - rx_w, ey - ry_h, ex + rx_w, ey + ry_h], fill=(252, 254, 255, 255), outline=INK, width=W_MID)
        d.arc([ex - rx_w - 2 * k, ey - ry_h - 2 * k, ex + rx_w + 2 * k, ey + ry_h * 0.72], start=190, end=350, fill=INK,
              width=int(15 * k))
        # Ярко-голубая радужка
        ix, iy = ex + 4 * k, ey - 2 * k
        ir = 32 * k
        d.ellipse([ix - ir, iy - ir, ix + ir, iy + ir], fill=(16, 68, 146, 255))
        d.pieslice([ix - ir * 0.86, iy - ir * 0.25, ix + ir * 0.86, iy + ir * 0.94], start=10, end=170,
                   fill=(44, 146, 236, 255))
        d.ellipse([ix - 15 * k, iy - 15 * k, ix + 15 * k, iy + 15 * k], fill=(14, 22, 36, 255))
        # Световые блики
        d.ellipse([ix - 22 * k, iy - 24 * k, ix - 4 * k, iy - 6 * k], fill=(255, 255, 255, 255))
        d.ellipse([ix + 8 * k, iy + 9 * k, ix + 18 * k, iy + 19 * k], fill=(255, 255, 255, 240))

    # Носик и широкая открытая улыбка
    d.arc([bx - 8 * k, cy - 72 * k, bx + 10 * k, cy - 60 * k], start=20, end=160, fill=SKIN_SH,
          width=max(2, int(4.5 * k)))
    mouth_pts = _smooth_poly([
        _quad_bezier((bx - 56 * k, cy - 46 * k), (bx, cy - 40 * k), (bx + 56 * k, cy - 46 * k)),
        _quad_bezier((bx + 56 * k, cy - 46 * k), (bx + 38 * k, cy + 8 * k), (bx - 56 * k, cy - 46 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        mouth_pts,
        fill=(152, 42, 52, 255),
        ink=INK,
        width=W_THIN,
        hi_fn=lambda ld: ld.pieslice([bx - 36 * k, cy - 32 * k, bx + 36 * k, cy + 6 * k], start=0, end=180,
                                     fill=(238, 114, 124, 255)),
    )
    d = ImageDraw.Draw(canvas)
    teeth_pts = _smooth_poly([
        _quad_bezier((bx - 48 * k, cy - 45 * k), (bx, cy - 40 * k), (bx + 48 * k, cy - 45 * k)),
        _quad_bezier((bx + 48 * k, cy - 45 * k), (bx, cy - 26 * k), (bx - 48 * k, cy - 45 * k)),
    ])
    d.polygon(teeth_pts, fill=(255, 255, 255, 255))

    # 6. Пышная взъерошенная рыже-золотистая шевелюра с мягкой чёлкой
    hair_outer = _smooth_poly([
        # Виски и боковые пушистые пряди слева
        [(bx - 168 * k, cy - 78 * k)],
        _quad_bezier((bx - 168 * k, cy - 78 * k), (bx - 216 * k, cy - 76 * k), (bx - 242 * k, cy - 102 * k)),
        _quad_bezier((bx - 242 * k, cy - 102 * k), (bx - 214 * k, cy - 126 * k), (bx - 196 * k, cy - 138 * k)),
        _quad_bezier((bx - 196 * k, cy - 138 * k), (bx - 256 * k, cy - 148 * k), (bx - 284 * k, cy - 182 * k)),
        _quad_bezier((bx - 284 * k, cy - 182 * k), (bx - 242 * k, cy - 202 * k), (bx - 216 * k, cy - 208 * k)),
        _quad_bezier((bx - 216 * k, cy - 208 * k), (bx - 278 * k, cy - 236 * k), (bx - 288 * k, cy - 282 * k)),
        _quad_bezier((bx - 288 * k, cy - 282 * k), (bx - 238 * k, cy - 294 * k), (bx - 208 * k, cy - 294 * k)),
        # Верхние пышные вихры
        _quad_bezier((bx - 208 * k, cy - 294 * k), (bx - 248 * k, cy - 356 * k), (bx - 226 * k, cy - 404 * k)),
        _quad_bezier((bx - 226 * k, cy - 404 * k), (bx - 174 * k, cy - 388 * k), (bx - 148 * k, cy - 376 * k)),
        _quad_bezier((bx - 148 * k, cy - 376 * k), (bx - 152 * k, cy - 442 * k), (bx - 112 * k, cy - 472 * k)),
        _quad_bezier((bx - 112 * k, cy - 472 * k), (bx - 78 * k, cy - 434 * k), (bx - 58 * k, cy - 412 * k)),
        _quad_bezier((bx - 58 * k, cy - 412 * k), (bx - 24 * k, cy - 472 * k), (bx + 28 * k, cy - 482 * k)),
        _quad_bezier((bx + 28 * k, cy - 482 * k), (bx + 28 * k, cy - 432 * k), (bx + 38 * k, cy - 408 * k)),
        _quad_bezier((bx + 38 * k, cy - 408 * k), (bx + 92 * k, cy - 454 * k), (bx + 144 * k, cy - 448 * k)),
        _quad_bezier((bx + 144 * k, cy - 448 * k), (bx + 126 * k, cy - 398 * k), (bx + 108 * k, cy - 376 * k)),
        # Боковые вихры справа
        _quad_bezier((bx + 108 * k, cy - 376 * k), (bx + 182 * k, cy - 394 * k), (bx + 232 * k, cy - 368 * k)),
        _quad_bezier((bx + 232 * k, cy - 368 * k), (bx + 198 * k, cy - 328 * k), (bx + 178 * k, cy - 312 * k)),
        _quad_bezier((bx + 178 * k, cy - 312 * k), (bx + 248 * k, cy - 304 * k), (bx + 276 * k, cy - 268 * k)),
        _quad_bezier((bx + 276 * k, cy - 268 * k), (bx + 232 * k, cy - 244 * k), (bx + 204 * k, cy - 236 * k)),
        _quad_bezier((bx + 204 * k, cy - 236 * k), (bx + 248 * k, cy - 202 * k), (bx + 252 * k, cy - 162 * k)),
        _quad_bezier((bx + 252 * k, cy - 162 * k), (bx + 212 * k, cy - 162 * k), (bx + 188 * k, cy - 168 * k)),
        _quad_bezier((bx + 188 * k, cy - 168 * k), (bx + 208 * k, cy - 118 * k), (bx + 194 * k, cy - 82 * k)),
        _quad_bezier((bx + 194 * k, cy - 82 * k), (bx + 172 * k, cy - 96 * k), (bx + 164 * k, cy - 112 * k)),
        # Пышная многослойная рыжая чёлка над лбом
        _quad_bezier((bx + 164 * k, cy - 112 * k), (bx + 162 * k, cy - 188 * k), (bx + 118 * k, cy - 224 * k)),
        _quad_bezier((bx + 118 * k, cy - 224 * k), (bx + 76 * k, cy - 228 * k), (bx + 36 * k, cy - 212 * k)),
        _quad_bezier((bx + 36 * k, cy - 212 * k), (bx + 16 * k, cy - 236 * k), (bx - 8 * k, cy - 258 * k)),
        _quad_bezier((bx - 8 * k, cy - 258 * k), (bx - 56 * k, cy - 222 * k), (bx - 108 * k, cy - 216 * k)),
        _quad_bezier((bx - 108 * k, cy - 216 * k), (bx - 148 * k, cy - 182 * k), (bx - 164 * k, cy - 118 * k)),
        _quad_bezier((bx - 164 * k, cy - 118 * k), (bx - 172 * k, cy - 94 * k), (bx - 168 * k, cy - 78 * k)),
    ])

    def _hair_shading(ld):
        mid_dome = _smooth_poly([
            _quad_bezier((bx - 236 * k, cy - 196 * k), (bx - 228 * k, cy - 338 * k), (bx - 104 * k, cy - 412 * k)),
            _quad_bezier((bx - 104 * k, cy - 412 * k), (bx + 44 * k, cy - 432 * k), (bx + 194 * k, cy - 332 * k)),
            _quad_bezier((bx + 194 * k, cy - 332 * k), (bx + 198 * k, cy - 224 * k), (bx + 108 * k, cy - 224 * k)),
            _quad_bezier((bx + 108 * k, cy - 224 * k), (bx - 8 * k, cy - 268 * k), (bx - 118 * k, cy - 216 * k)),
            _quad_bezier((bx - 118 * k, cy - 216 * k), (bx - 186 * k, cy - 168 * k), (bx - 236 * k, cy - 196 * k)),
        ])
        ld.polygon(mid_dome, fill=HAIR_MID)

    def _hair_highlights(ld):
        hi1 = _smooth_poly([
            _quad_bezier((bx - 112 * k, cy - 426 * k), (bx - 62 * k, cy - 352 * k), (bx - 18 * k, cy - 274 * k)),
            _quad_bezier((bx - 18 * k, cy - 274 * k), (bx - 14 * k, cy - 348 * k), (bx - 62 * k, cy - 408 * k)),
        ])
        hi2 = _smooth_poly([
            _quad_bezier((bx + 16 * k, cy - 368 * k), (bx + 58 * k, cy - 304 * k), (bx + 72 * k, cy - 238 * k)),
            _quad_bezier((bx + 72 * k, cy - 238 * k), (bx + 98 * k, cy - 294 * k), (bx + 68 * k, cy - 364 * k)),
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

    # 7. Акустическая гитара натурального дерева с тёмным пикгардом
    g_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gx, gy = bx + 12 * k, cy + 166 * k
    dread_rim = _smooth_poly([
        _cubic_bezier((gx - 115 * k, gy - 112 * k), (gx - 222 * k, gy - 112 * k), (gx - 222 * k, gy + 132 * k),
                      (gx - 108 * k, gy + 130 * k)),
        _cubic_bezier((gx - 108 * k, gy + 130 * k), (gx - 42 * k, gy + 128 * k), (gx - 14 * k, gy + 96 * k),
                      (gx + 22 * k, gy + 94 * k)),
        _cubic_bezier((gx + 22 * k, gy + 94 * k), (gx + 68 * k, gy + 94 * k), (gx + 102 * k, gy + 74 * k),
                      (gx + 104 * k, gy + 18 * k)),
        [(gx + 104 * k, gy - 24 * k)],
        _cubic_bezier((gx + 104 * k, gy - 24 * k), (gx + 98 * k, gy - 78 * k), (gx + 54 * k, gy - 92 * k),
                      (gx + 14 * k, gy - 84 * k)),
        _cubic_bezier((gx + 14 * k, gy - 84 * k), (gx - 24 * k, gy - 78 * k), (gx - 54 * k, gy - 112 * k),
                      (gx - 115 * k, gy - 112 * k)),
    ])
    _draw_outlined_shape(g_layer, dread_rim, fill=WOOD_DARK, ink=INK, width=W_OUT)

    dread_top = _smooth_poly([
        _cubic_bezier((gx - 115 * k, gy - 118 * k), (gx - 216 * k, gy - 118 * k), (gx - 216 * k, gy + 114 * k),
                      (gx - 108 * k, gy + 112 * k)),
        _cubic_bezier((gx - 108 * k, gy + 112 * k), (gx - 44 * k, gy + 110 * k), (gx - 16 * k, gy + 82 * k),
                      (gx + 22 * k, gy + 80 * k)),
        _cubic_bezier((gx + 22 * k, gy + 80 * k), (gx + 68 * k, gy + 80 * k), (gx + 102 * k, gy + 60 * k),
                      (gx + 102 * k, gy + 0 * k)),
        _cubic_bezier((gx + 102 * k, gy + 0 * k), (gx + 102 * k, gy - 68 * k), (gx + 58 * k, gy - 86 * k),
                      (gx + 16 * k, gy - 78 * k)),
        _cubic_bezier((gx + 16 * k, gy - 78 * k), (gx - 22 * k, gy - 70 * k), (gx - 52 * k, gy - 118 * k),
                      (gx - 115 * k, gy - 118 * k)),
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
    rx, ry = gx + 18 * k, gy - 2 * k
    gd.ellipse([rx - 44 * k, ry - 44 * k, rx + 44 * k, ry + 44 * k], fill=WOOD_HI, outline=INK,
               width=max(2, int(4 * k)))
    gd.ellipse([rx - 36 * k, ry - 36 * k, rx + 36 * k, ry + 36 * k], fill=(38, 22, 16, 255), outline=INK, width=W_THIN)
    pg_pts = _smooth_poly([
        _cubic_bezier((rx - 22 * k, ry + 34 * k), (rx + 18 * k, ry + 26 * k), (rx + 56 * k, ry + 36 * k),
                      (rx + 64 * k, ry + 56 * k)),
        _cubic_bezier((rx + 64 * k, ry + 56 * k), (rx + 56 * k, ry + 78 * k), (rx - 14 * k, ry + 84 * k),
                      (rx - 36 * k, ry + 64 * k)),
        _quad_bezier((rx - 36 * k, ry + 64 * k), (rx - 38 * k, ry + 44 * k), (rx - 22 * k, ry + 34 * k)),
    ])
    gd.polygon(pg_pts, fill=(48, 26, 18, 255), outline=INK)
    gd.rounded_rectangle([gx - 116 * k, gy - 38 * k, gx - 88 * k, gy + 38 * k], radius=int(6 * k), fill=WOOD_DARK,
                         outline=INK, width=W_THIN)
    gd.line([(gx - 100 * k, gy - 32 * k), (gx - 100 * k, gy + 32 * k)], fill=(250, 246, 238, 255),
            width=max(2, int(4 * k)))

    # Гриф, лады, голова грифа и колки
    gd.rectangle([gx + 86 * k, gy - 21 * k, gx + 372 * k, gy + 21 * k], fill=(82, 50, 34, 255), outline=INK,
                 width=W_MID)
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
    for tx in (gx + 392 * k, gx + 418 * k, gx + 444 * k):
        gd.ellipse([tx - 7 * k, gy - 42 * k, tx + 7 * k, gy - 28 * k], fill=(215, 210, 202, 255), outline=INK,
                   width=max(2, int(3 * k)))
        gd.ellipse([tx - 7 * k, gy + 26 * k, tx + 7 * k, gy + 40 * k], fill=(215, 210, 202, 255), outline=INK,
                   width=max(2, int(3 * k)))
    for sy in (-13 * k, -7.5 * k, -2.5 * k, 2.5 * k, 7.5 * k, 13 * k):
        gd.line([(gx - 98 * k, gy + sy), (gx + 372 * k, gy + sy)], fill=(242, 236, 224, 225),
                width=max(2, int(2.6 * k)))

    g_rot = g_layer.rotate(20, resample=Image.Resampling.BICUBIC, center=(gx, gy))
    canvas.alpha_composite(g_rot)

    # 8. Руки в красных рукавах футболки и коричневых кожаных напульсниках
    d = ImageDraw.Draw(canvas)
    # Правая рука (над струнами)
    d.rounded_rectangle([bx - 166 * k, cy + 54 * k, bx - 104 * k, cy + 132 * k], radius=int(24 * k), fill=TEE_RED,
                        outline=INK, width=W_OUT)
    d.rounded_rectangle([bx - 154 * k, cy + 114 * k, bx - 64 * k, cy + 194 * k], radius=int(22 * k), fill=SKIN,
                        outline=INK, width=W_MID)
    # Коричневый напульсник на правой руке
    d.rounded_rectangle([bx - 152 * k, cy + 132 * k, bx - 94 * k, cy + 162 * k], radius=int(10 * k),
                        fill=(88, 52, 34, 255), outline=INK, width=W_THIN)
    # Левая рука (на грифе)
    d.rounded_rectangle([bx + 112 * k, cy + 52 * k, bx + 188 * k, cy + 104 * k], radius=int(22 * k), fill=TEE_RED,
                        outline=INK, width=W_OUT)
    d.ellipse([bx + 178 * k, cy + 44 * k, bx + 246 * k, cy + 102 * k], fill=SKIN, outline=INK, width=W_MID)
    # Коричневый напульсник на левой руке
    d.rounded_rectangle([bx + 166 * k, cy + 54 * k, bx + 196 * k, cy + 102 * k], radius=int(10 * k),
                        fill=(88, 52, 34, 255), outline=INK, width=W_THIN)

    return canvas


def build_avatar(out_size: int = 512, ss: int = 4) -> Image.Image:
    """Рендерит аватар в высоком разрешении (2048x2048 -> 512x512)."""
    img = draw_avatar_5(out_size * ss)
    return img.resize((out_size, out_size), Image.Resampling.LANCZOS)