"""Аватар 1: чиби-рокер с чёрными волосами, футболкой с молнией и красной гитарой Explorer (HD 512x512)."""

from PIL import Image, ImageDraw, ImageFilter

AVATAR_KEY = "studio_avatar_1"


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


def draw_avatar_1(S: int) -> Image.Image:
    """Художественная 4x SSAA отрисовка чиби-рокера с гитарой Explorer (S = 2048 -> 512)."""
    k = S / 1024.0
    cx, cy = S * 0.5, S * 0.5
    bx = cx - 18 * k

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    INK = (20, 20, 26, 255)
    W_OUT = max(4, int(11 * k))
    W_MID = max(3, int(8 * k))
    W_THIN = max(2, int(5 * k))

    SKIN = (248, 200, 174, 255)
    SKIN_SH = (224, 160, 134, 255)

    HAIR_BASE = (22, 23, 28, 255)
    HAIR_MID = (42, 45, 54, 255)
    HAIR_HI = (74, 78, 92, 255)

    LEATHER = (36, 38, 46, 255)
    LEATHER_SH = (20, 22, 28, 255)
    LEATHER_HI = (82, 88, 102, 255)

    JEANS = (54, 58, 66, 255)
    JEANS_SH = (34, 36, 42, 255)
    PATCH = (74, 80, 92, 255)
    LACE_RED = (196, 34, 46, 255)

    EXP_RED = (182, 24, 36, 255)
    EXP_DARK = (112, 12, 20, 255)
    EXP_HI = (234, 72, 86, 255)

    # 1. Мягкая тень под ногами
    sh_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh_layer).ellipse(
        [bx - 215 * k, cy + 404 * k, bx + 250 * k, cy + 448 * k],
        fill=(0, 0, 0, 75),
    )
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(int(12 * k)))
    canvas.alpha_composite(sh_layer)
    d = ImageDraw.Draw(canvas)

    # 2. Широко расставленные ноги в тёмно-серых джинсах с заплатками
    legs_pts = _smooth_poly([
        _quad_bezier((bx - 114 * k, cy + 206 * k), (bx - 142 * k, cy + 286 * k), (bx - 168 * k, cy + 362 * k)),
        [(bx - 82 * k, cy + 368 * k)],
        _quad_bezier((bx - 82 * k, cy + 368 * k), (bx - 42 * k, cy + 294 * k), (bx + 4 * k, cy + 266 * k)),
        _quad_bezier((bx + 4 * k, cy + 266 * k), (bx + 54 * k, cy + 298 * k), (bx + 94 * k, cy + 368 * k)),
        [(bx + 182 * k, cy + 360 * k)],
        _quad_bezier((bx + 182 * k, cy + 360 * k), (bx + 158 * k, cy + 282 * k), (bx + 124 * k, cy + 206 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        legs_pts,
        fill=JEANS,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.rectangle([bx - 170 * k, cy + 206 * k, bx + 190 * k, cy + 252 * k], fill=JEANS_SH),
    )
    d = ImageDraw.Draw(canvas)

    # Заплатки на коленях
    l_patch = [(bx - 142 * k, cy + 284 * k), (bx - 102 * k, cy + 278 * k), (bx - 96 * k, cy + 318 * k), (bx - 138 * k, cy + 324 * k)]
    r_patch = [(bx + 104 * k, cy + 276 * k), (bx + 146 * k, cy + 282 * k), (bx + 142 * k, cy + 324 * k), (bx + 100 * k, cy + 318 * k)]
    for patch in (l_patch, r_patch):
        d.polygon(patch, fill=PATCH, outline=INK)
        d.line(patch + [patch[0]], fill=INK, width=max(2, int(3.5 * k)))

    # 3. Массивные чёрные ботинки с красными шнурками
    l_boot = _smooth_poly([
        [(bx - 172 * k, cy + 340 * k)],
        _quad_bezier((bx - 172 * k, cy + 340 * k), (bx - 212 * k, cy + 376 * k), (bx - 224 * k, cy + 414 * k)),
        _quad_bezier((bx - 224 * k, cy + 414 * k), (bx - 150 * k, cy + 434 * k), (bx - 74 * k, cy + 418 * k)),
        [(bx - 76 * k, cy + 344 * k)],
    ])
    _draw_outlined_shape(
        canvas,
        l_boot,
        fill=LEATHER,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: ld.ellipse([bx - 210 * k, cy + 378 * k, bx - 146 * k, cy + 404 * k], fill=LEATHER_HI),
    )

    r_boot = _smooth_poly([
        [(bx + 90 * k, cy + 342 * k)],
        [(bx + 88 * k, cy + 418 * k)],
        _quad_bezier((bx + 88 * k, cy + 418 * k), (bx + 166 * k, cy + 434 * k), (bx + 238 * k, cy + 412 * k)),
        _quad_bezier((bx + 238 * k, cy + 412 * k), (bx + 226 * k, cy + 374 * k), (bx + 186 * k, cy + 338 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        r_boot,
        fill=LEATHER,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: ld.ellipse([bx + 158 * k, cy + 376 * k, bx + 222 * k, cy + 402 * k], fill=LEATHER_HI),
    )
    d = ImageDraw.Draw(canvas)
    d.line([(bx - 222 * k, cy + 404 * k), (bx - 76 * k, cy + 408 * k)], fill=INK, width=W_MID)
    d.line([(bx + 90 * k, cy + 408 * k), (bx + 236 * k, cy + 402 * k)], fill=INK, width=W_MID)
    for ly in (cy + 354 * k, cy + 368 * k, cy + 382 * k):
        d.line([(bx - 156 * k, ly - 3 * k), (bx - 114 * k, ly + 4 * k)], fill=LACE_RED, width=W_THIN)
        d.line([(bx - 114 * k, ly - 3 * k), (bx - 156 * k, ly + 4 * k)], fill=LACE_RED, width=W_THIN)
        d.line([(bx + 124 * k, ly - 3 * k), (bx + 168 * k, ly + 4 * k)], fill=LACE_RED, width=W_THIN)
        d.line([(bx + 168 * k, ly - 3 * k), (bx + 124 * k, ly + 4 * k)], fill=LACE_RED, width=W_THIN)

    # 4. Торс: чёрная футболка с голубой молнией + косуха со значками и шипами
    torso_pts = _smooth_poly([
        [(bx - 116 * k, cy + 32 * k), (bx + 116 * k, cy + 32 * k)],
        _quad_bezier((bx + 116 * k, cy + 32 * k), (bx + 132 * k, cy + 125 * k), (bx + 118 * k, cy + 216 * k)),
        [(bx - 118 * k, cy + 216 * k)],
        _quad_bezier((bx - 118 * k, cy + 216 * k), (bx - 132 * k, cy + 125 * k), (bx - 116 * k, cy + 32 * k)),
    ])
    _draw_outlined_shape(canvas, torso_pts, fill=(28, 30, 38, 255), ink=INK, width=W_OUT)
    d = ImageDraw.Draw(canvas)

    bolt_pts = [
        (bx + 6 * k, cy + 72 * k),
        (bx - 18 * k, cy + 118 * k),
        (bx + 2 * k, cy + 118 * k),
        (bx - 12 * k, cy + 162 * k),
        (bx + 24 * k, cy + 110 * k),
        (bx + 4 * k, cy + 110 * k),
    ]
    d.polygon(bolt_pts, fill=(92, 206, 255, 255), outline=(36, 128, 224, 255))
    d.line(bolt_pts + [bolt_pts[0]], fill=(215, 246, 255, 255), width=max(2, int(3 * k)))

    l_jacket = [(bx - 122 * k, cy + 30 * k), (bx - 36 * k, cy + 34 * k), (bx - 42 * k, cy + 214 * k), (bx - 122 * k, cy + 214 * k)]
    r_jacket = [(bx + 36 * k, cy + 34 * k), (bx + 122 * k, cy + 30 * k), (bx + 122 * k, cy + 214 * k), (bx + 42 * k, cy + 214 * k)]
    _draw_outlined_shape(canvas, l_jacket, fill=LEATHER, ink=INK, width=W_OUT)
    _draw_outlined_shape(canvas, r_jacket, fill=LEATHER, ink=INK, width=W_OUT)

    _draw_outlined_shape(
        canvas,
        [(bx - 92 * k, cy + 32 * k), (bx - 28 * k, cy + 62 * k), (bx - 56 * k, cy + 112 * k), (bx - 108 * k, cy + 72 * k)],
        fill=LEATHER_HI,
        ink=INK,
        width=W_MID,
    )
    _draw_outlined_shape(
        canvas,
        [(bx + 92 * k, cy + 32 * k), (bx + 28 * k, cy + 62 * k), (bx + 56 * k, cy + 112 * k), (bx + 108 * k, cy + 72 * k)],
        fill=LEATHER_HI,
        ink=INK,
        width=W_MID,
    )
    d = ImageDraw.Draw(canvas)

    for sp_x in (bx - 118 * k, bx - 102 * k, bx + 102 * k, bx + 118 * k):
        d.polygon(
            [(sp_x - 7 * k, cy + 34 * k), (sp_x, cy + 18 * k), (sp_x + 7 * k, cy + 34 * k)],
            fill=(210, 220, 232, 255),
            outline=INK,
        )

    d.ellipse([bx - 82 * k, cy + 66 * k, bx - 64 * k, cy + 84 * k], fill=(224, 56, 72, 255), outline=INK, width=max(2, int(3 * k)))
    d.ellipse([bx - 64 * k, cy + 84 * k, bx - 46 * k, cy + 102 * k], fill=(78, 178, 242, 255), outline=INK, width=max(2, int(3 * k)))

    strap_pts = [(bx + 54 * k, cy + 28 * k), (bx + 96 * k, cy + 34 * k), (bx + 76 * k, cy + 168 * k), (bx + 36 * k, cy + 162 * k)]
    _draw_outlined_shape(canvas, strap_pts, fill=(44, 46, 56, 255), ink=INK, width=W_MID)
    d = ImageDraw.Draw(canvas)
    d.polygon(
        [(bx + 72 * k, cy + 56 * k), (bx + 62 * k, cy + 76 * k), (bx + 72 * k, cy + 76 * k), (bx + 64 * k, cy + 96 * k), (bx + 82 * k, cy + 72 * k), (bx + 72 * k, cy + 72 * k)],
        fill=(248, 206, 56, 255),
    )
    d.ellipse([bx + 56 * k, cy + 106 * k, bx + 72 * k, cy + 122 * k], fill=(228, 52, 68, 255))

    for chain_seg in [
        _quad_bezier((bx - 122 * k, cy + 196 * k), (bx - 148 * k, cy + 258 * k), (bx - 96 * k, cy + 244 * k), steps=14),
        _quad_bezier((bx + 56 * k, cy + 196 * k), (bx + 114 * k, cy + 246 * k), (bx + 138 * k, cy + 206 * k), steps=14),
    ]:
        for cx_p, cy_p in chain_seg[::2]:
            d.ellipse([cx_p - 7 * k, cy_p - 5 * k, cx_p + 7 * k, cy_p + 5 * k], fill=(195, 204, 216, 255), outline=INK, width=max(2, int(3 * k)))

    # 5. Шея, уши и чистая чиби-голова
    d.rounded_rectangle([bx - 32 * k, cy - 22 * k, bx + 32 * k, cy + 44 * k], radius=int(15 * k), fill=SKIN, outline=INK, width=W_OUT)
    d.pieslice([bx - 38 * k, cy - 12 * k, bx + 38 * k, cy + 32 * k], start=0, end=180, fill=SKIN_SH)

    for ex_ear, s_dir in [(bx - 168 * k, -1), (bx + 168 * k, 1)]:
        d.ellipse([ex_ear - 32 * k, cy - 154 * k, ex_ear + 32 * k, cy - 76 * k], fill=SKIN, outline=INK, width=W_OUT)
        d.ellipse([ex_ear - 15 * k + s_dir * 4 * k, cy - 132 * k, ex_ear + 15 * k + s_dir * 4 * k, cy - 94 * k], fill=SKIN_SH)

    head_pts = _smooth_poly([
        _cubic_bezier((bx - 164 * k, cy - 196 * k), (bx - 178 * k, cy - 72 * k), (bx - 112 * k, cy - 6 * k), (bx, cy - 4 * k)),
        _cubic_bezier((bx, cy - 4 * k), (bx + 112 * k, cy - 6 * k), (bx + 178 * k, cy - 72 * k), (bx + 164 * k, cy - 196 * k)),
        _cubic_bezier((bx + 164 * k, cy - 196 * k), (bx + 148 * k, cy - 326 * k), (bx + 76 * k, cy - 352 * k), (bx, cy - 352 * k)),
        _cubic_bezier((bx, cy - 352 * k), (bx - 76 * k, cy - 352 * k), (bx - 148 * k, cy - 326 * k), (bx - 164 * k, cy - 196 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        head_pts,
        fill=SKIN,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: (
            ld.pieslice([bx - 166 * k, cy - 116 * k, bx + 166 * k, cy - 2 * k], start=8, end=172, fill=SKIN_SH),
            ld.ellipse([bx - 154 * k, cy - 216 * k, bx + 154 * k, cy - 22 * k], fill=SKIN),
        ),
    )
    d = ImageDraw.Draw(canvas)

    # 6. Брови, каре-оливковые глаза и широкая улыбка
    l_brow = _quad_bezier((bx - 122 * k, cy - 196 * k), (bx - 82 * k, cy - 216 * k), (bx - 42 * k, cy - 194 * k)) + [
        (bx - 46 * k, cy - 182 * k),
        (bx - 120 * k, cy - 184 * k),
    ]
    r_brow = _quad_bezier((bx + 132 * k, cy - 202 * k), (bx + 94 * k, cy - 222 * k), (bx + 54 * k, cy - 200 * k)) + [
        (bx + 58 * k, cy - 188 * k),
        (bx + 130 * k, cy - 190 * k),
    ]
    d.polygon(l_brow, fill=HAIR_BASE)
    d.polygon(r_brow, fill=HAIR_BASE)

    for ex, ey in [(bx - 76 * k, cy - 134 * k), (bx + 84 * k, cy - 138 * k)]:
        rx_w, ry_h = 40 * k, 42 * k
        d.ellipse([ex - rx_w, ey - ry_h, ex + rx_w, ey + ry_h], fill=(252, 254, 255, 255), outline=INK, width=W_MID)
        d.arc([ex - rx_w - 2 * k, ey - ry_h - 2 * k, ex + rx_w + 2 * k, ey + ry_h * 0.72], start=190, end=350, fill=INK, width=int(14 * k))
        ix, iy = ex + 6 * k, ey - 3 * k
        ir = 28 * k
        d.ellipse([ix - ir, iy - ir, ix + ir, iy + ir], fill=(64, 52, 26, 255))
        d.pieslice([ix - ir * 0.86, iy - ir * 0.25, ix + ir * 0.86, iy + ir * 0.94], start=10, end=170, fill=(138, 118, 56, 255))
        d.ellipse([ix - 13 * k, iy - 13 * k, ix + 13 * k, iy + 13 * k], fill=(20, 18, 16, 255))
        d.ellipse([ix - 20 * k, iy - 22 * k, ix - 3 * k, iy - 5 * k], fill=(255, 255, 255, 255))
        d.ellipse([ix + 7 * k, iy + 8 * k, ix + 16 * k, iy + 17 * k], fill=(255, 255, 255, 240))

    d.arc([bx + 4 * k, cy - 104 * k, bx + 18 * k, cy - 92 * k], start=20, end=160, fill=SKIN_SH, width=max(2, int(4.5 * k)))
    mouth_pts = _smooth_poly([
        _quad_bezier((bx - 52 * k, cy - 72 * k), (bx + 6 * k, cy - 66 * k), (bx + 64 * k, cy - 76 * k)),
        _quad_bezier((bx + 64 * k, cy - 76 * k), (bx + 44 * k, cy - 22 * k), (bx - 52 * k, cy - 72 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        mouth_pts,
        fill=(146, 44, 54, 255),
        ink=INK,
        width=W_THIN,
        hi_fn=lambda ld: ld.pieslice([bx - 32 * k, cy - 58 * k, bx + 42 * k, cy - 24 * k], start=0, end=180, fill=(234, 114, 124, 255)),
    )
    d = ImageDraw.Draw(canvas)
    teeth_pts = _smooth_poly([
        _quad_bezier((bx - 44 * k, cy - 71 * k), (bx + 6 * k, cy - 66 * k), (bx + 54 * k, cy - 74 * k)),
        _quad_bezier((bx + 54 * k, cy - 74 * k), (bx + 6 * k, cy - 52 * k), (bx - 44 * k, cy - 71 * k)),
    ])
    d.polygon(teeth_pts, fill=(255, 255, 255, 255))

    # 7. Пышная взъерошенная чёрная причёска с деликатными графитовыми бликами
    hair_outer = _smooth_poly([
        [(bx - 128 * k, cy - 48 * k)],
        _quad_bezier((bx - 128 * k, cy - 48 * k), (bx - 166 * k, cy - 22 * k), (bx - 202 * k, cy - 32 * k)),
        _quad_bezier((bx - 202 * k, cy - 32 * k), (bx - 194 * k, cy - 62 * k), (bx - 182 * k, cy - 82 * k)),
        _quad_bezier((bx - 182 * k, cy - 82 * k), (bx - 236 * k, cy - 84 * k), (bx - 266 * k, cy - 112 * k)),
        _quad_bezier((bx - 266 * k, cy - 112 * k), (bx - 234 * k, cy - 138 * k), (bx - 212 * k, cy - 152 * k)),
        _quad_bezier((bx - 212 * k, cy - 152 * k), (bx - 278 * k, cy - 168 * k), (bx - 304 * k, cy - 204 * k)),
        _quad_bezier((bx - 304 * k, cy - 204 * k), (bx - 256 * k, cy - 222 * k), (bx - 226 * k, cy - 226 * k)),
        _quad_bezier((bx - 226 * k, cy - 226 * k), (bx - 282 * k, cy - 264 * k), (bx - 286 * k, cy - 308 * k)),
        _quad_bezier((bx - 286 * k, cy - 308 * k), (bx - 236 * k, cy - 314 * k), (bx - 206 * k, cy - 312 * k)),
        _quad_bezier((bx - 206 * k, cy - 312 * k), (bx - 238 * k, cy - 374 * k), (bx - 216 * k, cy - 418 * k)),
        _quad_bezier((bx - 216 * k, cy - 418 * k), (bx - 168 * k, cy - 398 * k), (bx - 144 * k, cy - 384 * k)),
        _quad_bezier((bx - 144 * k, cy - 384 * k), (bx - 148 * k, cy - 446 * k), (bx - 112 * k, cy - 476 * k)),
        _quad_bezier((bx - 112 * k, cy - 476 * k), (bx - 82 * k, cy - 438 * k), (bx - 64 * k, cy - 416 * k)),
        _quad_bezier((bx - 64 * k, cy - 416 * k), (bx - 38 * k, cy - 472 * k), (bx + 12 * k, cy - 486 * k)),
        _quad_bezier((bx + 12 * k, cy - 486 * k), (bx + 16 * k, cy - 436 * k), (bx + 28 * k, cy - 412 * k)),
        _quad_bezier((bx + 28 * k, cy - 412 * k), (bx + 76 * k, cy - 458 * k), (bx + 126 * k, cy - 458 * k)),
        _quad_bezier((bx + 126 * k, cy - 458 * k), (bx + 112 * k, cy - 408 * k), (bx + 98 * k, cy - 386 * k)),
        _quad_bezier((bx + 98 * k, cy - 386 * k), (bx + 168 * k, cy - 404 * k), (bx + 216 * k, cy - 384 * k)),
        _quad_bezier((bx + 216 * k, cy - 384 * k), (bx + 186 * k, cy - 344 * k), (bx + 166 * k, cy - 328 * k)),
        _quad_bezier((bx + 166 * k, cy - 328 * k), (bx + 236 * k, cy - 324 * k), (bx + 266 * k, cy - 294 * k)),
        _quad_bezier((bx + 266 * k, cy - 294 * k), (bx + 224 * k, cy - 266 * k), (bx + 196 * k, cy - 256 * k)),
        _quad_bezier((bx + 196 * k, cy - 256 * k), (bx + 244 * k, cy - 224 * k), (bx + 248 * k, cy - 186 * k)),
        _quad_bezier((bx + 248 * k, cy - 186 * k), (bx + 206 * k, cy - 184 * k), (bx + 182 * k, cy - 188 * k)),
        _quad_bezier((bx + 182 * k, cy - 188 * k), (bx + 204 * k, cy - 144 * k), (bx + 192 * k, cy - 108 * k)),
        _quad_bezier((bx + 192 * k, cy - 108 * k), (bx + 166 * k, cy - 118 * k), (bx + 154 * k, cy - 132 * k)),
        _quad_bezier((bx + 154 * k, cy - 132 * k), (bx + 148 * k, cy - 208 * k), (bx + 108 * k, cy - 242 * k)),
        _quad_bezier((bx + 108 * k, cy - 242 * k), (bx + 68 * k, cy - 244 * k), (bx + 36 * k, cy - 226 * k)),
        _quad_bezier((bx + 36 * k, cy - 226 * k), (bx + 18 * k, cy - 248 * k), (bx - 4 * k, cy - 274 * k)),
        _quad_bezier((bx - 4 * k, cy - 274 * k), (bx - 48 * k, cy - 238 * k), (bx - 96 * k, cy - 234 * k)),
        _quad_bezier((bx - 96 * k, cy - 234 * k), (bx - 134 * k, cy - 196 * k), (bx - 144 * k, cy - 136 * k)),
        _quad_bezier((bx - 144 * k, cy - 136 * k), (bx - 154 * k, cy - 88 * k), (bx - 128 * k, cy - 48 * k)),
    ])

    def _hair_shading(ld):
        mid_dome = _smooth_poly([
            _quad_bezier((bx - 218 * k, cy - 224 * k), (bx - 214 * k, cy - 356 * k), (bx - 96 * k, cy - 418 * k)),
            _quad_bezier((bx - 96 * k, cy - 418 * k), (bx + 42 * k, cy - 434 * k), (bx + 178 * k, cy - 344 * k)),
            _quad_bezier((bx + 178 * k, cy - 344 * k), (bx + 186 * k, cy - 244 * k), (bx + 96 * k, cy - 242 * k)),
            _quad_bezier((bx + 96 * k, cy - 242 * k), (bx - 12 * k, cy - 284 * k), (bx - 118 * k, cy - 232 * k)),
            _quad_bezier((bx - 118 * k, cy - 232 * k), (bx - 178 * k, cy - 188 * k), (bx - 218 * k, cy - 224 * k)),
        ])
        ld.polygon(mid_dome, fill=HAIR_MID)

    def _hair_highlights(ld):
        hi_1 = _smooth_poly([
            _quad_bezier((bx - 102 * k, cy - 436 * k), (bx - 56 * k, cy - 364 * k), (bx - 18 * k, cy - 286 * k)),
            _quad_bezier((bx - 18 * k, cy - 286 * k), (bx - 16 * k, cy - 356 * k), (bx - 58 * k, cy - 416 * k)),
        ])
        hi_2 = _smooth_poly([
            _quad_bezier((bx + 14 * k, cy - 376 * k), (bx + 54 * k, cy - 314 * k), (bx + 68 * k, cy - 248 * k)),
            _quad_bezier((bx + 68 * k, cy - 248 * k), (bx + 92 * k, cy - 302 * k), (bx + 62 * k, cy - 372 * k)),
        ])
        ld.polygon(hi_1, fill=HAIR_HI)
        ld.polygon(hi_2, fill=HAIR_HI)

    _draw_outlined_shape(
        canvas,
        hair_outer,
        fill=HAIR_BASE,
        ink=INK,
        width=W_OUT,
        shadow_fn=_hair_shading,
        hi_fn=_hair_highlights,
    )

    # 8. Правильная форма электрогитары Gibson/Epiphone Explorer
    g_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gx, gy = bx + 16 * k, cy + 164 * k
    # Классический силуэт Explorer:
    # ровная верхняя грань корпуса -> пятка грифа -> передний рог -> внутренний угол -> задний острый хвост -> скос к верхней грани
    explorer_pts = [
        (gx - 216 * k, gy - 68 * k),   # 1. Верхний левый угол корпуса
        (gx + 106 * k, gy - 42 * k),   # 2. Верхний край стыка с грифом (ровная линия)
        (gx + 106 * k, gy + 26 * k),   # 3. Нижний край стыка с грифом
        (gx + 162 * k, gy + 44 * k),   # 4. Острый передний нижний рог
        (gx + 54 * k, gy + 94 * k),    # 5. Внутренний вырез нижней деки
        (gx - 118 * k, gy + 154 * k),  # 6. Острый длинный задний нижний плавник
        (gx - 144 * k, gy + 32 * k),   # 7. Внутренний изгиб между хвостами
    ]
    _draw_outlined_shape(
        g_layer,
        explorer_pts,
        fill=EXP_RED,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.polygon(
            [(gx - 230 * k, gy + 24 * k), (gx + 175 * k, gy + 32 * k), (gx + 175 * k, gy + 170 * k), (gx - 230 * k, gy + 170 * k)],
            fill=EXP_DARK,
        ),
        hi_fn=lambda ld: ld.line(
            [(gx - 210 * k, gy - 63 * k), (gx + 102 * k, gy - 38 * k)],
            fill=EXP_HI,
            width=max(3, int(7 * k)),
        ),
    )
    gd = ImageDraw.Draw(g_layer)
    # Классический треугольно-угловатый чёрный пикгард Explorer с белой окантовкой
    pg_pts = [
        (gx - 34 * k, gy - 50 * k),
        (gx + 102 * k, gy - 38 * k),
        (gx + 102 * k, gy + 24 * k),
        (gx + 144 * k, gy + 42 * k),
        (gx + 52 * k, gy + 82 * k),
        (gx - 34 * k, gy + 48 * k),
    ]
    gd.polygon(pg_pts, fill=(28, 30, 36, 255), outline=(228, 232, 240, 255))
    gd.line(pg_pts + [pg_pts[0]], fill=(228, 232, 240, 255), width=max(2, int(3.5 * k)))
    # Бридж Tune-O-Matic, стопбар и 2 хамбакера
    gd.rounded_rectangle([gx - 144 * k, gy - 34 * k, gx - 122 * k, gy + 34 * k], radius=int(4 * k), fill=(195, 204, 216, 255), outline=INK, width=max(2, int(3.5 * k)))
    gd.rounded_rectangle([gx - 106 * k, gy - 36 * k, gx - 84 * k, gy + 36 * k], radius=int(4 * k), fill=(210, 218, 228, 255), outline=INK, width=max(2, int(3.5 * k)))
    for px in (gx - 46 * k, gx + 24 * k):
        gd.rounded_rectangle([px - 14 * k, gy - 34 * k, px + 14 * k, gy + 34 * k], radius=int(4 * k), fill=(44, 48, 56, 255), outline=(205, 214, 224, 255), width=max(2, int(4 * k)))
    # 3 ручки громкости/тона в ряд вдоль нижнего края
    for kx, ky in [(gx - 34 * k, gy + 72 * k), (gx + 4 * k, gy + 66 * k), (gx + 42 * k, gy + 60 * k)]:
        gd.ellipse([kx - 8 * k, ky - 8 * k, kx + 8 * k, ky + 8 * k], fill=(32, 34, 40, 255), outline=(205, 214, 224, 255), width=max(2, int(3 * k)))
    # Гриф, лады, голова грифа Explorer с 6 колками в ряд и 6 струн
    gd.rectangle([gx + 102 * k, gy - 20 * k, gx + 378 * k, gy + 20 * k], fill=(82, 52, 42, 255), outline=INK, width=W_MID)
    for fx in range(int(gx + 134 * k), int(gx + 370 * k), max(1, int(34 * k))):
        gd.line([(fx, gy - 17 * k), (fx, gy + 17 * k)], fill=(215, 224, 234, 255), width=max(2, int(3.5 * k)))
    head_pts = [
        (gx + 376 * k, gy - 22 * k),
        (gx + 482 * k, gy - 42 * k),
        (gx + 458 * k, gy + 16 * k),
        (gx + 376 * k, gy + 22 * k),
    ]
    _draw_outlined_shape(g_layer, head_pts, fill=EXP_RED, ink=INK, width=W_MID)
    gd = ImageDraw.Draw(g_layer)
    for tx in range(int(gx + 390 * k), int(gx + 460 * k), max(1, int(14 * k))):
        gd.ellipse([tx - 5 * k, gy + 20 * k, tx + 5 * k, gy + 32 * k], fill=(215, 224, 234, 255), outline=INK, width=max(2, int(3 * k)))
    for sy in (-12 * k, -6 * k, 0, 6 * k, 12 * k):
        gd.line([(gx - 132 * k, gy + sy), (gx + 376 * k, gy + sy)], fill=(238, 244, 250, 225), width=max(2, int(2.8 * k)))
    g_rot = g_layer.rotate(24, resample=Image.Resampling.BICUBIC, center=(gx, gy))
    canvas.alpha_composite(g_rot)

    # 9. Руки в кожаных рукавах
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([bx - 148 * k, cy + 62 * k, bx - 88 * k, cy + 168 * k], radius=int(24 * k), fill=LEATHER, outline=INK, width=W_OUT)
    d.rounded_rectangle([bx - 138 * k, cy + 142 * k, bx - 78 * k, cy + 172 * k], radius=int(10 * k), fill=LEATHER_HI, outline=INK, width=W_THIN)
    d.ellipse([bx - 116 * k, cy + 160 * k, bx - 54 * k, cy + 208 * k], fill=SKIN, outline=INK, width=W_MID)
    d.rounded_rectangle([bx + 122 * k, cy + 56 * k, bx + 206 * k, cy + 110 * k], radius=int(22 * k), fill=LEATHER, outline=INK, width=W_OUT)
    d.ellipse([bx + 196 * k, cy + 38 * k, bx + 254 * k, cy + 92 * k], fill=SKIN, outline=INK, width=W_MID)

    return canvas


def build_avatar(out_size: int = 512, ss: int = 4) -> Image.Image:
    """Рендерит аватар в высоком разрешении (2048x2048 -> 512x512)."""
    img = draw_avatar_1(out_size * ss)
    return img.resize((out_size, out_size), Image.Resampling.LANCZOS)