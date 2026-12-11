"""Аватар 10: суровый чиби-металлист с длинными чёрными волосами, бородой и серебристой гитарой SG (HD 512x512)."""

from PIL import Image, ImageDraw, ImageFilter

AVATAR_KEY = "studio_avatar_10"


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
    raw = []
    for seg in segments:
        if raw and seg:
            raw.extend(seg[1:])
        else:
            raw.extend(seg)
    cleaned = []
    for pt in raw:
        x, y = float(pt[0]), float(pt[1])
        if not cleaned or abs(x - cleaned[-1][0]) > 0.25 or abs(y - cleaned[-1][1]) > 0.25:
            cleaned.append((x, y))
    if len(cleaned) > 2 and abs(cleaned[0][0] - cleaned[-1][0]) <= 0.25 and abs(cleaned[0][1] - cleaned[-1][1]) <= 0.25:
        cleaned.pop()
    return cleaned


def _draw_outlined_shape(canvas, pts, fill, ink, width=12, shadow_fn=None, hi_fn=None):
    """Безопасно рисует замкнутую фигуру по кривым Безье с внутренними тенями, бликами и ровной обводкой."""
    if not pts or len(pts) < 3:
        return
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
    od.line(pts + [pts[0]], fill=ink, width=max(1, int(width)))


