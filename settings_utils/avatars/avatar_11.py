"""Аватар 11: чиби-басистка с длинными тёмно-каштановыми волосами, синими глазами, в черно-белом костюме с лаймовыми полосками и с янтарной бас-гитарой (HD 512x512)."""

from PIL import Image, ImageDraw, ImageFilter

AVATAR_KEY = "studio_avatar_11"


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


def _draw_outlined_shape(canvas, pts, fill, ink, width=11, shadow_fn=None, hi_fn=None):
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


def draw_avatar_11(S: int) -> Image.Image:
    """Художественная 4x SSAA отрисовка чиби-басистки (S = 2048 -> 512)."""
    k = S / 1024.0
    cx, cy = S * 0.5, S * 0.5
    bx = cx - 8 * k

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    INK = (34, 24, 24, 255)
    W_OUT = max(4, int(11 * k))
    W_MID = max(3, int(8 * k))
    W_THIN = max(2, int(5 * k))

    SKIN = (254, 222, 204, 255)
    SKIN_SH = (234, 186, 162, 255)
    CHEEK = (244, 152, 146, 130)

    HAIR_DARK = (46, 32, 28, 255)
    HAIR_MID = (68, 48, 42, 255)
    HAIR_HI = (104, 76, 66, 255)

    SUIT_WHITE = (246, 248, 252, 255)
    SUIT_GRAY = (62, 70, 82, 255)
    SUIT_DARK = (38, 42, 50, 255)
    LIME = (196, 232, 72, 255)
    GOLD_TRIM = (224, 168, 68, 255)

    BASS_AMBER = (212, 108, 34, 255)
    BASS_DARK = (146, 58, 16, 255)
    BASS_HI = (244, 158, 68, 255)

    # 1. Мягкая тень под ногами
    sh_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh_layer).ellipse(
        [bx - 175 * k, cy + 412 * k, bx + 195 * k, cy + 448 * k],
        fill=(0, 0, 0, 75),
    )
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(max(1, int(12 * k))))
    canvas.alpha_composite(sh_layer)
    d = ImageDraw.Draw(canvas)

    # 2. Длинные прямые тёмно-каштановые волосы за спиной (острые пряди до уровня талии)
    back_hair = _smooth_poly([
        _quad_bezier((bx - 168 * k, cy - 110 * k), (bx - 216 * k, cy + 28 * k), (bx - 196 * k, cy + 178 * k)),
        _quad_bezier((bx - 196 * k, cy + 178 * k), (bx - 164 * k, cy + 148 * k), (bx - 148 * k, cy + 118 * k)),
        _quad_bezier((bx - 148 * k, cy + 118 * k), (bx - 144 * k, cy + 196 * k), (bx - 112 * k, cy + 242 * k)),
        [(bx + 94 * k, cy + 242 * k)],
        _quad_bezier((bx + 94 * k, cy + 242 * k), (bx + 128 * k, cy + 286 * k), (bx + 152 * k, cy + 318 * k)),
        _quad_bezier((bx + 152 * k, cy + 318 * k), (bx + 148 * k, cy + 258 * k), (bx + 142 * k, cy + 218 * k)),
        _quad_bezier((bx + 142 * k, cy + 218 * k), (bx + 186 * k, cy + 256 * k), (bx + 214 * k, cy + 284 * k)),
        _quad_bezier((bx + 214 * k, cy + 284 * k), (bx + 206 * k, cy + 196 * k), (bx + 186 * k, cy + 132 * k)),
        _quad_bezier((bx + 186 * k, cy + 132 * k), (bx + 212 * k, cy + 24 * k), (bx + 168 * k, cy - 110 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        back_hair,
        fill=HAIR_DARK,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: ld.line([(bx + 166 * k, cy - 40 * k), (bx + 188 * k, cy + 220 * k)], fill=HAIR_MID, width=W_MID),
    )

    # 3. Развевающиеся фалды сценического жакета за спиной (тёмно-серые с белой подкладкой и лаймовым кантом)
    coat_tails = _smooth_poly([
        [(bx - 88 * k, cy + 186 * k)],
        _quad_bezier((bx - 88 * k, cy + 186 * k), (bx - 134 * k, cy + 258 * k), (bx - 156 * k, cy + 322 * k)),
        _quad_bezier((bx - 156 * k, cy + 322 * k), (bx - 96 * k, cy + 344 * k), (bx - 42 * k, cy + 332 * k)),
        [(bx + 42 * k, cy + 332 * k)],
        _quad_bezier((bx + 42 * k, cy + 332 * k), (bx + 106 * k, cy + 346 * k), (bx + 168 * k, cy + 322 * k)),
        _quad_bezier((bx + 168 * k, cy + 322 * k), (bx + 142 * k, cy + 256 * k), (bx + 94 * k, cy + 186 * k)),
    ])
    _draw_outlined_shape(canvas, coat_tails, fill=SUIT_GRAY, ink=INK, width=W_OUT)
    d = ImageDraw.Draw(canvas)
    # Белый и лаймовый кант по низу фалд
    d.line(_quad_bezier((bx - 154 * k, cy + 314 * k), (bx - 96 * k, cy + 336 * k), (bx - 44 * k, cy + 324 * k)), fill=SUIT_WHITE, width=W_MID)
    d.line(_quad_bezier((bx + 44 * k, cy + 324 * k), (bx + 106 * k, cy + 338 * k), (bx + 166 * k, cy + 314 * k)), fill=SUIT_WHITE, width=W_MID)

    # 4. Непрерывные ноги в белых сценических брюках с лаймовыми манжетами и чёрных туфельках
    legs_pts = _smooth_poly([
        [(bx - 92 * k, cy + 216 * k), (bx + 92 * k, cy + 216 * k)],
        _quad_bezier((bx + 92 * k, cy + 216 * k), (bx + 114 * k, cy + 288 * k), (bx + 122 * k, cy + 368 * k)),
        [(bx + 54 * k, cy + 368 * k)],
        _quad_bezier((bx + 54 * k, cy + 368 * k), (bx + 26 * k, cy + 302 * k), (bx, cy + 278 * k)),
        _quad_bezier((bx, cy + 278 * k), (bx - 26 * k, cy + 302 * k), (bx - 54 * k, cy + 368 * k)),
        [(bx - 122 * k, cy + 368 * k)],
        _quad_bezier((bx - 122 * k, cy + 368 * k), (bx - 114 * k, cy + 288 * k), (bx - 92 * k, cy + 216 * k)),
    ])
    _draw_outlined_shape(canvas, legs_pts, fill=SUIT_WHITE, ink=INK, width=W_OUT)
    d = ImageDraw.Draw(canvas)

    # Кармашек на правой штанине и лаймовые полоски на манжетах
    d.rounded_rectangle([bx + 52 * k, cy + 244 * k, bx + 98 * k, cy + 284 * k], radius=int(6 * k), fill=SUIT_WHITE, outline=INK, width=W_THIN)
    d.line([(bx + 52 * k, cy + 258 * k), (bx + 98 * k, cy + 258 * k)], fill=INK, width=W_THIN)

    d.rectangle([bx - 122 * k, cy + 346 * k, bx - 54 * k, cy + 368 * k], fill=LIME, outline=INK, width=W_MID)
    d.rectangle([bx + 54 * k, cy + 346 * k, bx + 122 * k, cy + 368 * k], fill=LIME, outline=INK, width=W_MID)

    # Чёрные аккуратные туфельки на каблуке
    l_shoe = _smooth_poly([
        [(bx - 120 * k, cy + 368 * k), (bx - 56 * k, cy + 368 * k)],
        [(bx - 54 * k, cy + 414 * k)],
        _quad_bezier((bx - 54 * k, cy + 414 * k), (bx - 102 * k, cy + 426 * k), (bx - 144 * k, cy + 412 * k)),
        _quad_bezier((bx - 144 * k, cy + 412 * k), (bx - 142 * k, cy + 384 * k), (bx - 120 * k, cy + 368 * k)),
    ])
    _draw_outlined_shape(canvas, l_shoe, fill=SUIT_DARK, ink=INK, width=W_OUT)

    r_shoe = _smooth_poly([
        [(bx + 56 * k, cy + 368 * k), (bx + 120 * k, cy + 368 * k)],
        _quad_bezier((bx + 120 * k, cy + 368 * k), (bx + 142 * k, cy + 384 * k), (bx + 144 * k, cy + 412 * k)),
        _quad_bezier((bx + 144 * k, cy + 412 * k), (bx + 102 * k, cy + 426 * k), (bx + 54 * k, cy + 414 * k)),
        [(bx + 56 * k, cy + 368 * k)],
    ])
    _draw_outlined_shape(canvas, r_shoe, fill=SUIT_DARK, ink=INK, width=W_OUT)

    # 5. Торс: черно-белый укороченный жакет с золотистым кантом и лаймовым воротником
    torso_pts = _smooth_poly([
        [(bx - 92 * k, cy + 44 * k), (bx + 92 * k, cy + 44 * k)],
        _quad_bezier((bx + 92 * k, cy + 44 * k), (bx + 104 * k, cy + 132 * k), (bx + 92 * k, cy + 218 * k)),
        [(bx - 92 * k, cy + 218 * k)],
        _quad_bezier((bx - 92 * k, cy + 218 * k), (bx - 104 * k, cy + 132 * k), (bx - 92 * k, cy + 44 * k)),
    ])
    _draw_outlined_shape(canvas, torso_pts, fill=SUIT_GRAY, ink=INK, width=W_OUT)
    d = ImageDraw.Draw(canvas)

    # Полоска открытой кожи на талии и белый ремень
    d.rectangle([bx - 84 * k, cy + 186 * k, bx + 84 * k, cy + 206 * k], fill=SKIN, outline=INK, width=W_THIN)
    d.rectangle([bx - 92 * k, cy + 202 * k, bx + 92 * k, cy + 220 * k], fill=SUIT_WHITE, outline=INK, width=W_MID)

    # Белые передние вставки жакета с золотистыми рамками и лаймовым воротником
    d.polygon([(bx - 76 * k, cy + 54 * k), (bx - 10 * k, cy + 68 * k), (bx - 14 * k, cy + 168 * k), (bx - 76 * k, cy + 168 * k)], fill=SUIT_WHITE, outline=INK)
    d.polygon([(bx + 10 * k, cy + 68 * k), (bx + 76 * k, cy + 54 * k), (bx + 76 * k, cy + 168 * k), (bx + 14 * k, cy + 168 * k)], fill=SUIT_WHITE, outline=INK)
    d.rectangle([bx - 62 * k, cy + 88 * k, bx - 26 * k, cy + 144 * k], outline=GOLD_TRIM, width=W_THIN)
    d.rectangle([bx + 26 * k, cy + 88 * k, bx + 62 * k, cy + 144 * k], outline=GOLD_TRIM, width=W_THIN)

    # Воротник с лаймовой окантовкой
    d.polygon([(bx - 66 * k, cy + 38 * k), (bx - 24 * k, cy + 44 * k), (bx - 42 * k, cy + 78 * k), (bx - 82 * k, cy + 62 * k)], fill=SUIT_WHITE, outline=INK)
    d.polygon([(bx + 24 * k, cy + 44 * k), (bx + 66 * k, cy + 38 * k), (bx + 82 * k, cy + 62 * k), (bx + 42 * k, cy + 78 * k)], fill=SUIT_WHITE, outline=INK)
    d.line([(bx - 78 * k, cy + 62 * k), (bx - 42 * k, cy + 76 * k)], fill=LIME, width=W_THIN)
    d.line([(bx + 42 * k, cy + 76 * k), (bx + 78 * k, cy + 62 * k)], fill=LIME, width=W_THIN)

    # 6. Шея, голова, грустно-задумчивые бровки и большие сине-фиолетовые глаза
    d.rounded_rectangle([bx - 24 * k, cy - 8 * k, bx + 24 * k, cy + 52 * k], radius=int(12 * k), fill=SKIN, outline=INK, width=W_OUT)
    d.pieslice([bx - 28 * k, cy + 2 * k, bx + 28 * k, cy + 38 * k], start=0, end=180, fill=SKIN_SH)
    # Ушко справа (видно из-за пряди)
    d.ellipse([bx + 158 * k, cy - 92 * k, bx + 206 * k, cy - 28 * k], fill=SKIN, outline=INK, width=W_OUT)

    head_pts = _smooth_poly([
        _cubic_bezier((bx - 174 * k, cy - 162 * k), (bx - 186 * k, cy - 36 * k), (bx - 114 * k, cy + 24 * k), (bx, cy + 26 * k)),
        _cubic_bezier((bx, cy + 26 * k), (bx + 114 * k, cy + 24 * k), (bx + 186 * k, cy - 36 * k), (bx + 174 * k, cy - 162 * k)),
        _cubic_bezier((bx + 174 * k, cy - 162 * k), (bx + 156 * k, cy - 296 * k), (bx + 80 * k, cy - 328 * k), (bx, cy - 328 * k)),
        _cubic_bezier((bx, cy - 328 * k), (bx - 80 * k, cy - 328 * k), (bx - 156 * k, cy - 296 * k), (bx - 174 * k, cy - 162 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        head_pts,
        fill=SKIN,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: (
            ld.pieslice([bx - 176 * k, cy - 78 * k, bx + 176 * k, cy + 28 * k], start=6, end=174, fill=SKIN_SH),
            ld.ellipse([bx - 164 * k, cy - 200 * k, bx + 164 * k, cy + 10 * k], fill=SKIN),
        ),
        hi_fn=lambda ld: (
            ld.ellipse([bx - 138 * k, cy - 58 * k, bx - 84 * k, cy - 28 * k], fill=CHEEK),
            ld.ellipse([bx + 84 * k, cy - 58 * k, bx + 138 * k, cy - 28 * k], fill=CHEEK),
        ),
    )
    d = ImageDraw.Draw(canvas)

    # Слегка приподнятые у переносицы тонкие бровки
    d.line(_quad_bezier((bx - 122 * k, cy - 148 * k), (bx - 76 * k, cy - 154 * k), (bx - 34 * k, cy - 172 * k), steps=18), fill=HAIR_DARK, width=W_THIN)
    d.line(_quad_bezier((bx + 122 * k, cy - 148 * k), (bx + 76 * k, cy - 154 * k), (bx + 34 * k, cy - 172 * k), steps=18), fill=HAIR_DARK, width=W_THIN)

    # Большие сине-фиолетовые глаза с густыми тёмными ресницами
    for ex, s_dir in [(bx - 82 * k, -1), (bx + 82 * k, 1)]:
        ey = cy - 98 * k
        rx_w, ry_h = 44 * k, 40 * k
        d.ellipse([ex - rx_w, ey - ry_h, ex + rx_w, ey + ry_h], fill=(252, 254, 255, 255), outline=INK, width=W_MID)
        # Толстая верхняя линия ресниц
        d.arc([ex - rx_w - 4 * k, ey - ry_h - 4 * k, ex + rx_w + 4 * k, ey + ry_h * 0.65], start=185, end=355, fill=INK, width=int(18 * k))
        d.line([(ex + s_dir * 40 * k, ey - 14 * k), (ex + s_dir * 54 * k, ey - 24 * k)], fill=INK, width=W_MID)
        # Сине-фиолетовая радужка
        ir = 30 * k
        d.ellipse([ex - ir, ey - ir + 2 * k, ex + ir, ey + ir + 2 * k], fill=(64, 74, 148, 255))
        d.pieslice([ex - ir * 0.85, ey - ir * 0.2, ex + ir * 0.85, ey + ir * 0.95], start=10, end=170, fill=(116, 134, 218, 255))
        d.ellipse([ex - 13 * k, ey - 11 * k, ex + 13 * k, ey + 15 * k], fill=(32, 36, 78, 255))
        # Блики в глазах
        d.ellipse([ex - 20 * k, ey - 18 * k, ex - 4 * k, ey - 2 * k], fill=(255, 255, 255, 255))
        d.ellipse([ex + 7 * k, ey + 9 * k, ex + 16 * k, ey + 18 * k], fill=(255, 255, 255, 240))

    # Аккуратный маленький ротик и носик
    d.ellipse([bx - 3 * k, cy - 56 * k, bx + 3 * k, cy - 50 * k], fill=SKIN_SH)
    d.line(_quad_bezier((bx - 16 * k, cy - 28 * k), (bx, cy - 33 * k), (bx + 16 * k, cy - 28 * k), steps=14), fill=INK, width=W_THIN)

    # 7. Длинные прямые тёмно-каштановые волосы с центральным пробором и боковыми прядями до груди
    front_hair = _smooth_poly([
        [(bx - 18 * k, cy - 344 * k)],
        _cubic_bezier((bx - 18 * k, cy - 344 * k), (bx - 144 * k, cy - 352 * k), (bx - 216 * k, cy - 242 * k), (bx - 206 * k, cy - 92 * k)),
        _quad_bezier((bx - 206 * k, cy - 92 * k), (bx - 186 * k, cy + 36 * k), (bx - 114 * k, cy + 134 * k)),
        _quad_bezier((bx - 114 * k, cy + 134 * k), (bx - 138 * k, cy + 34 * k), (bx - 146 * k, cy - 86 * k)),
        _quad_bezier((bx - 146 * k, cy - 86 * k), (bx - 144 * k, cy - 188 * k), (bx - 92 * k, cy - 228 * k)),
        _quad_bezier((bx - 92 * k, cy - 228 * k), (bx - 42 * k, cy - 246 * k), (bx - 14 * k, cy - 232 * k)),
        _quad_bezier((bx - 14 * k, cy - 232 * k), (bx + 42 * k, cy - 248 * k), (bx + 98 * k, cy - 222 * k)),
        _quad_bezier((bx + 98 * k, cy - 222 * k), (bx + 148 * k, cy - 176 * k), (bx + 154 * k, cy - 72 * k)),
        _quad_bezier((bx + 154 * k, cy - 72 * k), (bx + 156 * k, cy + 38 * k), (bx + 128 * k, cy + 132 * k)),
        _quad_bezier((bx + 128 * k, cy + 132 * k), (bx + 194 * k, cy + 36 * k), (bx + 208 * k, cy - 96 * k)),
        _cubic_bezier((bx + 208 * k, cy - 96 * k), (bx + 216 * k, cy - 244 * k), (bx + 142 * k, cy - 352 * k), (bx - 18 * k, cy - 344 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        front_hair,
        fill=HAIR_MID,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: (
            ld.line([(bx - 156 * k, cy - 236 * k), (bx - 178 * k, cy - 84 * k)], fill=HAIR_HI, width=W_MID),
            ld.line([(bx + 156 * k, cy - 236 * k), (bx + 178 * k, cy - 84 * k)], fill=HAIR_HI, width=W_MID),
        ),
    )
    d = ImageDraw.Draw(canvas)

    # Линия пробора на макушке
    d.line([(bx - 18 * k, cy - 342 * k), (bx - 8 * k, cy - 296 * k), (bx - 14 * k, cy - 232 * k)], fill=INK, width=W_THIN)

    # 8. Янтарно-рыжая 4-струнная бас-гитара
    g_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gx, gy = bx + 18 * k, cy + 146 * k
    bass_pts = _smooth_poly([
        _cubic_bezier((gx - 98 * k, gy - 116 * k), (gx - 232 * k, gy - 122 * k), (gx - 232 * k, gy + 122 * k), (gx - 98 * k, gy + 116 * k)),
        _cubic_bezier((gx - 98 * k, gy + 116 * k), (gx + 14 * k, gy + 112 * k), (gx + 92 * k, gy + 124 * k), (gx + 132 * k, gy + 92 * k)),
        _cubic_bezier((gx + 132 * k, gy + 92 * k), (gx + 144 * k, gy + 72 * k), (gx + 114 * k, gy + 56 * k), (gx + 108 * k, gy + 28 * k)),
        [(gx + 108 * k, gy - 28 * k)],
        _cubic_bezier((gx + 108 * k, gy - 28 * k), (gx + 118 * k, gy - 72 * k), (gx + 184 * k, gy - 92 * k), (gx + 168 * k, gy - 114 * k)),
        _cubic_bezier((gx + 168 * k, gy - 114 * k), (gx + 144 * k, gy - 134 * k), (gx + 26 * k, gy - 108 * k), (gx - 98 * k, gy - 116 * k)),
    ])
    _draw_outlined_shape(
        g_layer,
        bass_pts,
        fill=BASS_AMBER,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.ellipse([gx - 226 * k, gy + 24 * k, gx + 144 * k, gy + 145 * k], fill=BASS_DARK),
        hi_fn=lambda ld: ld.ellipse([gx - 202 * k, gy - 110 * k, gx + 75 * k, gy - 28 * k], fill=BASS_HI),
    )
    gd = ImageDraw.Draw(g_layer)

    # Массивный хромированный бас-бридж, 2 чёрных звукоснимателя и 4 ручки
    gd.rounded_rectangle([gx - 146 * k, gy - 44 * k, gx - 106 * k, gy + 44 * k], radius=int(6 * k), fill=(214, 220, 230, 255), outline=INK, width=W_THIN)
    for px in (gx - 56 * k, gx + 18 * k):
        gd.rounded_rectangle([px - 14 * k, gy - 38 * k, px + 14 * k, gy + 38 * k], radius=int(4 * k), fill=(36, 38, 44, 255), outline=INK, width=max(2, int(4 * k)))
    for kx, ky in [(gx - 126 * k, gy + 74 * k), (gx - 94 * k, gy + 82 * k), (gx - 62 * k, gy + 86 * k), (gx - 30 * k, gy + 86 * k)]:
        gd.ellipse([kx - 9 * k, ky - 9 * k, kx + 9 * k, ky + 9 * k], fill=(38, 40, 46, 255), outline=INK, width=max(2, int(3.5 * k)))

    # Длинный басовый гриф с перламутровыми маркерами и 4 толстые струны
    gd.rectangle([gx + 106 * k, gy - 20 * k, gx + 404 * k, gy + 20 * k], fill=(86, 54, 42, 255), outline=INK, width=W_MID)
    for fx in range(int(gx + 140 * k), int(gx + 394 * k), max(1, int(38 * k))):
        gd.line([(fx, gy - 16 * k), (fx, gy + 16 * k)], fill=(228, 232, 238, 255), width=max(2, int(4 * k)))
    for mx in (gx + 196 * k, gx + 272 * k, gx + 348 * k):
        gd.rectangle([mx - 8 * k, gy - 10 * k, mx + 8 * k, gy + 10 * k], fill=(244, 246, 250, 220))

    # Голова грифа бас-гитары с 4 золотыми колками
    head_pts = _smooth_poly([
        [(gx + 402 * k, gy - 28 * k)],
        _quad_bezier((gx + 402 * k, gy - 28 * k), (gx + 454 * k, gy - 38 * k), (gx + 494 * k, gy - 20 * k)),
        [(gx + 494 * k, gy + 20 * k)],
        _quad_bezier((gx + 494 * k, gy + 20 * k), (gx + 454 * k, gy + 38 * k), (gx + 402 * k, gy + 28 * k)),
    ])
    _draw_outlined_shape(g_layer, head_pts, fill=BASS_DARK, ink=INK, width=W_MID)
    gd = ImageDraw.Draw(g_layer)

    for tx in (gx + 424 * k, gx + 462 * k):
        gd.ellipse([tx - 9 * k, gy - 46 * k, tx + 9 * k, gy - 30 * k], fill=GOLD_TRIM, outline=INK, width=max(2, int(3.5 * k)))
        gd.ellipse([tx - 9 * k, gy + 30 * k, tx + 9 * k, gy + 46 * k], fill=GOLD_TRIM, outline=INK, width=max(2, int(3.5 * k)))
    for sy in (-12 * k, -4 * k, 4 * k, 12 * k):
        gd.line([(gx - 124 * k, gy + sy), (gx + 402 * k, gy + sy)], fill=(238, 242, 248, 235), width=max(2, int(3.5 * k)))

    g_rot = g_layer.rotate(18, resample=Image.Resampling.BICUBIC, center=(gx, gy))
    canvas.alpha_composite(g_rot)

    # 9. Руки в коротких рукавах с лаймовыми полосками и чёрных митенках
    d = ImageDraw.Draw(canvas)
    # Правая рука у звукоснимателей
    d.rounded_rectangle([bx - 152 * k, cy + 52 * k, bx - 96 * k, cy + 104 * k], radius=int(20 * k), fill=SUIT_GRAY, outline=INK, width=W_OUT)
    d.line([(bx - 148 * k, cy + 92 * k), (bx - 98 * k, cy + 92 * k)], fill=LIME, width=W_THIN)
    d.rounded_rectangle([bx - 144 * k, cy + 98 * k, bx - 96 * k, cy + 156 * k], radius=int(18 * k), fill=SKIN, outline=INK, width=W_MID)
    d.ellipse([bx - 134 * k, cy + 142 * k, bx - 74 * k, cy + 194 * k], fill=SUIT_DARK, outline=INK, width=W_MID)
    # Левая рука держит гриф
    d.rounded_rectangle([bx + 98 * k, cy + 48 * k, bx + 158 * k, cy + 96 * k], radius=int(20 * k), fill=SUIT_GRAY, outline=INK, width=W_OUT)
    d.line([(bx + 102 * k, cy + 84 * k), (bx + 154 * k, cy + 84 * k)], fill=LIME, width=W_THIN)
    d.ellipse([bx + 144 * k, cy + 48 * k, bx + 204 * k, cy + 102 * k], fill=SUIT_DARK, outline=INK, width=W_MID)
    return canvas


def build_avatar(out_size: int = 512, ss: int = 4) -> Image.Image:
    """Рендерит аватар в высоком разрешении (2048x2048 -> 512x512)."""
    img = draw_avatar_11(out_size * ss)
    return img.resize((out_size, out_size), Image.Resampling.LANCZOS)