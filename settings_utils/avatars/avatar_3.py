"""Аватар 3: чиби-гитарист в бирюзовой шапке с очками, сине-белом бомбере, джинсовых шортах и с оранжевой гитарой (HD 512x512)."""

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
    """Безопасно рисует замкнутую фигуру без повреждения кучи Pillow."""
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


def draw_avatar_3(S: int) -> Image.Image:
    """Художественная 4x SSAA отрисовка чиби-парня в бирюзовой шапке с очками и оранжевой гитарой."""
    k = S / 1024.0
    cx, cy = S * 0.5, S * 0.5
    bx = cx - 10 * k

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    INK = (34, 24, 22, 255)
    W_OUT = max(4, int(11 * k))
    W_MID = max(3, int(8 * k))
    W_THIN = max(2, int(5 * k))

    SKIN = (254, 216, 194, 255)
    SKIN_SH = (232, 176, 150, 255)
    CHEEK = (244, 134, 122, 180)

    HAIR_MAIN = (114, 72, 54, 255)
    HAIR_DARK = (76, 46, 34, 255)
    HAIR_HI = (164, 114, 88, 255)

    BEANIE = (96, 182, 188, 255)
    BEANIE_RIB = (66, 142, 150, 255)
    BEANIE_HI = (156, 224, 228, 255)

    GOGGLE_FRAME = (158, 168, 178, 255)
    GOGGLE_LENS = (44, 48, 58, 255)

    JACKET_BLUE = (48, 92, 128, 255)
    JACKET_DARK = (32, 62, 88, 255)
    SLEEVE_WHITE = (244, 242, 236, 255)
    RIB_ORANGE = (226, 122, 58, 255)

    SHORTS_BLUE = (58, 94, 122, 255)
    SHORTS_CUFF = (82, 122, 152, 255)

    GUITAR_ORG = (232, 132, 46, 255)
    GUITAR_DARK = (176, 86, 24, 255)
    GUITAR_HI = (252, 182, 92, 255)

    # 1. Мягкая тень под ногами
    sh_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh_layer).ellipse(
        [bx - 185 * k, cy + 412 * k, bx + 205 * k, cy + 450 * k],
        fill=(0, 0, 0, 75),
    )
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(max(1, int(12 * k))))
    canvas.alpha_composite(sh_layer)
    d = ImageDraw.Draw(canvas)

    # 2. Задние прядки каштановых волос за шеей и ушами
    back_hair = _smooth_poly([
        _quad_bezier((bx - 176 * k, cy - 110 * k), (bx - 216 * k, cy - 36 * k), (bx - 188 * k, cy + 16 * k)),
        _quad_bezier((bx - 188 * k, cy + 16 * k), (bx - 158 * k, cy - 6 * k), (bx - 146 * k, cy - 22 * k)),
        _quad_bezier((bx - 146 * k, cy - 22 * k), (bx - 158 * k, cy + 28 * k), (bx - 132 * k, cy + 52 * k)),
        _quad_bezier((bx - 132 * k, cy + 52 * k), (bx - 102 * k, cy + 24 * k), (bx - 88 * k, cy + 12 * k)),
        [(bx + 88 * k, cy + 12 * k)],
        _quad_bezier((bx + 88 * k, cy + 12 * k), (bx + 102 * k, cy + 24 * k), (bx + 132 * k, cy + 52 * k)),
        _quad_bezier((bx + 132 * k, cy + 52 * k), (bx + 158 * k, cy + 28 * k), (bx + 146 * k, cy - 22 * k)),
        _quad_bezier((bx + 146 * k, cy - 22 * k), (bx + 158 * k, cy - 6 * k), (bx + 188 * k, cy + 16 * k)),
        _quad_bezier((bx + 188 * k, cy + 16 * k), (bx + 216 * k, cy - 36 * k), (bx + 176 * k, cy - 110 * k)),
    ])
    _draw_outlined_shape(canvas, back_hair, fill=HAIR_DARK, ink=INK, width=W_OUT)
    d = ImageDraw.Draw(canvas)

    # 3. Непрерывные ноги в джинсовых шортах с отворотами и сине-белых кедах
    for sx in (-1, 1):
        lx_c = bx + sx * 94 * k
        d.rounded_rectangle(
            [lx_c - 30 * k, cy + 286 * k, lx_c + 30 * k, cy + 372 * k],
            radius=int(10 * k),
            fill=SKIN,
            outline=INK,
            width=W_OUT,
        )
        d.rectangle([lx_c - 24 * k, cy + 292 * k, lx_c + 24 * k, cy + 314 * k], fill=SKIN_SH)
        d.rounded_rectangle(
            [lx_c - 32 * k, cy + 344 * k, lx_c + 32 * k, cy + 374 * k],
            radius=int(6 * k),
            fill=(248, 250, 254, 255),
            outline=INK,
            width=W_MID,
        )
        d.line([(lx_c - 28 * k, cy + 354 * k), (lx_c + 28 * k, cy + 354 * k)], fill=JACKET_BLUE, width=W_THIN)

    l_shoe = _smooth_poly([
        [(bx - 128 * k, cy + 362 * k), (bx - 60 * k, cy + 362 * k)],
        [(bx - 56 * k, cy + 422 * k)],
        _quad_bezier((bx - 56 * k, cy + 422 * k), (bx - 112 * k, cy + 434 * k), (bx - 166 * k, cy + 420 * k)),
        _quad_bezier((bx - 166 * k, cy + 420 * k), (bx - 164 * k, cy + 382 * k), (bx - 128 * k, cy + 362 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        l_shoe,
        fill=JACKET_BLUE,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: ld.ellipse([bx - 166 * k, cy + 392 * k, bx - 106 * k, cy + 424 * k], fill=(248, 250, 254, 255)),
    )

    r_shoe = _smooth_poly([
        [(bx + 60 * k, cy + 362 * k), (bx + 128 * k, cy + 362 * k)],
        _quad_bezier((bx + 128 * k, cy + 362 * k), (bx + 164 * k, cy + 382 * k), (bx + 166 * k, cy + 420 * k)),
        _quad_bezier((bx + 166 * k, cy + 420 * k), (bx + 112 * k, cy + 434 * k), (bx + 56 * k, cy + 422 * k)),
        [(bx + 60 * k, cy + 362 * k)],
    ])
    _draw_outlined_shape(
        canvas,
        r_shoe,
        fill=JACKET_BLUE,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: ld.ellipse([bx + 106 * k, cy + 392 * k, bx + 166 * k, cy + 424 * k], fill=(248, 250, 254, 255)),
    )
    d = ImageDraw.Draw(canvas)
    d.line([(bx - 164 * k, cy + 412 * k), (bx - 58 * k, cy + 414 * k)], fill=(248, 250, 254, 255), width=W_MID)
    d.line([(bx + 58 * k, cy + 414 * k), (bx + 164 * k, cy + 412 * k)], fill=(248, 250, 254, 255), width=W_MID)
    d.line([(bx - 164 * k, cy + 418 * k), (bx - 58 * k, cy + 420 * k)], fill=INK, width=W_THIN)
    d.line([(bx + 58 * k, cy + 420 * k), (bx + 164 * k, cy + 418 * k)], fill=INK, width=W_THIN)
    for ly in (cy + 372 * k, cy + 384 * k):
        d.line([(bx - 122 * k, ly), (bx - 92 * k, ly)], fill=(248, 250, 254, 255), width=W_THIN)
        d.line([(bx + 92 * k, ly), (bx + 122 * k, ly)], fill=(248, 250, 254, 255), width=W_THIN)

    shorts_pts = _smooth_poly([
        [(bx - 114 * k, cy + 214 * k), (bx + 114 * k, cy + 214 * k)],
        _quad_bezier((bx + 114 * k, cy + 214 * k), (bx + 134 * k, cy + 262 * k), (bx + 144 * k, cy + 306 * k)),
        [(bx + 44 * k, cy + 312 * k)],
        _quad_bezier((bx + 44 * k, cy + 312 * k), (bx + 18 * k, cy + 278 * k), (bx, cy + 266 * k)),
        _quad_bezier((bx, cy + 266 * k), (bx - 18 * k, cy + 278 * k), (bx - 44 * k, cy + 312 * k)),
        [(bx - 144 * k, cy + 306 * k)],
        _quad_bezier((bx - 144 * k, cy + 306 * k), (bx - 134 * k, cy + 262 * k), (bx - 114 * k, cy + 214 * k)),
    ])
    _draw_outlined_shape(canvas, shorts_pts, fill=SHORTS_BLUE, ink=INK, width=W_OUT)
    d = ImageDraw.Draw(canvas)
    d.polygon([(bx - 144 * k, cy + 286 * k), (bx - 46 * k, cy + 292 * k), (bx - 44 * k, cy + 312 * k), (bx - 144 * k, cy + 306 * k)], fill=SHORTS_CUFF, outline=INK)
    d.polygon([(bx + 46 * k, cy + 292 * k), (bx + 144 * k, cy + 286 * k), (bx + 144 * k, cy + 306 * k), (bx + 44 * k, cy + 312 * k)], fill=SHORTS_CUFF, outline=INK)
    d.line([(bx - 144 * k, cy + 286 * k), (bx - 46 * k, cy + 292 * k)], fill=INK, width=W_MID)
    d.line([(bx + 46 * k, cy + 292 * k), (bx + 144 * k, cy + 286 * k)], fill=INK, width=W_MID)

    # 4. Торс: сине-белый бомбер с серым капюшоном и звёздочкой
    torso_pts = _smooth_poly([
        [(bx - 112 * k, cy + 44 * k), (bx + 112 * k, cy + 44 * k)],
        _quad_bezier((bx + 112 * k, cy + 44 * k), (bx + 126 * k, cy + 136 * k), (bx + 116 * k, cy + 224 * k)),
        [(bx - 116 * k, cy + 224 * k)],
        _quad_bezier((bx - 116 * k, cy + 224 * k), (bx - 126 * k, cy + 136 * k), (bx - 112 * k, cy + 44 * k)),
    ])
    _draw_outlined_shape(canvas, torso_pts, fill=JACKET_BLUE, ink=INK, width=W_OUT)
    d = ImageDraw.Draw(canvas)

    d.polygon([(bx - 42 * k, cy + 44 * k), (bx + 42 * k, cy + 44 * k), (bx + 22 * k, cy + 168 * k), (bx - 22 * k, cy + 168 * k)], fill=(248, 250, 254, 255), outline=INK)
    d.line([(bx - 32 * k, cy + 56 * k), (bx, cy + 78 * k), (bx + 32 * k, cy + 56 * k)], fill=RIB_ORANGE, width=W_THIN)

    hood_pts = _smooth_poly([
        _quad_bezier((bx - 118 * k, cy + 40 * k), (bx - 134 * k, cy + 78 * k), (bx - 76 * k, cy + 94 * k)),
        _quad_bezier((bx - 76 * k, cy + 94 * k), (bx - 44 * k, cy + 68 * k), (bx - 42 * k, cy + 44 * k)),
        [(bx + 42 * k, cy + 44 * k)],
        _quad_bezier((bx + 42 * k, cy + 44 * k), (bx + 44 * k, cy + 68 * k), (bx + 76 * k, cy + 94 * k)),
        _quad_bezier((bx + 76 * k, cy + 94 * k), (bx + 134 * k, cy + 78 * k), (bx + 118 * k, cy + 40 * k)),
    ])
    _draw_outlined_shape(canvas, hood_pts, fill=(214, 218, 226, 255), ink=INK, width=W_MID)
    d = ImageDraw.Draw(canvas)
    d.rectangle([bx - 116 * k, cy + 202 * k, bx + 116 * k, cy + 224 * k], fill=RIB_ORANGE, outline=INK, width=W_MID)
    d.line([(bx - 114 * k, cy + 213 * k), (bx + 114 * k, cy + 213 * k)], fill=JACKET_DARK, width=W_THIN)
    sx_c, sy_c = bx - 74 * k, cy + 112 * k
    star_pts = [
        (sx_c, sy_c - 16 * k), (sx_c + 5 * k, sy_c - 5 * k), (sx_c + 16 * k, sy_c - 4 * k),
        (sx_c + 8 * k, sy_c + 4 * k), (sx_c + 10 * k, sy_c + 15 * k), (sx_c, sy_c + 9 * k),
        (sx_c - 10 * k, sy_c + 15 * k), (sx_c - 8 * k, sy_c + 4 * k), (sx_c - 16 * k, sy_c - 4 * k),
        (sx_c - 5 * k, sy_c - 5 * k),
    ]
    d.polygon(star_pts, fill=(242, 168, 56, 255), outline=INK)

    # 5. Шея, уши и милое чиби-личико
    d.rounded_rectangle([bx - 28 * k, cy - 8 * k, bx + 28 * k, cy + 54 * k], radius=int(14 * k), fill=SKIN, outline=INK, width=W_OUT)
    d.pieslice([bx - 32 * k, cy + 2 * k, bx + 32 * k, cy + 40 * k], start=0, end=180, fill=SKIN_SH)
    for sx in (-1, 1):
        ex_ear = bx + sx * 186 * k
        d.ellipse([ex_ear - 28 * k, cy - 92 * k, ex_ear + 28 * k, cy - 26 * k], fill=SKIN, outline=INK, width=W_OUT)
        d.arc([ex_ear - 14 * k, cy - 76 * k, ex_ear + 14 * k, cy - 42 * k], start=20, end=200, fill=SKIN_SH, width=W_THIN)

    head_pts = _smooth_poly([
        _cubic_bezier((bx - 182 * k, cy - 154 * k), (bx - 194 * k, cy - 32 * k), (bx - 118 * k, cy + 26 * k), (bx, cy + 28 * k)),
        _cubic_bezier((bx, cy + 28 * k), (bx + 118 * k, cy + 26 * k), (bx + 194 * k, cy - 32 * k), (bx + 182 * k, cy - 154 * k)),
        _cubic_bezier((bx + 182 * k, cy - 154 * k), (bx + 164 * k, cy - 294 * k), (bx + 84 * k, cy - 326 * k), (bx, cy - 326 * k)),
        _cubic_bezier((bx, cy - 326 * k), (bx - 84 * k, cy - 326 * k), (bx - 164 * k, cy - 294 * k), (bx - 182 * k, cy - 154 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        head_pts,
        fill=SKIN,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: (
            ld.pieslice([bx - 184 * k, cy - 78 * k, bx + 184 * k, cy + 30 * k], start=6, end=174, fill=SKIN_SH),
            ld.ellipse([bx - 172 * k, cy - 200 * k, bx + 172 * k, cy + 12 * k], fill=SKIN),
        ),
    )
    d = ImageDraw.Draw(canvas)

    # Румянец штрихами на щёчках
    for cx_ch in (bx - 118 * k, bx + 118 * k):
        for dx_st in (-14 * k, -4 * k, 6 * k, 16 * k):
            d.line([(cx_ch + dx_st, cy - 36 * k), (cx_ch + dx_st - 5 * k, cy - 20 * k)], fill=CHEEK, width=W_THIN)

    # 6. Большие карие аниме-глаза, носик и весёлый открытый ротик
    for ex in (bx - 84 * k, bx + 84 * k):
        ey = cy - 92 * k
        rx_w, ry_h = 44 * k, 46 * k
        d.ellipse([ex - rx_w, ey - ry_h, ex + rx_w, ey + ry_h], fill=(252, 254, 255, 255), outline=INK, width=W_MID)
        d.arc([ex - rx_w - 3 * k, ey - ry_h - 3 * k, ex + rx_w + 3 * k, ey + ry_h * 0.72], start=188, end=352, fill=INK, width=int(16 * k))
        ir = 32 * k
        d.ellipse([ex - ir, ey - ir, ex + ir, ey + ir], fill=(44, 28, 20, 255))
        d.pieslice([ex - ir * 0.85, ey - ir * 0.25, ex + ir * 0.85, ey + ir * 0.92], start=10, end=170, fill=(132, 82, 52, 255))
        d.ellipse([ex - 15 * k, ey - 15 * k, ex + 15 * k, ey + 15 * k], fill=(18, 12, 10, 255))
        d.ellipse([ex - 22 * k, ey - 24 * k, ex - 3 * k, ey - 5 * k], fill=(255, 255, 255, 255))
        d.ellipse([ex + 8 * k, ey + 9 * k, ex + 18 * k, ey + 19 * k], fill=(255, 255, 255, 240))

    d.ellipse([bx - 4 * k, cy - 58 * k, bx + 4 * k, cy - 50 * k], fill=INK)
    mouth_pts = _smooth_poly([
        [(bx - 28 * k, cy - 34 * k), (bx + 28 * k, cy - 34 * k)],
        _quad_bezier((bx + 28 * k, cy - 34 * k), (bx + 24 * k, cy - 4 * k), (bx, cy - 4 * k)),
        _quad_bezier((bx, cy - 4 * k), (bx - 24 * k, cy - 4 * k), (bx - 28 * k, cy - 34 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        mouth_pts,
        fill=(146, 56, 62, 255),
        ink=INK,
        width=W_THIN,
        hi_fn=lambda ld: ld.ellipse([bx - 18 * k, cy - 22 * k, bx + 18 * k, cy - 2 * k], fill=(236, 126, 126, 255)),
    )

    # 7. Каштановая чёлка и торчащие боковые пряди
    hair_front = _smooth_poly([
        _quad_bezier((bx - 196 * k, cy - 178 * k), (bx - 238 * k, cy - 146 * k), (bx - 266 * k, cy - 154 * k)),
        _quad_bezier((bx - 266 * k, cy - 154 * k), (bx - 236 * k, cy - 118 * k), (bx - 196 * k, cy - 116 * k)),
        _quad_bezier((bx - 196 * k, cy - 116 * k), (bx - 218 * k, cy - 86 * k), (bx - 242 * k, cy - 84 * k)),
        _quad_bezier((bx - 242 * k, cy - 84 * k), (bx - 198 * k, cy - 64 * k), (bx - 172 * k, cy - 88 * k)),
        _quad_bezier((bx - 172 * k, cy - 88 * k), (bx - 152 * k, cy - 134 * k), (bx - 136 * k, cy - 168 * k)),
        _quad_bezier((bx - 136 * k, cy - 168 * k), (bx - 126 * k, cy - 122 * k), (bx - 108 * k, cy - 108 * k)),
        _quad_bezier((bx - 108 * k, cy - 108 * k), (bx - 96 * k, cy - 142 * k), (bx - 84 * k, cy - 164 * k)),
        _quad_bezier((bx - 84 * k, cy - 164 * k), (bx - 52 * k, cy - 122 * k), (bx - 16 * k, cy - 114 * k)),
        _quad_bezier((bx - 16 * k, cy - 114 * k), (bx - 18 * k, cy - 146 * k), (bx - 8 * k, cy - 166 * k)),
        _quad_bezier((bx - 8 * k, cy - 166 * k), (bx + 28 * k, cy - 124 * k), (bx + 68 * k, cy - 112 * k)),
        _quad_bezier((bx + 68 * k, cy - 112 * k), (bx + 64 * k, cy - 148 * k), (bx + 76 * k, cy - 172 * k)),
        _quad_bezier((bx + 76 * k, cy - 172 * k), (bx + 114 * k, cy - 128 * k), (bx + 148 * k, cy - 104 * k)),
        _quad_bezier((bx + 148 * k, cy - 104 * k), (bx + 178 * k, cy - 66 * k), (bx + 234 * k, cy - 82 * k)),
        _quad_bezier((bx + 234 * k, cy - 82 * k), (bx + 206 * k, cy - 98 * k), (bx + 194 * k, cy - 118 * k)),
        _quad_bezier((bx + 194 * k, cy - 118 * k), (bx + 236 * k, cy - 118 * k), (bx + 266 * k, cy - 150 * k)),
        _quad_bezier((bx + 266 * k, cy - 150 * k), (bx + 228 * k, cy - 152 * k), (bx + 196 * k, cy - 182 * k)),
        [(bx + 186 * k, cy - 238 * k), (bx - 186 * k, cy - 238 * k)],
    ])
    _draw_outlined_shape(
        canvas,
        hair_front,
        fill=HAIR_MAIN,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: (
            ld.polygon([(bx - 92 * k, cy - 208 * k), (bx - 74 * k, cy - 208 * k), (bx - 84 * k, cy - 176 * k)], fill=HAIR_HI),
            ld.polygon([(bx - 64 * k, cy - 208 * k), (bx - 50 * k, cy - 208 * k), (bx - 58 * k, cy - 182 * k)], fill=HAIR_HI),
            ld.polygon([(bx + 42 * k, cy - 208 * k), (bx + 58 * k, cy - 208 * k), (bx + 50 * k, cy - 178 * k)], fill=HAIR_HI),
        ),
    )

    # 8. Бирюзовая вязаная шапка-бини с отворотом и очки-авиаторы на лбу
    beanie_top = _smooth_poly([
        _cubic_bezier((bx - 216 * k, cy - 214 * k), (bx - 224 * k, cy - 368 * k), (bx - 118 * k, cy - 436 * k), (bx, cy - 436 * k)),
        _cubic_bezier((bx, cy - 436 * k), (bx + 118 * k, cy - 436 * k), (bx + 224 * k, cy - 368 * k), (bx + 216 * k, cy - 214 * k)),
        _quad_bezier((bx + 216 * k, cy - 214 * k), (bx, cy - 248 * k), (bx - 216 * k, cy - 214 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        beanie_top,
        fill=BEANIE,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: ld.ellipse([bx - 134 * k, cy - 414 * k, bx + 64 * k, cy - 368 * k], fill=BEANIE_HI),
    )
    cuff_pts = _smooth_poly([
        _quad_bezier((bx - 224 * k, cy - 226 * k), (bx, cy - 266 * k), (bx + 224 * k, cy - 226 * k)),
        _quad_bezier((bx + 224 * k, cy - 226 * k), (bx + 234 * k, cy - 186 * k), (bx + 222 * k, cy - 166 * k)),
        _quad_bezier((bx + 222 * k, cy - 166 * k), (bx, cy - 214 * k), (bx - 222 * k, cy - 166 * k)),
        _quad_bezier((bx - 222 * k, cy - 166 * k), (bx - 234 * k, cy - 186 * k), (bx - 224 * k, cy - 226 * k)),
    ])
    _draw_outlined_shape(canvas, cuff_pts, fill=BEANIE_RIB, ink=INK, width=W_OUT)
    d = ImageDraw.Draw(canvas)
    for rx_rib in range(int(bx - 196 * k), int(bx + 202 * k), max(1, int(22 * k))):
        t_norm = (rx_rib - bx) / (224.0 * k)
        y_off = -24 * k * (1.0 - t_norm * t_norm)
        d.line([(rx_rib, cy - 218 * k + y_off), (rx_rib, cy - 176 * k + y_off)], fill=INK, width=max(2, int(3.5 * k)))
    g_y = cy - 286 * k
    d.polygon([(bx - 226 * k, g_y + 12 * k), (bx - 188 * k, g_y - 16 * k), (bx - 188 * k, g_y + 34 * k), (bx - 228 * k, g_y + 48 * k)], fill=(62, 68, 76, 255), outline=INK)
    d.polygon([(bx + 226 * k, g_y + 12 * k), (bx + 188 * k, g_y - 16 * k), (bx + 188 * k, g_y + 34 * k), (bx + 228 * k, g_y + 48 * k)], fill=(62, 68, 76, 255), outline=INK)
    d.rounded_rectangle([bx - 30 * k, g_y - 18 * k, bx + 30 * k, g_y + 18 * k], radius=int(8 * k), fill=GOGGLE_FRAME, outline=INK, width=W_OUT)
    for gx_o, ang in [(bx - 102 * k, -10), (bx + 102 * k, 10)]:
        og_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        ogd = ImageDraw.Draw(og_layer)
        ogd.rounded_rectangle([gx_o - 86 * k, g_y - 58 * k, gx_o + 86 * k, g_y + 58 * k], radius=int(46 * k), fill=GOGGLE_FRAME, outline=INK, width=W_OUT)
        ogd.rounded_rectangle([gx_o - 68 * k, g_y - 42 * k, gx_o + 68 * k, g_y + 42 * k], radius=int(34 * k), fill=GOGGLE_LENS, outline=INK, width=W_MID)
        ogd.ellipse([gx_o - 44 * k, g_y - 28 * k, gx_o - 14 * k, g_y - 4 * k], fill=(255, 255, 255, 220))
        ogd.ellipse([gx_o - 8 * k, g_y - 24 * k, gx_o + 6 * k, g_y - 12 * k], fill=(255, 255, 255, 190))
        og_rot = og_layer.rotate(ang, resample=Image.Resampling.BICUBIC, center=(gx_o, g_y))
        canvas.alpha_composite(og_rot)

    # 9. Оранжевая электрогитара с белым пикгардом
    g_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gx, gy = bx + 20 * k, cy + 150 * k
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
        fill=GUITAR_ORG,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.ellipse([gx - 220 * k, gy + 24 * k, gx + 140 * k, gy + 145 * k], fill=GUITAR_DARK),
        hi_fn=lambda ld: ld.ellipse([gx - 196 * k, gy - 108 * k, gx + 65 * k, gy - 32 * k], fill=GUITAR_HI),
    )
    gd = ImageDraw.Draw(g_layer)
    pg_pts = _smooth_poly([
        _cubic_bezier((gx - 68 * k, gy - 62 * k), (gx - 88 * k, gy + 10 * k), (gx - 42 * k, gy + 78 * k), (gx + 46 * k, gy + 76 * k)),
        _cubic_bezier((gx + 46 * k, gy + 76 * k), (gx + 92 * k, gy + 74 * k), (gx + 106 * k, gy + 48 * k), (gx + 104 * k, gy - 32 * k)),
        _cubic_bezier((gx + 104 * k, gy - 32 * k), (gx + 65 * k, gy - 68 * k), (gx - 18 * k, gy - 82 * k), (gx - 68 * k, gy - 62 * k)),
    ])
    gd.polygon(pg_pts, fill=(246, 248, 252, 255), outline=INK)
    gd.line(pg_pts + [pg_pts[0]], fill=INK, width=W_THIN)
    gd.rounded_rectangle([gx - 128 * k, gy - 42 * k, gx - 92 * k, gy + 42 * k], radius=int(6 * k), fill=(210, 218, 228, 255), outline=INK, width=W_THIN)
    for px in (gx - 42 * k, gx + 18 * k):
        gd.rounded_rectangle([px - 11 * k, gy - 36 * k, px + 11 * k, gy + 36 * k], radius=int(4 * k), fill=(186, 194, 206, 255), outline=INK, width=max(2, int(4 * k)))
    for kx, ky in [(gx - 118 * k, gy + 76 * k), (gx - 84 * k, gy + 84 * k), (gx - 50 * k, gy + 86 * k)]:
        gd.ellipse([kx - 9 * k, ky - 9 * k, kx + 9 * k, ky + 9 * k], fill=(246, 248, 252, 255), outline=INK, width=max(2, int(4 * k)))
    gd.rectangle([gx + 102 * k, gy - 22 * k, gx + 374 * k, gy + 22 * k], fill=(82, 54, 42, 255), outline=INK, width=W_MID)
    for fx in range(int(gx + 136 * k), int(gx + 366 * k), max(1, int(36 * k))):
        gd.line([(fx, gy - 18 * k), (fx, gy + 18 * k)], fill=(225, 228, 236, 255), width=max(2, int(4 * k)))
    head_pts = _smooth_poly([
        [(gx + 372 * k, gy - 28 * k)],
        _quad_bezier((gx + 372 * k, gy - 28 * k), (gx + 430 * k, gy - 38 * k), (gx + 474 * k, gy - 22 * k)),
        [(gx + 474 * k, gy + 22 * k)],
        _quad_bezier((gx + 474 * k, gy + 22 * k), (gx + 430 * k, gy + 38 * k), (gx + 372 * k, gy + 28 * k)),
    ])
    _draw_outlined_shape(g_layer, head_pts, fill=(198, 126, 68, 255), ink=INK, width=W_MID)
    gd = ImageDraw.Draw(g_layer)
    for tx in (gx + 394 * k, gx + 422 * k, gx + 450 * k):
        gd.ellipse([tx - 7 * k, gy - 44 * k, tx + 7 * k, gy - 30 * k], fill=(238, 192, 86, 255), outline=INK, width=max(2, int(3 * k)))
        gd.ellipse([tx - 7 * k, gy + 30 * k, tx + 7 * k, gy + 44 * k], fill=(238, 192, 86, 255), outline=INK, width=max(2, int(3 * k)))
    for sy in (-13 * k, -6.5 * k, 0, 6.5 * k, 13 * k):
        gd.line([(gx - 108 * k, gy + sy), (gx + 372 * k, gy + sy)], fill=(242, 246, 250, 225), width=max(2, int(3 * k)))
    g_rot = g_layer.rotate(24, resample=Image.Resampling.BICUBIC, center=(gx, gy))
    canvas.alpha_composite(g_rot)

    # 10. Белые рукава бомбера с оранжевыми манжетами и кисти рук поверх гитары
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([bx - 168 * k, cy + 56 * k, bx - 106 * k, cy + 158 * k], radius=int(24 * k), fill=SLEEVE_WHITE, outline=INK, width=W_OUT)
    d.rounded_rectangle([bx - 166 * k, cy + 132 * k, bx - 104 * k, cy + 158 * k], radius=int(8 * k), fill=RIB_ORANGE, outline=INK, width=W_MID)
    d.ellipse([bx - 134 * k, cy + 148 * k, bx - 72 * k, cy + 196 * k], fill=SKIN, outline=INK, width=W_MID)
    d.rounded_rectangle([bx + 114 * k, cy + 54 * k, bx + 198 * k, cy + 108 * k], radius=int(22 * k), fill=SLEEVE_WHITE, outline=INK, width=W_OUT)
    d.rounded_rectangle([bx + 174 * k, cy + 52 * k, bx + 202 * k, cy + 108 * k], radius=int(8 * k), fill=RIB_ORANGE, outline=INK, width=W_MID)
    d.ellipse([bx + 186 * k, cy + 36 * k, bx + 244 * k, cy + 90 * k], fill=SKIN, outline=INK, width=W_MID)
    return canvas


def build_avatar(out_size: int = 512, ss: int = 4) -> Image.Image:
    """Рендерит аватар в высоком разрешении."""
    img = draw_avatar_3(out_size * ss)
    return img.resize((out_size, out_size), Image.Resampling.LANCZOS)