def draw_avatar_10(S: int) -> Image.Image:
    """Художественная 4x SSAA отрисовка сурового чиби-металлиста с SG (S = 2048 -> 512)."""
    k = S / 1024.0
    cx, cy = S * 0.5, S * 0.5
    bx = cx - 18 * k

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    INK = (26, 26, 30, 255)
    W_OUT = max(4, int(13 * k))
    W_MID = max(3, int(9 * k))
    W_THIN = max(2, int(5 * k))

    SKIN = (242, 206, 180, 255)
    SKIN_SH = (214, 172, 146, 255)

    HAIR_BLACK = (28, 30, 34, 255)
    HAIR_GRAY = (54, 58, 64, 255)
    HAIR_STREAK = (146, 142, 118, 255)

    BEARD_DARK = (62, 48, 42, 255)
    BEARD_MID = (92, 74, 64, 255)
    EYE_RED = (186, 48, 44, 255)

    JACKET = (34, 36, 42, 255)
    JACKET_HI = (78, 82, 92, 255)
    JEANS = (48, 64, 82, 255)
    JEANS_SH = (32, 44, 58, 255)
    JEANS_HI = (78, 102, 128, 255)

    BOOT_GRAY = (118, 122, 130, 255)
    BOOT_DARK = (38, 40, 46, 255)

    SG_SILVER = (178, 184, 194, 255)
    SG_HI = (214, 220, 230, 255)
    SG_DARK = (128, 134, 144, 255)

    # 1. Мягкая тень под ногами
    sh_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh_layer).ellipse(
        [bx - 210 * k, cy + 404 * k, bx + 240 * k, cy + 448 * k],
        fill=(0, 0, 0, 75),
    )
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(max(1, int(12 * k))))
    canvas.alpha_composite(sh_layer)
    d = ImageDraw.Draw(canvas)

    # 2. Длинные задние пряди чёрных волос за спиной и плечами
    back_hair = _smooth_poly([
        _quad_bezier((bx - 168 * k, cy - 86 * k), (bx - 246 * k, cy + 28 * k), (bx - 236 * k, cy + 156 * k)),
        _quad_bezier((bx - 236 * k, cy + 156 * k), (bx - 196 * k, cy + 138 * k), (bx - 182 * k, cy + 118 * k)),
        _quad_bezier((bx - 182 * k, cy + 118 * k), (bx - 186 * k, cy + 188 * k), (bx - 144 * k, cy + 228 * k)),
        [(bx + 116 * k, cy + 228 * k)],
        _quad_bezier((bx + 116 * k, cy + 228 * k), (bx + 148 * k, cy + 278 * k), (bx + 174 * k, cy + 312 * k)),
        _quad_bezier((bx + 174 * k, cy + 312 * k), (bx + 166 * k, cy + 258 * k), (bx + 158 * k, cy + 232 * k)),
        _quad_bezier((bx + 158 * k, cy + 232 * k), (bx + 216 * k, cy + 244 * k), (bx + 244 * k, cy + 224 * k)),
        _quad_bezier((bx + 244 * k, cy + 224 * k), (bx + 206 * k, cy + 178 * k), (bx + 184 * k, cy + 146 * k)),
        _quad_bezier((bx + 184 * k, cy + 146 * k), (bx + 216 * k, cy + 48 * k), (bx + 168 * k, cy - 86 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        back_hair,
        fill=HAIR_BLACK,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: ld.line([(bx - 216 * k, cy - 20 * k), (bx - 206 * k, cy + 128 * k)], fill=HAIR_GRAY, width=W_MID),
    )

    # 3. Непрерывные ноги в тёмно-синих джинсах (плавные S-кривые без разрыва) и массивные ботинки
    legs_pts = _smooth_poly([
        [(bx - 114 * k, cy + 224 * k), (bx + 114 * k, cy + 224 * k)],
        _quad_bezier((bx + 114 * k, cy + 224 * k), (bx + 142 * k, cy + 288 * k), (bx + 154 * k, cy + 356 * k)),
        [(bx + 76 * k, cy + 356 * k)],
        _quad_bezier((bx + 76 * k, cy + 356 * k), (bx + 36 * k, cy + 292 * k), (bx, cy + 272 * k)),
        _quad_bezier((bx, cy + 272 * k), (bx - 36 * k, cy + 292 * k), (bx - 76 * k, cy + 356 * k)),
        [(bx - 154 * k, cy + 356 * k)],
        _quad_bezier((bx - 154 * k, cy + 356 * k), (bx - 142 * k, cy + 288 * k), (bx - 114 * k, cy + 224 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        legs_pts,
        fill=JEANS,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.rectangle([bx - 145 * k, cy + 224 * k, bx + 145 * k, cy + 266 * k], fill=JEANS_SH),
    )

    # Светлый блик вдоль внешних швов джинсов для чёткого непрерывного контура ног
    d = ImageDraw.Draw(canvas)
    d.line(
        _quad_bezier((bx - 110 * k, cy + 246 * k), (bx - 128 * k, cy + 288 * k), (bx - 138 * k, cy + 324 * k)),
        fill=JEANS_HI,
        width=W_THIN,
    )
    d.line(
        _quad_bezier((bx + 110 * k, cy + 246 * k), (bx + 128 * k, cy + 288 * k), (bx + 138 * k, cy + 324 * k)),
        fill=JEANS_HI,
        width=W_THIN,
    )

    # Левый массивный ботинок (смотрит влево)
    l_boot = _smooth_poly([
        [(bx - 154 * k, cy + 324 * k)],
        _quad_bezier((bx - 154 * k, cy + 324 * k), (bx - 196 * k, cy + 362 * k), (bx - 206 * k, cy + 408 * k)),
        _quad_bezier((bx - 206 * k, cy + 408 * k), (bx - 134 * k, cy + 428 * k), (bx - 64 * k, cy + 410 * k)),
        [(bx - 68 * k, cy + 324 * k)],
    ])
    _draw_outlined_shape(
        canvas,
        l_boot,
        fill=BOOT_GRAY,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: (
            ld.rectangle([bx - 165 * k, cy + 320 * k, bx - 60 * k, cy + 352 * k], fill=BOOT_DARK),
            ld.rectangle([bx - 215 * k, cy + 394 * k, bx - 55 * k, cy + 432 * k], fill=BOOT_DARK),
        ),
    )

    # Правый массивный ботинок (смотрит вправо)
    r_boot = _smooth_poly([
        [(bx + 68 * k, cy + 324 * k)],
        [(bx + 64 * k, cy + 410 * k)],
        _quad_bezier((bx + 64 * k, cy + 410 * k), (bx + 138 * k, cy + 428 * k), (bx + 212 * k, cy + 408 * k)),
        _quad_bezier((bx + 212 * k, cy + 408 * k), (bx + 202 * k, cy + 362 * k), (bx + 154 * k, cy + 324 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        r_boot,
        fill=BOOT_GRAY,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: (
            ld.rectangle([bx + 60 * k, cy + 320 * k, bx + 165 * k, cy + 352 * k], fill=BOOT_DARK),
            ld.rectangle([bx + 55 * k, cy + 394 * k, bx + 215 * k, cy + 432 * k], fill=BOOT_DARK),
        ),
    )
    d = ImageDraw.Draw(canvas)
    for ly in (cy + 360 * k, cy + 374 * k, cy + 388 * k):
        d.line([(bx - 164 * k, ly - 3 * k), (bx - 118 * k, ly + 4 * k)], fill=INK, width=W_THIN)
        d.line([(bx + 118 * k, ly + 4 * k), (bx + 164 * k, ly - 3 * k)], fill=INK, width=W_THIN)

    # 4. Торс: чёрная кожаная куртка поверх тёмной футболки
    torso_pts = _smooth_poly([
        [(bx - 114 * k, cy + 38 * k), (bx + 114 * k, cy + 38 * k)],
        _quad_bezier((bx + 114 * k, cy + 38 * k), (bx + 128 * k, cy + 136 * k), (bx + 116 * k, cy + 228 * k)),
        [(bx - 116 * k, cy + 228 * k)],
        _quad_bezier((bx - 116 * k, cy + 228 * k), (bx - 128 * k, cy + 136 * k), (bx - 114 * k, cy + 38 * k)),
    ])
    _draw_outlined_shape(canvas, torso_pts, fill=JACKET, ink=INK, width=W_OUT)
    d = ImageDraw.Draw(canvas)
    d.line([(bx - 88 * k, cy + 48 * k), (bx - 32 * k, cy + 88 * k), (bx - 56 * k, cy + 126 * k)], fill=JACKET_HI, width=W_THIN)
    d.line([(bx + 88 * k, cy + 48 * k), (bx + 32 * k, cy + 88 * k), (bx + 56 * k, cy + 126 * k)], fill=JACKET_HI, width=W_THIN)
    d.ellipse([bx - 84 * k, cy + 62 * k, bx - 68 * k, cy + 78 * k], fill=(185, 192, 204, 255), outline=INK, width=max(2, int(3 * k)))

    # 5. Уши, крупная чиби-голова с суровой мимикой, красными кругами под глазами и окладистой бородой
    for ex_ear, s_dir in [(bx - 188 * k, -1), (bx + 188 * k, 1)]:
        d.ellipse([ex_ear - 32 * k, cy - 154 * k, ex_ear + 32 * k, cy - 72 * k], fill=SKIN, outline=INK, width=W_OUT)
        d.ellipse([ex_ear - 14 * k + s_dir * 4 * k, cy - 132 * k, ex_ear + 14 * k + s_dir * 4 * k, cy - 92 * k], fill=SKIN_SH)

    head_pts = _smooth_poly([
        _cubic_bezier((bx - 176 * k, cy - 186 * k), (bx - 188 * k, cy - 58 * k), (bx - 118 * k, cy + 16 * k), (bx, cy + 18 * k)),
        _cubic_bezier((bx, cy + 18 * k), (bx + 118 * k, cy + 16 * k), (bx + 188 * k, cy - 58 * k), (bx + 176 * k, cy - 186 * k)),
        _cubic_bezier((bx + 176 * k, cy - 186 * k), (bx + 158 * k, cy - 314 * k), (bx + 82 * k, cy - 342 * k), (bx, cy - 342 * k)),
        _cubic_bezier((bx, cy - 342 * k), (bx - 82 * k, cy - 342 * k), (bx - 158 * k, cy - 314 * k), (bx - 176 * k, cy - 186 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        head_pts,
        fill=SKIN,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.pieslice([bx - 178 * k, cy - 96 * k, bx + 178 * k, cy + 20 * k], start=6, end=174, fill=SKIN_SH),
    )

    beard_pts = _smooth_poly([
        [(bx - 166 * k, cy - 114 * k)],
        _quad_bezier((bx - 166 * k, cy - 114 * k), (bx - 174 * k, cy - 36 * k), (bx - 118 * k, cy + 2 * k)),
        _quad_bezier((bx - 118 * k, cy + 2 * k), (bx - 48 * k, cy + 32 * k), (bx, cy + 28 * k)),
        _quad_bezier((bx, cy + 28 * k), (bx + 48 * k, cy + 32 * k), (bx + 118 * k, cy + 2 * k)),
        _quad_bezier((bx + 118 * k, cy + 2 * k), (bx + 174 * k, cy - 36 * k), (bx + 166 * k, cy - 114 * k)),
        _quad_bezier((bx + 166 * k, cy - 114 * k), (bx + 136 * k, cy - 64 * k), (bx + 96 * k, cy - 66 * k)),
        _quad_bezier((bx + 96 * k, cy - 66 * k), (bx + 52 * k, cy - 96 * k), (bx, cy - 96 * k)),
        _quad_bezier((bx, cy - 96 * k), (bx - 52 * k, cy - 96 * k), (bx - 96 * k, cy - 66 * k)),
        _quad_bezier((bx - 96 * k, cy - 66 * k), (bx - 136 * k, cy - 64 * k), (bx - 166 * k, cy - 114 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        beard_pts,
        fill=BEARD_DARK,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: [
            ld.line([(bx + sx_b, cy - 62 * k), (bx + sx_b * 1.05, cy + 12 * k)], fill=BEARD_MID, width=max(2, int(4 * k)))
            for sx_b in (-124 * k, -96 * k, -68 * k, 68 * k, 96 * k, 124 * k)
        ],
    )
    d = ImageDraw.Draw(canvas)

    mouth_skin = _smooth_poly([
        _quad_bezier((bx - 52 * k, cy - 62 * k), (bx, cy - 72 * k), (bx + 52 * k, cy - 62 * k)),
        _quad_bezier((bx + 52 * k, cy - 62 * k), (bx + 46 * k, cy - 12 * k), (bx, cy - 14 * k)),
        _quad_bezier((bx, cy - 14 * k), (bx - 46 * k, cy - 12 * k), (bx - 52 * k, cy - 62 * k)),
    ])
    d.polygon(mouth_skin, fill=SKIN, outline=INK)
    d.line(_quad_bezier((bx - 32 * k, cy - 48 * k), (bx, cy - 54 * k), (bx + 32 * k, cy - 48 * k), steps=16), fill=INK, width=W_THIN)
    d.polygon(
        [(bx - 24 * k, cy - 14 * k), (bx - 14 * k, cy - 34 * k), (bx, cy - 22 * k), (bx + 14 * k, cy - 34 * k), (bx + 24 * k, cy - 14 * k)],
        fill=BEARD_DARK,
        outline=INK,
    )

    # 6. Суровые нахмуренные брови, складки на переносице, тёмные глаза с красными кругами и нос
    d.line(_quad_bezier((bx - 46 * k, cy - 216 * k), (bx, cy - 196 * k), (bx + 46 * k, cy - 216 * k), steps=16), fill=INK, width=W_THIN)
    d.line(_quad_bezier((bx - 26 * k, cy - 192 * k), (bx, cy - 178 * k), (bx + 26 * k, cy - 192 * k), steps=16), fill=INK, width=max(2, int(4 * k)))

    for ex in (bx - 74 * k, bx + 74 * k):
        ey = cy - 134 * k
        d.pieslice([ex - 42 * k, ey - 24 * k, ex + 42 * k, ey + 44 * k], start=0, end=180, fill=EYE_RED)
        d.ellipse([ex - 36 * k, ey - 32 * k, ex + 36 * k, ey + 32 * k], fill=INK)

    l_brow = [(bx - 134 * k, cy - 186 * k), (bx - 24 * k, cy - 148 * k), (bx - 28 * k, cy - 128 * k), (bx - 138 * k, cy - 166 * k)]
    r_brow = [(bx + 134 * k, cy - 186 * k), (bx + 24 * k, cy - 148 * k), (bx + 28 * k, cy - 128 * k), (bx + 138 * k, cy - 166 * k)]
    d.polygon(l_brow, fill=HAIR_BLACK, outline=INK)
    d.polygon(r_brow, fill=HAIR_BLACK, outline=INK)
    d.arc([bx - 18 * k, cy - 122 * k, bx + 18 * k, cy - 96 * k], start=15, end=165, fill=INK, width=W_THIN)
    d.arc([bx - 36 * k, cy - 118 * k, bx - 14 * k, cy - 100 * k], start=45, end=210, fill=INK, width=max(2, int(4 * k)))
    d.arc([bx + 14 * k, cy - 118 * k, bx + 36 * k, cy - 100 * k], start=330, end=135, fill=INK, width=max(2, int(4 * k)))

    # 7. Длинные прямые чёрные волосы с пробором и пепельно-русыми прядями, обрамляющие лицо
    front_hair = _smooth_poly([
        [(bx - 12 * k, cy - 344 * k)],
        _quad_bezier((bx - 12 * k, cy - 344 * k), (bx - 108 * k, cy - 354 * k), (bx - 168 * k, cy - 282 * k)),
        _quad_bezier((bx - 168 * k, cy - 282 * k), (bx - 234 * k, cy - 236 * k), (bx - 274 * k, cy - 184 * k)),
        _quad_bezier((bx - 274 * k, cy - 184 * k), (bx - 236 * k, cy - 192 * k), (bx - 216 * k, cy - 194 * k)),
        _quad_bezier((bx - 216 * k, cy - 194 * k), (bx - 246 * k, cy - 146 * k), (bx - 256 * k, cy - 98 * k)),
        _quad_bezier((bx - 256 * k, cy - 98 * k), (bx - 224 * k, cy - 118 * k), (bx - 208 * k, cy - 128 * k)),
        _quad_bezier((bx - 208 * k, cy - 128 * k), (bx - 204 * k, cy - 38 * k), (bx - 174 * k, cy + 36 * k)),
        _quad_bezier((bx - 174 * k, cy + 36 * k), (bx - 146 * k, cy - 42 * k), (bx - 142 * k, cy - 134 * k)),
        _quad_bezier((bx - 142 * k, cy - 134 * k), (bx - 116 * k, cy - 228 * k), (bx - 12 * k, cy - 318 * k)),
        _quad_bezier((bx - 12 * k, cy - 318 * k), (bx + 104 * k, cy - 234 * k), (bx + 144 * k, cy - 126 * k)),
        _quad_bezier((bx + 144 * k, cy - 126 * k), (bx + 154 * k, cy - 38 * k), (bx + 178 * k, cy + 28 * k)),
        _quad_bezier((bx + 178 * k, cy + 28 * k), (bx + 206 * k, cy - 44 * k), (bx + 208 * k, cy - 132 * k)),
        _quad_bezier((bx + 208 * k, cy - 132 * k), (bx + 226 * k, cy - 118 * k), (bx + 258 * k, cy - 96 * k)),
        _quad_bezier((bx + 258 * k, cy - 96 * k), (bx + 244 * k, cy - 152 * k), (bx + 214 * k, cy - 196 * k)),
        _quad_bezier((bx + 214 * k, cy - 196 * k), (bx + 242 * k, cy - 192 * k), (bx + 276 * k, cy - 182 * k)),
        _quad_bezier((bx + 276 * k, cy - 182 * k), (bx + 228 * k, cy - 242 * k), (bx + 164 * k, cy - 288 * k)),
        _quad_bezier((bx + 164 * k, cy - 288 * k), (bx + 104 * k, cy - 356 * k), (bx - 12 * k, cy - 344 * k)),
    ])

    def _hair_streaks(ld):
        s1 = _smooth_poly([
            _quad_bezier((bx - 36 * k, cy - 332 * k), (bx - 118 * k, cy - 266 * k), (bx - 168 * k, cy - 164 * k)),
            _quad_bezier((bx - 168 * k, cy - 164 * k), (bx - 178 * k, cy - 74 * k), (bx - 172 * k, cy + 12 * k)),
            _quad_bezier((bx - 172 * k, cy + 12 * k), (bx - 156 * k, cy - 68 * k), (bx - 148 * k, cy - 156 * k)),
            _quad_bezier((bx - 148 * k, cy - 156 * k), (bx - 96 * k, cy - 248 * k), (bx - 22 * k, cy - 322 * k)),
        ])
        s2 = _smooth_poly([
            _quad_bezier((bx + 12 * k, cy - 334 * k), (bx + 104 * k, cy - 284 * k), (bx + 174 * k, cy - 216 * k)),
            _quad_bezier((bx + 174 * k, cy - 216 * k), (bx + 188 * k, cy - 134 * k), (bx + 182 * k, cy - 42 * k)),
            _quad_bezier((bx + 182 * k, cy - 42 * k), (bx + 168 * k, cy - 124 * k), (bx + 154 * k, cy - 198 * k)),
            _quad_bezier((bx + 154 * k, cy - 198 * k), (bx + 88 * k, cy - 268 * k), (bx + 4 * k, cy - 324 * k)),
        ])
        ld.polygon(s1, fill=HAIR_STREAK)
        ld.polygon(s2, fill=HAIR_STREAK)

    _draw_outlined_shape(
        canvas,
        front_hair,
        fill=HAIR_BLACK,
        ink=INK,
        width=W_OUT,
        hi_fn=_hair_streaks,
    )

    # 8. Серебристо-серая электрогитара Gibson SG
    # Приподнята и сдвинута правее, чтобы не перекрывать колено и левую ногу
    g_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gx, gy = bx + 28 * k, cy + 148 * k
    sg_pts = _smooth_poly([
        _cubic_bezier((gx - 92 * k, gy - 108 * k), (gx - 216 * k, gy - 112 * k), (gx - 216 * k, gy + 112 * k), (gx - 92 * k, gy + 108 * k)),
        _cubic_bezier((gx - 92 * k, gy + 108 * k), (gx + 14 * k, gy + 104 * k), (gx + 96 * k, gy + 116 * k), (gx + 136 * k, gy + 84 * k)),
        _cubic_bezier((gx + 136 * k, gy + 84 * k), (gx + 146 * k, gy + 64 * k), (gx + 112 * k, gy + 54 * k), (gx + 104 * k, gy + 28 * k)),
        [(gx + 104 * k, gy - 28 * k)],
        _cubic_bezier((gx + 104 * k, gy - 28 * k), (gx + 112 * k, gy - 54 * k), (gx + 146 * k, gy - 64 * k), (gx + 136 * k, gy - 84 * k)),
        _cubic_bezier((gx + 136 * k, gy - 84 * k), (gx + 96 * k, gy - 116 * k), (gx + 14 * k, gy - 104 * k), (gx - 92 * k, gy - 108 * k)),
    ])
    _draw_outlined_shape(
        g_layer,
        sg_pts,
        fill=SG_SILVER,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.ellipse([gx - 215 * k, gy + 26 * k, gx + 145 * k, gy + 135 * k], fill=SG_DARK),
        hi_fn=lambda ld: ld.ellipse([gx - 192 * k, gy - 102 * k, gx + 85 * k, gy - 24 * k], fill=SG_HI),
    )
    gd = ImageDraw.Draw(g_layer)
    pg_pts = [
        (gx - 38 * k, gy - 44 * k),
        (gx + 102 * k, gy - 26 * k),
        (gx + 102 * k, gy + 26 * k),
        (gx - 38 * k, gy + 44 * k),
    ]
    gd.polygon(pg_pts, fill=(36, 38, 44, 255), outline=INK)
    gd.rounded_rectangle([gx - 134 * k, gy - 36 * k, gx - 112 * k, gy + 36 * k], radius=int(4 * k), fill=(195, 202, 212, 255), outline=INK, width=max(2, int(3.5 * k)))
    gd.rounded_rectangle([gx - 98 * k, gy - 38 * k, gx - 78 * k, gy + 38 * k], radius=int(4 * k), fill=(210, 216, 226, 255), outline=INK, width=max(2, int(3.5 * k)))
    for px in (gx - 42 * k, gx + 28 * k):
        gd.rounded_rectangle([px - 14 * k, gy - 34 * k, px + 14 * k, gy + 34 * k], radius=int(4 * k), fill=(48, 52, 60, 255), outline=INK, width=max(2, int(4 * k)))
    for kx, ky in [(gx - 68 * k, gy + 58 * k), (gx - 34 * k, gy + 66 * k), (gx - 58 * k, gy + 84 * k), (gx - 22 * k, gy + 90 * k)]:
        gd.ellipse([kx - 8 * k, ky - 8 * k, kx + 8 * k, ky + 8 * k], fill=SG_DARK, outline=INK, width=max(2, int(3.5 * k)))
    gd.rectangle([gx + 102 * k, gy - 22 * k, gx + 382 * k, gy + 22 * k], fill=(42, 40, 44, 255), outline=INK, width=W_MID)
    for fx in range(int(gx + 136 * k), int(gx + 372 * k), max(1, int(36 * k))):
        gd.line([(fx, gy - 18 * k), (fx, gy + 18 * k)], fill=(215, 220, 228, 255), width=max(2, int(4 * k)))
    head_pts = [
        (gx + 380 * k, gy - 30 * k),
        (gx + 476 * k, gy - 34 * k),
        (gx + 482 * k, gy + 34 * k),
        (gx + 380 * k, gy + 30 * k),
    ]
    _draw_outlined_shape(g_layer, head_pts, fill=(92, 96, 104, 255), ink=INK, width=W_MID)
    gd = ImageDraw.Draw(g_layer)
    for tx in (gx + 402 * k, gx + 430 * k, gx + 458 * k):
        gd.ellipse([tx - 8 * k, gy - 46 * k, tx + 8 * k, gy - 30 * k], fill=(166, 156, 114, 255), outline=INK, width=max(2, int(3.5 * k)))
        gd.ellipse([tx - 8 * k, gy + 30 * k, tx + 8 * k, gy + 46 * k], fill=(166, 156, 114, 255), outline=INK, width=max(2, int(3.5 * k)))
    for sy in (-13 * k, -6.5 * k, 0, 6.5 * k, 13 * k):
        gd.line([(gx - 124 * k, gy + sy), (gx + 380 * k, gy + sy)], fill=(238, 242, 248, 225), width=max(2, int(3 * k)))
    g_rot = g_layer.rotate(32, resample=Image.Resampling.BICUBIC, center=(gx, gy))
    canvas.alpha_composite(g_rot)

    # 9. Руки в чёрных кожаных рукавах с серыми манжетами
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([bx - 168 * k, cy + 54 * k, bx - 104 * k, cy + 162 * k], radius=int(26 * k), fill=JACKET, outline=INK, width=W_OUT)
    d.rounded_rectangle([bx - 156 * k, cy + 136 * k, bx - 94 * k, cy + 166 * k], radius=int(10 * k), fill=JACKET_HI, outline=INK, width=W_THIN)
    d.ellipse([bx - 132 * k, cy + 152 * k, bx - 68 * k, cy + 206 * k], fill=SKIN, outline=INK, width=W_OUT)
    d.rounded_rectangle([bx + 122 * k, cy + 52 * k, bx + 206 * k, cy + 108 * k], radius=int(24 * k), fill=JACKET, outline=INK, width=W_OUT)
    d.ellipse([bx + 178 * k, cy + 28 * k, bx + 242 * k, cy + 88 * k], fill=SKIN, outline=INK, width=W_OUT)
    return canvas


def build_avatar(out_size: int = 512, ss: int = 4) -> Image.Image:
    """Рендерит аватар в высоком разрешении (2048x2048 -> 512x512)."""
    img = draw_avatar_10(out_size * ss)
    return img.resize((out_size, out_size), Image.Resampling.LANCZOS)