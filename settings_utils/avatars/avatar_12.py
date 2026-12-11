"""Аватар 12: крутой пёс в чёрных очках, серо-бирюзовом жилете и с гитарой санбёрст (HD 512x512)."""

from PIL import Image, ImageDraw, ImageFilter

AVATAR_KEY = "studio_avatar_12"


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


def draw_avatar_12(S: int) -> Image.Image:
    """Художественная 4x SSAA отрисовка крутого пса в очках с гитарой (S = 2048 -> 512)."""
    k = S / 1024.0
    cx, cy = S * 0.5, S * 0.5
    bx = cx - 32 * k

    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    INK = (36, 30, 34, 255)
    W_OUT = max(4, int(11 * k))
    W_MID = max(3, int(8 * k))
    W_THIN = max(2, int(4.5 * k))

    FUR_MAIN = (218, 186, 134, 255)
    FUR_SH = (168, 136, 94, 255)
    FUR_HI = (244, 224, 182, 255)
    MUZZLE_GRAY = (146, 142, 138, 255)
    NOSE_DARK = (54, 62, 72, 255)

    VEST_MAIN = (104, 136, 138, 255)
    VEST_DARK = (64, 88, 92, 255)
    VEST_HI = (144, 176, 178, 255)

    GUITAR_RIM = (178, 62, 46, 255)
    GUITAR_MID = (224, 118, 56, 255)
    GUITAR_HI = (246, 182, 92, 255)

    # 1. Тень на полу под сидящим псом
    sh_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh_layer).ellipse(
        [bx - 285 * k, cy + 372 * k, bx + 335 * k, cy + 414 * k],
        fill=(32, 28, 34, 150),
    )
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(max(1, int(8 * k))))
    canvas.alpha_composite(sh_layer)
    d = ImageDraw.Draw(canvas)

    # 2. Задние лапы сидящего пса (слева и справа)
    l_hind = _smooth_poly([
        _quad_bezier((bx - 164 * k, cy + 258 * k), (bx - 216 * k, cy + 322 * k), (bx - 278 * k, cy + 368 * k)),
        _quad_bezier((bx - 278 * k, cy + 368 * k), (bx - 286 * k, cy + 392 * k), (bx - 236 * k, cy + 396 * k)),
        [(bx - 156 * k, cy + 394 * k), (bx - 132 * k, cy + 320 * k)],
    ])
    _draw_outlined_shape(
        canvas,
        l_hind,
        fill=FUR_MAIN,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.rectangle([bx - 290 * k, cy + 372 * k, bx - 150 * k, cy + 402 * k], fill=FUR_SH),
    )

    r_hind = _smooth_poly([
        [(bx + 106 * k, cy + 168 * k)],
        _quad_bezier((bx + 106 * k, cy + 168 * k), (bx + 196 * k, cy + 234 * k), (bx + 234 * k, cy + 344 * k)),
        _quad_bezier((bx + 234 * k, cy + 344 * k), (bx + 294 * k, cy + 358 * k), (bx + 324 * k, cy + 388 * k)),
        _quad_bezier((bx + 324 * k, cy + 388 * k), (bx + 278 * k, cy + 402 * k), (bx + 188 * k, cy + 392 * k)),
        _quad_bezier((bx + 188 * k, cy + 392 * k), (bx + 132 * k, cy + 328 * k), (bx + 86 * k, cy + 264 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        r_hind,
        fill=FUR_MAIN,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.polygon(
            [(bx + 120 * k, cy + 270 * k), (bx + 330 * k, cy + 376 * k),
             (bx + 330 * k, cy + 405 * k), (bx + 170 * k, cy + 405 * k)],
            fill=FUR_SH,
        ),
    )
    d = ImageDraw.Draw(canvas)
    for tx_l in (bx - 262 * k, bx - 242 * k):
        d.line([(tx_l, cy + 368 * k), (tx_l - 8 * k, cy + 392 * k)], fill=INK, width=W_THIN)
    for tx_r in (bx + 276 * k, bx + 298 * k):
        d.line([(tx_r, cy + 364 * k), (tx_r + 8 * k, cy + 390 * k)], fill=INK, width=W_THIN)

    # 3. Торс в стеганом серо-бирюзовом жилете
    torso_pts = _smooth_poly([
        _quad_bezier((bx - 122 * k, cy - 86 * k), (bx - 182 * k, cy - 12 * k), (bx - 178 * k, cy + 168 * k)),
        [(bx + 94 * k, cy + 188 * k)],
        _quad_bezier((bx + 94 * k, cy + 188 * k), (bx + 128 * k, cy + 44 * k), (bx + 76 * k, cy - 84 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        torso_pts,
        fill=VEST_MAIN,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.rectangle([bx - 185 * k, cy - 90 * k, bx - 78 * k, cy + 190 * k], fill=VEST_DARK),
        hi_fn=lambda ld: ld.ellipse([bx - 42 * k, cy - 42 * k, bx + 98 * k, cy + 124 * k], fill=VEST_HI),
    )
    d = ImageDraw.Draw(canvas)
    d.line([(bx - 6 * k, cy - 48 * k), (bx + 12 * k, cy + 114 * k)], fill=INK, width=W_MID)
    for qy in (cy - 18 * k, cy + 14 * k, cy + 46 * k, cy + 78 * k):
        d.line([(bx - 76 * k, qy), (bx + 92 * k, qy - 6 * k)], fill=INK, width=W_THIN)

    # 4. Большие стоячие уши и мощная голова пса с окладистыми бакенбардами
    l_ear = _smooth_poly([
        _quad_bezier((bx - 138 * k, cy - 262 * k), (bx - 156 * k, cy - 368 * k), (bx - 134 * k, cy - 418 * k)),
        _quad_bezier((bx - 134 * k, cy - 418 * k), (bx - 82 * k, cy - 384 * k), (bx - 48 * k, cy - 332 * k)),
    ])
    r_ear = _smooth_poly([
        _quad_bezier((bx + 36 * k, cy - 332 * k), (bx + 74 * k, cy - 384 * k), (bx + 124 * k, cy - 414 * k)),
        _quad_bezier((bx + 124 * k, cy - 414 * k), (bx + 142 * k, cy - 356 * k), (bx + 118 * k, cy - 262 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        l_ear,
        fill=FUR_MAIN,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: ld.polygon(
            [(bx - 126 * k, cy - 284 * k), (bx - 124 * k, cy - 384 * k), (bx - 72 * k, cy - 332 * k)],
            fill=FUR_SH,
        ),
    )
    _draw_outlined_shape(
        canvas,
        r_ear,
        fill=FUR_MAIN,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: ld.polygon(
            [(bx + 112 * k, cy - 284 * k), (bx + 112 * k, cy - 380 * k), (bx + 58 * k, cy - 332 * k)],
            fill=FUR_SH,
        ),
    )

    head_pts = _smooth_poly([
        _quad_bezier((bx - 134 * k, cy - 274 * k), (bx - 148 * k, cy - 216 * k), (bx - 126 * k, cy - 156 * k)),
        _quad_bezier((bx - 126 * k, cy - 156 * k), (bx - 134 * k, cy - 114 * k), (bx - 88 * k, cy - 86 * k)),
        _quad_bezier((bx - 88 * k, cy - 86 * k), (bx - 12 * k, cy - 64 * k), (bx + 76 * k, cy - 88 * k)),
        _quad_bezier((bx + 76 * k, cy - 88 * k), (bx + 122 * k, cy - 124 * k), (bx + 114 * k, cy - 168 * k)),
        _quad_bezier((bx + 114 * k, cy - 168 * k), (bx + 132 * k, cy - 224 * k), (bx + 118 * k, cy - 274 * k)),
        _quad_bezier((bx + 118 * k, cy - 274 * k), (bx + 56 * k, cy - 354 * k), (bx - 8 * k, cy - 344 * k)),
        _quad_bezier((bx - 8 * k, cy - 344 * k), (bx - 74 * k, cy - 354 * k), (bx - 134 * k, cy - 274 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        head_pts,
        fill=FUR_MAIN,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.pieslice(
            [bx - 135 * k, cy - 168 * k, bx + 125 * k, cy - 66 * k],
            start=10,
            end=170,
            fill=FUR_SH,
        ),
        hi_fn=lambda ld: ld.ellipse([bx - 88 * k, cy - 334 * k, bx + 48 * k, cy - 266 * k], fill=FUR_HI),
    )
    d = ImageDraw.Draw(canvas)

    d.line(
        _quad_bezier((bx - 8 * k, cy - 336 * k), (bx - 4 * k, cy - 306 * k), (bx - 8 * k, cy - 284 * k), steps=14),
        fill=INK,
        width=W_THIN,
    )
    d.line(
        _quad_bezier((bx - 56 * k, cy - 294 * k), (bx - 14 * k, cy - 282 * k), (bx + 42 * k, cy - 294 * k), steps=16),
        fill=INK,
        width=W_THIN,
    )
    d.line(
        _quad_bezier((bx - 88 * k, cy - 92 * k), (bx - 22 * k, cy - 68 * k), (bx + 68 * k, cy - 88 * k), steps=18),
        fill=INK,
        width=W_MID,
    )

    # Объемная серо-бежевая морда, мочка носа и серьёзная пасть
    muzzle_pts = _smooth_poly([
        _quad_bezier((bx - 42 * k, cy - 196 * k), (bx - 64 * k, cy - 144 * k), (bx - 38 * k, cy - 114 * k)),
        _quad_bezier((bx - 38 * k, cy - 114 * k), (bx + 18 * k, cy - 94 * k), (bx + 76 * k, cy - 116 * k)),
        _quad_bezier((bx + 76 * k, cy - 116 * k), (bx + 96 * k, cy - 148 * k), (bx + 68 * k, cy - 194 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        muzzle_pts,
        fill=MUZZLE_GRAY,
        ink=INK,
        width=W_MID,
        hi_fn=lambda ld: ld.ellipse([bx - 28 * k, cy - 186 * k, bx + 48 * k, cy - 134 * k], fill=FUR_HI),
    )
    d = ImageDraw.Draw(canvas)

    nose_pts = _smooth_poly([
        _quad_bezier((bx + 6 * k, cy - 188 * k), (bx + 36 * k, cy - 194 * k), (bx + 64 * k, cy - 184 * k)),
        _quad_bezier((bx + 64 * k, cy - 184 * k), (bx + 62 * k, cy - 156 * k), (bx + 38 * k, cy - 152 * k)),
        _quad_bezier((bx + 38 * k, cy - 152 * k), (bx + 12 * k, cy - 156 * k), (bx + 6 * k, cy - 188 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        nose_pts,
        fill=NOSE_DARK,
        ink=INK,
        width=W_MID,
        hi_fn=lambda ld: ld.ellipse(
            [bx + 16 * k, cy - 186 * k, bx + 52 * k, cy - 174 * k],
            fill=(134, 152, 168, 255),
        ),
    )
    d = ImageDraw.Draw(canvas)
    d.line([(bx + 38 * k, cy - 152 * k), (bx + 36 * k, cy - 132 * k)], fill=INK, width=W_THIN)
    d.line(
        _quad_bezier((bx - 16 * k, cy - 122 * k), (bx + 32 * k, cy - 136 * k), (bx + 74 * k, cy - 122 * k), steps=18),
        fill=INK,
        width=W_MID,
    )

    # 5. Стильные тёмные солнцезащитные очки Wayfarer
    gy_gl = cy - 228 * k
    d.line([(bx - 132 * k, gy_gl - 18 * k), (bx - 102 * k, gy_gl - 10 * k)], fill=INK, width=int(14 * k))
    d.rounded_rectangle(
        [bx - 14 * k, gy_gl - 24 * k, bx + 38 * k, gy_gl - 4 * k],
        radius=int(6 * k),
        fill=(72, 82, 92, 255),
        outline=INK,
        width=W_MID,
    )

    for lx_c, rw_l in [(bx - 56 * k, 58 * k), (bx + 76 * k, 52 * k)]:
        frame_pts = _smooth_poly([
            _quad_bezier((lx_c - rw_l, gy_gl - 28 * k), (lx_c, gy_gl - 34 * k), (lx_c + rw_l, gy_gl - 28 * k)),
            _quad_bezier((lx_c + rw_l, gy_gl - 28 * k), (lx_c + rw_l * 0.96, gy_gl + 18 * k),
                         (lx_c + rw_l * 0.72, gy_gl + 42 * k)),
            _quad_bezier((lx_c + rw_l * 0.72, gy_gl + 42 * k), (lx_c, gy_gl + 52 * k),
                         (lx_c - rw_l * 0.72, gy_gl + 42 * k)),
            _quad_bezier((lx_c - rw_l * 0.72, gy_gl + 42 * k), (lx_c - rw_l * 0.96, gy_gl + 18 * k),
                         (lx_c - rw_l, gy_gl - 28 * k)),
        ])
        _draw_outlined_shape(
            canvas,
            frame_pts,
            fill=(24, 28, 34, 255),
            ink=(94, 108, 120, 255),
            width=W_MID,
            hi_fn=lambda ld, xc=lx_c, rw=rw_l: ld.polygon(
                [
                    (xc - rw * 0.55, gy_gl - 22 * k),
                    (xc - rw * 0.12, gy_gl - 22 * k),
                    (xc - rw * 0.45, gy_gl + 32 * k),
                    (xc - rw * 0.68, gy_gl + 32 * k),
                ],
                fill=(255, 255, 255, 42),
            ),
        )
        od = ImageDraw.Draw(canvas)
        od.line(frame_pts + [frame_pts[0]], fill=INK, width=W_THIN)

    # 6. Полуакустическая / акустическая гитара санбёрст по диагонали
    g_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gx, gy = bx + 22 * k, cy + 178 * k
    guitar_pts = _smooth_poly([
        _cubic_bezier((gx - 118 * k, gy - 142 * k), (gx - 268 * k, gy - 148 * k), (gx - 268 * k, gy + 148 * k),
                      (gx - 118 * k, gy + 142 * k)),
        _cubic_bezier((gx - 118 * k, gy + 142 * k), (gx - 38 * k, gy + 136 * k), (gx - 18 * k, gy + 96 * k),
                      (gx + 24 * k, gy + 98 * k)),
        _cubic_bezier((gx + 24 * k, gy + 98 * k), (gx + 82 * k, gy + 102 * k), (gx + 138 * k, gy + 114 * k),
                      (gx + 162 * k, gy + 74 * k)),
        _cubic_bezier((gx + 162 * k, gy + 74 * k), (gx + 168 * k, gy + 52 * k), (gx + 132 * k, gy + 44 * k),
                      (gx + 124 * k, gy + 24 * k)),
        [(gx + 124 * k, gy - 24 * k)],
        _cubic_bezier((gx + 124 * k, gy - 24 * k), (gx + 132 * k, gy - 44 * k), (gx + 168 * k, gy - 52 * k),
                      (gx + 162 * k, gy - 74 * k)),
        _cubic_bezier((gx + 162 * k, gy - 74 * k), (gx + 138 * k, gy - 114 * k), (gx + 82 * k, gy - 102 * k),
                      (gx + 24 * k, gy - 98 * k)),
        _cubic_bezier((gx + 24 * k, gy - 98 * k), (gx - 18 * k, gy - 96 * k), (gx - 38 * k, gy - 136 * k),
                      (gx - 118 * k, gy - 142 * k)),
    ])
    _draw_outlined_shape(
        g_layer,
        guitar_pts,
        fill=GUITAR_RIM,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.ellipse([gx - 216 * k, gy - 114 * k, gx + 132 * k, gy + 114 * k], fill=GUITAR_MID),
        hi_fn=lambda ld: ld.ellipse([gx - 186 * k, gy - 86 * k, gx + 96 * k, gy + 86 * k], fill=GUITAR_HI),
    )
    gd = ImageDraw.Draw(g_layer)
    gd.line(guitar_pts + [guitar_pts[0]], fill=(246, 236, 214, 210), width=max(2, int(4 * k)))
    gd.polygon(
        [(gx - 224 * k, gy - 32 * k), (gx - 134 * k, gy - 44 * k),
         (gx - 134 * k, gy + 44 * k), (gx - 224 * k, gy + 32 * k)],
        fill=(238, 232, 216, 255),
        outline=INK,
    )
    gd.rounded_rectangle(
        [gx - 136 * k, gy - 48 * k, gx - 108 * k, gy + 48 * k],
        radius=int(5 * k),
        fill=(32, 34, 38, 255),
        outline=INK,
        width=W_THIN,
    )
    gd.ellipse(
        [gx - 16 * k, gy - 54 * k, gx + 92 * k, gy + 54 * k],
        fill=(32, 30, 34, 255),
        outline=(244, 232, 206, 255),
        width=max(2, int(5 * k)),
    )
    pg_pts = _smooth_poly([
        _quad_bezier((gx + 18 * k, gy + 48 * k), (gx + 68 * k, gy + 88 * k), (gx + 128 * k, gy + 74 * k)),
        _quad_bezier((gx + 128 * k, gy + 74 * k), (gx + 134 * k, gy + 42 * k), (gx + 92 * k, gy + 26 * k)),
    ])
    gd.polygon(pg_pts, fill=(28, 30, 34, 255), outline=(240, 232, 216, 255))
    for kx, ky in [(gx - 144 * k, gy + 82 * k), (gx - 102 * k, gy + 94 * k), (gx - 58 * k, gy + 88 * k)]:
        gd.ellipse(
            [kx - 11 * k, ky - 11 * k, kx + 11 * k, ky + 11 * k],
            fill=(32, 34, 38, 255),
            outline=INK,
            width=max(2, int(3.5 * k)),
        )
    gd.rectangle(
        [gx + 88 * k, gy - 24 * k, gx + 412 * k, gy + 24 * k],
        fill=(54, 48, 52, 255),
        outline=(240, 232, 216, 255),
        width=W_MID,
    )
    for fx in range(int(gx + 122 * k), int(gx + 402 * k), max(1, int(34 * k))):
        gd.line([(fx, gy - 20 * k), (fx, gy + 20 * k)], fill=(235, 238, 244, 255), width=max(2, int(4 * k)))
    head_pts = [
        (gx + 410 * k, gy - 34 * k),
        (gx + 516 * k, gy - 38 * k),
        (gx + 522 * k, gy + 38 * k),
        (gx + 410 * k, gy + 34 * k),
    ]
    _draw_outlined_shape(g_layer, head_pts, fill=(48, 38, 42, 255), ink=INK, width=W_MID)
    gd = ImageDraw.Draw(g_layer)
    for tx in (gx + 434 * k, gx + 466 * k, gx + 498 * k):
        gd.ellipse(
            [tx - 9 * k, gy - 52 * k, tx + 9 * k, gy - 34 * k],
            fill=(215, 220, 228, 255),
            outline=INK,
            width=max(2, int(3.5 * k)),
        )
        gd.ellipse(
            [tx - 9 * k, gy + 34 * k, tx + 9 * k, gy + 52 * k],
            fill=(215, 220, 228, 255),
            outline=INK,
            width=max(2, int(3.5 * k)),
        )
    for sy in (-14 * k, -7 * k, 0, 7 * k, 14 * k):
        gd.line([(gx - 216 * k, gy + sy), (gx + 410 * k, gy + sy)], fill=(244, 246, 250, 230), width=max(2, int(3 * k)))
    g_rot = g_layer.rotate(44, resample=Image.Resampling.BICUBIC, center=(gx, gy))
    canvas.alpha_composite(g_rot)

    # 7. Мощные мохнатые передние лапы пса поверх гитары
    r_arm = _smooth_poly([
        _quad_bezier((bx - 124 * k, cy - 42 * k), (bx - 186 * k, cy + 44 * k), (bx - 134 * k, cy + 148 * k)),
        _quad_bezier((bx - 134 * k, cy + 148 * k), (bx - 88 * k, cy + 188 * k), (bx - 42 * k, cy + 178 * k)),
        _quad_bezier((bx - 42 * k, cy + 178 * k), (bx - 32 * k, cy + 138 * k), (bx - 68 * k, cy + 104 * k)),
        _quad_bezier((bx - 68 * k, cy + 104 * k), (bx - 96 * k, cy + 52 * k), (bx - 86 * k, cy - 18 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        r_arm,
        fill=FUR_MAIN,
        ink=INK,
        width=W_OUT,
        shadow_fn=lambda ld: ld.ellipse([bx - 188 * k, cy - 20 * k, bx - 118 * k, cy + 150 * k], fill=FUR_SH),
        hi_fn=lambda ld: ld.ellipse([bx - 136 * k, cy + 12 * k, bx - 64 * k, cy + 156 * k], fill=FUR_HI),
    )
    d = ImageDraw.Draw(canvas)
    for fx_p in (bx - 102 * k, bx - 82 * k, bx - 62 * k):
        d.line([(fx_p, cy + 154 * k), (fx_p + 6 * k, cy + 178 * k)], fill=INK, width=W_THIN)

    l_paw = _smooth_poly([
        _quad_bezier((bx + 154 * k, cy - 36 * k), (bx + 216 * k, cy - 48 * k), (bx + 244 * k, cy - 14 * k)),
        _quad_bezier((bx + 244 * k, cy - 14 * k), (bx + 242 * k, cy + 28 * k), (bx + 194 * k, cy + 38 * k)),
        _quad_bezier((bx + 194 * k, cy + 38 * k), (bx + 152 * k, cy + 32 * k), (bx + 144 * k, cy - 6 * k)),
    ])
    _draw_outlined_shape(
        canvas,
        l_paw,
        fill=FUR_MAIN,
        ink=INK,
        width=W_OUT,
        hi_fn=lambda ld: ld.ellipse([bx + 162 * k, cy - 34 * k, bx + 234 * k, cy + 12 * k], fill=FUR_HI),
    )
    d = ImageDraw.Draw(canvas)
    for fy_p in (cy - 18 * k, cy - 2 * k, cy + 14 * k):
        d.line([(bx + 162 * k, fy_p), (bx + 206 * k, fy_p + 4 * k)], fill=INK, width=W_THIN)
    return canvas


def build_avatar(out_size: int = 512, ss: int = 4) -> Image.Image:
    """Рендерит аватар в высоком разрешении (2048x2048 -> 512x512)."""
    img = draw_avatar_12(out_size * ss)
    return img.resize((out_size, out_size), Image.Resampling.LANCZOS)