"""Detailed pixel-art sprites for the pixel look (owner, 1 Dec: "make the date clear, like the
videos I sent"). Every object is a shaded 3D shape turned into pixels: a light from the top
left picks one colour from a short ramp (dark to light) for each pixel, then a dark outline,
a hard highlight and hand details (wrinkles, cap, spots). Sprites are RGBA images on the
drawing grid, cached, and pasted with P.paste().
"""
import math
from functools import lru_cache

import numpy as np
from PIL import Image

INK = (10, 8, 24)
_L = np.array([-0.55, -0.68, 0.48])
LIGHT = _L / np.linalg.norm(_L)

DATE_RAMP = [(52, 20, 12), (82, 34, 18), (116, 52, 26), (150, 74, 36), (188, 102, 52), (226, 146, 86)]
BANANA_RAMP = [(128, 92, 22), (176, 134, 30), (218, 174, 42), (243, 208, 62), (252, 230, 112), (255, 246, 182)]
ROTTEN_RAMP = [(28, 20, 14), (44, 32, 20), (66, 46, 26), (92, 64, 34), (116, 84, 44), (140, 104, 58)]
GERM_RAMP = [(18, 76, 46), (30, 116, 66), (52, 160, 88), (90, 204, 112), (150, 236, 150), (210, 255, 200)]
DRY_RAMP = [(52, 44, 36), (74, 62, 48), (98, 84, 62), (122, 106, 78), (146, 130, 98), (170, 154, 120)]
WATER_RAMP = [(14, 70, 120), (24, 110, 170), (40, 150, 210), (80, 196, 236), (150, 230, 252), (225, 252, 255)]
HONEY_RAMP = [(110, 50, 8), (156, 78, 12), (198, 112, 20), (232, 150, 34), (250, 190, 70), (255, 228, 140)]
GLASS_RAMP = [(40, 60, 92), (56, 82, 122), (74, 106, 150), (98, 136, 180), (140, 176, 214), (200, 226, 246)]
SKIN_RAMP = [(120, 76, 50), (156, 102, 70), (190, 132, 94), (218, 162, 120), (236, 188, 148), (248, 214, 180)]
SPONGE_RAMP = [(150, 112, 20), (192, 150, 30), (226, 186, 46), (246, 212, 70), (252, 232, 120), (255, 246, 180)]


def _pick(l: np.ndarray, ramp) -> np.ndarray:
    v = np.clip(l * 0.5 + 0.5, 0, 0.999) ** 0.85
    return np.array(ramp, np.uint8)[(v * len(ramp)).astype(int)]


def _outline(c: np.ndarray, colour=INK) -> np.ndarray:
    a = c[..., 3] > 0
    p = np.pad(a, 1)
    nb = p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    c[nb & ~a] = (*colour, 255)
    return c


def _img(c: np.ndarray) -> Image.Image:
    return Image.fromarray(c, "RGBA")


def _blob(rx: float, ry: float, ramp, taper: float = 0.0, pad: int = 3):
    w, h = int(2 * rx) + 2 * pad, int(2 * ry) + 2 * pad
    c = np.zeros((h, w, 4), np.uint8)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) + 0.5
    cx, cy = w / 2, h / 2
    k = 1 - taper * np.clip((cy - yy) / ry, 0, 1)
    nx, ny = (xx - cx) / (rx * k), (yy - cy) / ry
    r2 = nx ** 2 + ny ** 2
    m = r2 <= 1
    nz = np.sqrt(np.clip(1 - r2, 0, 1))
    l = nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]
    c[m, :3] = _pick(l, ramp)[m]
    c[m, 3] = 255
    return c, m, l, (cx, cy)


def paste(img: Image.Image, sprite: Image.Image, cx: float, cy: float) -> None:
    img.paste(sprite, (int(round(cx - sprite.width / 2)), int(round(cy - sprite.height / 2))), sprite)


# ------------------------------------------------------------------- the date -----------
@lru_cache(maxsize=16)
def date(size: int = 1) -> Image.Image:
    rx, ry = 12 * size, 20 * size
    c, m, l, (cx, cy) = _blob(rx, ry, DATE_RAMP, taper=0.22, pad=4 + 3 * size)
    h, w = m.shape
    dark = np.array(DATE_RAMP[1], np.uint8)
    for k, (ox, amp, ph) in enumerate(((-0.45, 0.18, 0.0), (-0.1, 0.12, 1.3), (0.3, 0.16, 2.1), (0.55, 0.1, 0.7))):
        for yi in range(int(cy - ry * 0.75), int(cy + ry * 0.8)):        # long soft wrinkles
            t = (yi - cy) / ry
            x = cx + rx * (ox + amp * math.sin(t * 3.2 + ph)) * (1 - 0.22 * max(0, -t))
            xi = int(x)
            if 0 <= xi < w and m[yi, xi] and (yi + k) % 5:
                c[yi, xi, :3] = dark if l[yi, xi] < 0.45 else DATE_RAMP[2]
    hx, hy = int(cx - rx * 0.42), int(cy - ry * 0.42)                  # hard highlight
    for dy in range(-2 * size, 3 * size):
        for dx in range(-size, size + 1):
            if abs(dx) + abs(dy) * 0.5 <= 1.6 * size and m[hy + dy, hx + dx]:
                c[hy + dy, hx + dx, :3] = (250, 206, 160)
    c[hy - size, hx, :3] = (255, 240, 214)
    cap_y = int(cy - ry) + 1                                            # the calyx cap
    for dy in range(-2 * size, 2 * size + 1):
        half = int((3.2 - abs(dy) * 0.5) * size)
        for dx in range(-half, half + 1):
            yy, xx = cap_y + dy - size, int(cx + dx)
            if 0 <= yy < h and 0 <= xx < w:
                shade = 2 if dx < 0 else 1
                c[yy, xx] = (*[(200, 168, 112), (170, 136, 86), (136, 104, 64)][shade - 1 if dy > 0 else 0], 255)
    return _img(_outline(c))


# ------------------------------------------------------------------- the banana ---------
@lru_cache(maxsize=40)
def banana(size: int = 1, age_step: int = 0) -> Image.Image:
    """age_step 0..20: fresh yellow -> brown spots -> black."""
    age = age_step / 20
    R, hw0 = 30 * size, 8 * size
    w, h = int(2 * R + 4 * hw0), int(R + 3 * hw0)
    c = np.zeros((h, w, 4), np.uint8)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) + 0.5
    ax, ay = w / 2, h - R - 1.6 * hw0 - R * 0.0                       # arc centre (above)
    ay = -R * 0.15
    dx, dy = xx - ax, yy - ay
    r = np.hypot(dx, dy)
    th = np.degrees(np.arctan2(dy, dx))
    t0, t1 = 22, 158
    s = (th - t0) / (t1 - t0)
    hw = hw0 * np.clip(np.sin(np.pi * np.clip(s, 0, 1)), 0, 1) ** 0.55
    u = (r - R) / np.maximum(hw, 0.01)
    m = (s >= 0) & (s <= 1) & (np.abs(u) <= 1) & (hw > 0.6)
    ux, uy = dx / np.maximum(r, 1e-3), dy / np.maximum(r, 1e-3)
    nz = np.sqrt(np.clip(1 - u ** 2, 0, 1))
    l = (ux * u) * LIGHT[0] + (uy * u) * LIGHT[1] + nz * LIGHT[2]
    k1 = min(1.0, age * 1.6)
    k2 = max(0.0, (age - 0.6) / 0.4)
    ramp = [tuple(int(a + (b - a) * k1 * 0.55) for a, b in zip(y, o)) for y, o in zip(BANANA_RAMP, ROTTEN_RAMP)]
    ramp = [tuple(int(a + (b - a) * k2) for a, b in zip(y, o)) for y, o in zip(ramp, ROTTEN_RAMP)]
    c[m, :3] = _pick(l, ramp)[m]
    c[m, 3] = 255
    ridge = m & (np.abs(u + 0.35) < 0.09)
    c[ridge, :3] = ramp[2]
    tips = m & ((s < 0.06) | (s > 0.93))
    c[tips, :3] = (60, 44, 24)
    if age > 0.08:                                                      # brown spots grow
        g = np.random.default_rng(7)
        for _ in range(int(age * 40)):
            ss, uu = g.uniform(0.1, 0.9), g.uniform(-0.6, 0.6)
            ang = math.radians(t0 + (t1 - t0) * ss)
            px = ax + (R + uu * hw0) * math.cos(ang)
            py = ay + (R + uu * hw0) * math.sin(ang)
            rad = g.uniform(0.6, 1.6) * size * (0.6 + age)
            spot = m & ((xx - px) ** 2 + (yy - py) ** 2 <= rad ** 2)
            c[spot, :3] = (54, 36, 20)
    stem_a = math.radians(t1)                                           # stem on the right end
    sx, sy = ax + R * math.cos(math.radians(t0)), ay + R * math.sin(math.radians(t0))
    for k in range(int(5 * size)):
        x, y = int(sx + k * 0.8), int(sy - k * 0.9)
        if 0 <= y < h and 0 <= x < w:
            sz = max(1, int(size))
            c[max(0, y - sz):y + 1, max(0, x - sz):x + 1] = (96, 76, 40, 255)
    _ = stem_a
    return _img(_outline(c))


# ------------------------------------------------------------------- germs --------------
@lru_cache(maxsize=60)
def germ(size: int = 1, dry_step: int = 0, frame: int = 0) -> Image.Image:
    dry = dry_step / 10
    r = (9 - 3.5 * dry) * size
    ramp = [tuple(int(a + (b - a) * dry) for a, b in zip(g, d)) for g, d in zip(GERM_RAMP, DRY_RAMP)]
    pad = int(6 * size)
    c, m, l, (cx, cy) = _blob(r, r * (0.92 - 0.12 * dry), ramp, pad=pad)
    h, w = m.shape
    yy, xx = np.mgrid[0:h, 0:w]
    if dry > 0.3:                                                       # wrinkles when dry
        for k in range(3):
            line = m & (np.abs((yy - cy) - (xx - cx) * (0.6 - 0.5 * k) - (k - 1) * r * 0.4) < 0.6)
            c[line, :3] = ramp[1]
    for k in range(10):                                                 # hairs, waving
        a = k * math.pi / 5 + frame * 0.35
        for q in range(int(3 * size)):
            rr = r + 1 + q
            x = int(cx + rr * math.cos(a + 0.15 * math.sin(frame + q)))
            y = int(cy + rr * math.sin(a + 0.15 * math.sin(frame + q)) * 0.92)
            if 0 <= x < w and 0 <= y < h and not m[y, x]:
                c[y, x] = (*ramp[2], 255)
    ey = int(cy - r * 0.15)
    for ex in (int(cx - r * 0.38), int(cx + r * 0.38)):
        s = max(1, size)
        if dry > 0.6:
            for d in range(-s - 1, s + 2):
                for e in (d, -d):
                    c[ey + d, ex + e] = (*INK, 255)
        else:
            c[ey - s - 1:ey + s + 1, ex - s - 1:ex + s + 1] = (250, 250, 255, 255)
            c[ey - s // 2:ey + s // 2 + 1, ex:ex + s] = (*INK, 255)
            c[ey - s - 1, ex - s - 1] = (*INK, 255)
    my = int(cy + r * 0.4)                                              # mouth
    if dry < 0.6:
        for dx in range(-int(r * 0.25), int(r * 0.25) + 1):
            c[my + (1 if abs(dx) < r * 0.15 else 0), int(cx + dx)] = (*INK, 255)
    return _img(_outline(c))


# ------------------------------------------------------------------- small things -------
@lru_cache(maxsize=8)
def drop(size: int = 1) -> Image.Image:
    rx, ry = 4 * size, 7 * size
    c, m, l, (cx, cy) = _blob(rx, ry, WATER_RAMP, taper=0.97, pad=3 + size)
    hx, hy = int(cx - rx * 0.35), int(cy + ry * 0.05)
    s = max(1, size // 2)
    c[hy - size:hy + size, hx - s:hx + s] = (240, 255, 255, 255)
    return _img(_outline(c))


@lru_cache(maxsize=8)
def sugar(size: int = 1) -> Image.Image:
    s = 4 * size
    w, h = 4 * s + 4, 4 * s + 4
    c = np.zeros((h, w, 4), np.uint8)
    cx, cy = w // 2, h // 2
    for y in range(h):
        for x in range(w):
            X, Y = x - cx, y - cy
            top = abs(X) * 0.5 + abs(Y + s * 0.6) <= s * 0.9 and Y < 0
            if top:
                c[y, x] = (252, 252, 255, 255)
            elif abs(X) <= s * 1.55 and -s * 0.4 <= Y <= s * 1.4 - abs(X) * 0.5:
                c[y, x] = ((222, 222, 238, 255) if X < 0 else (180, 180, 210, 255))
    c[cy - s, cx - 1:cx + 1] = (255, 255, 255, 255)
    return _img(_outline(c))


def _cylinder(w: int, h: int, ramp, lid=None) -> np.ndarray:
    c = np.zeros((h + 4, w + 4, 4), np.uint8)
    for x in range(w):
        u = (x + 0.5) / w * 2 - 1
        nz = math.sqrt(max(0.0, 1 - u * u))
        l = u * LIGHT[0] + nz * LIGHT[2] + 0.1
        col = _pick(np.array([l]), ramp)[0]
        c[2:h + 2, x + 2, :3] = col
        c[2:h + 2, x + 2, 3] = 255
    if lid:
        for x in range(w + 2):
            u = (x + 0.5) / (w + 2) * 2 - 1
            l = u * LIGHT[0] + math.sqrt(max(0.0, 1 - u * u)) * LIGHT[2]
            c[0:max(4, h // 7), x + 1, :3] = _pick(np.array([l]), lid)[0]
            c[0:max(4, h // 7), x + 1, 3] = 255
    return c


LID_RED = [(90, 24, 30), (130, 36, 44), (170, 50, 60), (206, 70, 80), (232, 110, 116), (250, 160, 160)]
LID_BROWN = [(60, 34, 20), (86, 50, 28), (112, 68, 38), (140, 88, 50), (166, 110, 66), (190, 136, 86)]


@lru_cache(maxsize=4)
def jar(size: int = 1) -> Image.Image:
    w, h = 44 * size, 60 * size
    c = _cylinder(w, h, GLASS_RAMP, lid=LID_RED)
    x0, x1, y0, y1 = int(w * 0.18), int(w * 0.9), int(h * 0.34), int(h * 0.72)
    c[y0:y1, x0:x1] = (238, 228, 198, 255)                              # label
    c[y0, x0:x1] = c[y1 - 1, x0:x1] = (*INK, 255)
    c[y0:y1, x0] = c[y0:y1, x1 - 1] = (*INK, 255)
    c[int(h * 0.2):int(h * 0.92), int(w * 0.1):int(w * 0.1) + size + 1, :3] = (210, 230, 250)   # shine
    return _img(_outline(c))


@lru_cache(maxsize=4)
def honey_jar(size: int = 1) -> Image.Image:
    w, h = 48 * size, 62 * size
    c = _cylinder(w, h, HONEY_RAMP, lid=LID_BROWN)
    c[int(h * 0.22):int(h * 0.92), int(w * 0.12):int(w * 0.12) + size + 1, :3] = (255, 236, 170)
    cy, cx, r = int(h * 0.55), int(w * 0.55), 9 * size                  # a hexagon tag
    for y in range(cy - r, cy + r):
        half = r - abs(y - cy) // 2
        c[y, cx - half:cx + half] = (250, 236, 200, 255)
    return _img(_outline(c))


@lru_cache(maxsize=80)
def sponge(width: int, height: int = 56) -> Image.Image:
    w, h = width, height
    c = np.zeros((h + 10, w + 10, 4), np.uint8)
    for y in range(h):
        for x in range(w):
            top = y < 8
            col = SPONGE_RAMP[5] if top else SPONGE_RAMP[3] if x < w - 8 else SPONGE_RAMP[2]
            c[y + 4, x + 4] = (*col, 255)
    g = np.random.default_rng(3)
    for _ in range(int(w * h / 40)):                                    # holes
        x, y = int(g.uniform(6, w + 2)), int(g.uniform(12, h + 2))
        r = g.uniform(1.2, 3.0) * min(1.0, w / 90 + 0.3)
        for yy in range(int(y - r), int(y + r) + 1):
            for xx in range(int(x - r), int(x + r) + 1):
                if (xx - x) ** 2 + (yy - y) ** 2 <= r * r and 4 <= xx < w + 4 and 4 <= yy < h + 4:
                    c[yy, xx, :3] = SPONGE_RAMP[0] if yy > y - r / 3 else SPONGE_RAMP[1]
    return _img(_outline(c))


@lru_cache(maxsize=4)
def hand(flip: bool = False) -> Image.Image:
    c, m, l, (cx, cy) = _blob(9, 15, SKIN_RAMP, pad=4)
    h, w = m.shape
    for k in range(3):                                                  # finger lines
        y = int(cy - 6 + k * 5)
        for x in range(int(cx - 6), int(cx + 6)):
            if m[y, x]:
                c[y, x, :3] = SKIN_RAMP[1]
    c[int(cy + 9):, :, :3] = np.where(m[int(cy + 9):, :, None], np.array((240, 238, 252), np.uint8), c[int(cy + 9):, :, :3])
    img = _img(_outline(c))
    return img.transpose(Image.FLIP_LEFT_RIGHT) if flip else img


@lru_cache(maxsize=4)
def palm(height: int = 120) -> Image.Image:
    w, h = 120, height + 40
    c = np.zeros((h, w, 4), np.uint8)
    cx, top = w // 2, 30
    for y in range(top, h):                                             # trunk with rings
        lean = int(3 * math.sin((y - top) / height * 2.2))
        half = 3 + (y - top) // 40
        for x in range(-half, half + 1):
            col = (120, 84, 56) if x < 0 else (90, 62, 42)
            if (y + (x > 0)) % 6 == 0:
                col = (64, 42, 30)
            c[y, cx + lean + x] = (*col, 255)
    greens = [(26, 74, 44), (38, 104, 58), (56, 138, 74), (90, 174, 96)]
    for k, a in enumerate((-170, -140, -110, -70, -40, -10, -155, -25)):
        ang = math.radians(a)
        for q in range(46):
            p = q / 46
            x = cx + q * math.cos(ang) * 0.95
            y = top + q * math.sin(ang) * 0.55 + (p ** 2) * 26
            for leaf in range(-3, 4):
                yy = int(y + leaf * (0.4 + p))
                xx = int(x)
                if 0 <= xx < w and 0 <= yy < h:
                    c[yy, xx] = (*greens[min(3, max(0, 2 - abs(leaf) // 2 + (1 if leaf < 0 else 0)))], 255)
    for k in range(7):                                                  # a bunch of dates
        x, y = cx + 4 + (k % 3) * 3, top + 8 + (k // 3) * 3
        c[y:y + 3, x:x + 2] = (*DATE_RAMP[4 if k % 2 else 3], 255)
    return _img(_outline(c))


def night(img: Image.Image, t: float, seed: int = 3, top: int = 70, bottom: int = 300) -> None:
    """Banded night sky (no noise) and stars: small ones and a few twinkling crosses."""
    w, h = img.size
    a = np.asarray(img).copy()
    bands = [(10, 9, 26), (13, 12, 33), (17, 15, 42), (22, 18, 52)]
    for i, col in enumerate(bands):
        a[int(h * i / len(bands) * 0.75):, :] = col
    g = np.random.default_rng(seed)
    for k in range(70):
        x, y = int(g.uniform(2, w - 3)), int(g.uniform(top, bottom))
        tw = 0.5 + 0.5 * math.sin(t * g.uniform(1.2, 3.5) + k)
        c = int(90 + 150 * tw)
        a[y, x] = (c, c, min(255, c + 30))
        if k % 9 == 0 and tw > 0.6:
            for d in (-1, 1):
                a[y + d, x] = a[y, x + d] = (c // 2, c // 2, c // 2 + 30)
    img.paste(Image.fromarray(a, "RGB"))


def table(img: Image.Image, y0: int) -> None:
    w, h = img.size
    a = np.asarray(img).copy()
    a[y0:, :] = (92, 58, 52)
    a[y0:y0 + 3, :] = (150, 102, 86)
    a[y0 + 3, :] = (60, 36, 34)
    for k, y in enumerate(range(y0 + 22, h, 22)):                       # planks and grain
        a[y, :] = (58, 34, 32)
        for x in range((k * 37) % 50, w, 50):
            a[y - 8:y - 6, x:x + 18] = (80, 50, 46)
    a[y0 + 4:y0 + 18, :] = np.clip(a[y0 + 4:y0 + 18, :].astype(int) + 10, 0, 255).astype(np.uint8)
    img.paste(Image.fromarray(a, "RGB"))


# ------------------------------------------------------------------- the Kaaba (simple cube) --
KISWA = {
    "black": [(12, 11, 16), (20, 18, 25), (28, 26, 34), (38, 36, 46)],
    "white": [(176, 170, 160), (204, 198, 188), (228, 224, 214), (246, 244, 236)],
    "red": [(92, 18, 22), (128, 30, 34), (164, 44, 48), (196, 70, 70)],
    "yellow": [(150, 110, 22), (190, 146, 34), (222, 182, 56), (244, 210, 96)],
    "green": [(18, 70, 40), (28, 98, 56), (40, 126, 72), (70, 158, 98)],
}
GOLD = [(120, 84, 24), (170, 124, 36), (214, 168, 64), (246, 210, 112)]


def _cloth(scheme: str, x: int, size: float):
    if scheme == "stripes":
        return KISWA["white"] if (x // max(2, int(3 * size))) % 2 else KISWA["red"]
    return KISWA.get(scheme, KISWA["black"])


@lru_cache(maxsize=24)
def kaaba(scheme: str = "black", size: float = 1, door: bool = True) -> Image.Image:
    """A plain cube standing for the Kaaba: front face, a darker side, a thin top, a marble
    base. 'black' carries the gold band and the gold door; 'stripes' is the striped Yemeni
    cloth (white and red); other schemes are one plain colour. No writing, no people."""
    fw, fh, sw, th = int(70 * size), int(76 * size), int(26 * size), max(3, int(9 * size))
    w, h = fw + sw + 6, fh + th + int(10 * size) + 4
    c = np.zeros((h, w, 4), np.uint8)
    x0, y0 = 2, th + 2
    size = max(size, 0.34)
    for x in range(fw):                                                # front face, soft folds
        ramp = _cloth(scheme, x, size)
        k = 3 if x < 3 * size else (1 if x % max(3, int(9 * size)) == 0 else 2)
        c[y0:y0 + fh, x0 + x] = (*ramp[k], 255)
    for x in range(sw):                                                # side face, darker
        ramp = _cloth(scheme, x, size)
        lift = int(x * th / sw)
        c[y0 - lift:y0 + fh - lift, x0 + fw + x] = (*ramp[1 if x % max(3, int(8 * size)) == 0 else 0], 255)
    for y in range(th):                                                # top face
        shift = int((th - y) * sw / th)
        ramp = _cloth(scheme if scheme != "stripes" else "white", 0, size)
        c[y0 - th + y, x0 + shift:x0 + fw + shift] = (*ramp[3], 255)
    if scheme == "black":                                              # the gold band and the door
        by, bh = y0 + int(fh * 0.24), max(2, int(6 * size))
        for y in range(by, by + bh):
            for x in range(fw):
                pat = (x + (y - by) * 2) % max(2, int(8 * size)) < max(1, int(4 * size))
                c[y, x0 + x] = (*GOLD[2 if pat else 1], 255)
            for x in range(sw):
                c[y - int(x * th / sw), x0 + fw + x] = (*GOLD[1 if (x // 3) % 2 else 0], 255)
        c[by, x0:x0 + fw] = (*GOLD[3], 255)
        c[by + bh - 1, x0:x0 + fw] = (*GOLD[0], 255)
        if door:
            dx0, dx1 = x0 + int(fw * 0.62), x0 + int(fw * 0.84)
            dy0, dy1 = y0 + int(fh * 0.40), y0 + fh - int(fh * 0.12)
            for y in range(dy0, dy1):
                for x in range(dx0, dx1):
                    edge = x in (dx0, dx1 - 1) or y in (dy0, dy1 - 1)
                    c[y, x] = (*(GOLD[0] if edge else GOLD[2 if (x + y) % 4 else 3]), 255)
    base = y0 + fh                                                     # marble base
    for y in range(base, base + max(2, int(4 * size))):
        col = (196, 196, 206) if y == base else (160, 160, 172)
        c[y, x0:x0 + fw + sw] = (*col, 255)
    return _img(_outline(c))


@lru_cache(maxsize=24)
def banner(phase: int) -> Image.Image:
    """A black banner on a pole, waving (phase 0..11)."""
    w, h = 104, 130
    c = np.zeros((h, w, 4), np.uint8)
    c[4:h - 2, 4:9] = (150, 120, 70, 255)                              # pole
    c[4:h - 2, 4:5] = (196, 164, 104, 255)
    c[0:6, 2:11] = (*GOLD[3], 255)
    for x in range(78):
        wave = math.sin(x / 10 + phase * math.pi / 6)
        dy = int(round(5 * wave * (x / 78)))
        for y in range(50):
            shade = 1 if wave > 0 else 0
            c[10 + y + dy, 9 + x] = (*KISWA["black"][shade + (1 if y < 4 else 0)], 255)
    return _img(_outline(c))


@lru_cache(maxsize=8)
def spool(kind: str = "gold") -> Image.Image:
    """A thread spool: wooden ends and wound thread (gold / silver), or a black silk roll."""
    ramps = {"gold": GOLD + [(255, 236, 170)], "silver": [(110, 112, 126), (150, 152, 168), (190, 192, 206), (226, 228, 238), (250, 250, 255)],
             "silk": [(10, 9, 14), (20, 18, 26), (32, 30, 40), (48, 46, 58), (70, 68, 82)]}
    ramp = ramps[kind]
    w, h = 40, 46
    c = np.zeros((h, w, 4), np.uint8)
    for x in range(4, w - 4):
        u = (x - 4) / (w - 9) * 2 - 1
        l = u * LIGHT[0] + math.sqrt(max(0.0, 1 - u * u)) * LIGHT[2]
        col = _pick(np.array([l]), ramp)[0]
        for y in range(6, h - 6):
            c[y, x] = (*(col if (y + (x // 6)) % 4 else tuple(max(0, v - 18) for v in col)), 255)
    if kind != "silk":
        for y in list(range(1, 6)) + list(range(h - 6, h - 1)):
            c[y, 1:w - 1] = (150, 104, 60, 255)
            c[y, 1:6] = (182, 132, 80, 255)
    return _img(_outline(c))


@lru_cache(maxsize=4)
def worker() -> Image.Image:
    """A craftsman seen from behind (no face): red-and-white shemagh, white thobe."""
    rows = ["..RRR..", ".RWRWR.", "RWRWRWR", ".RRRRR.", ".WWWWW.", "WWWWWWW", "WWWWWWW",
            ".WWWWW.", ".WWWWW.", ".WWWWW.", ".W...W."]
    col = {"R": (206, 52, 70), "W": (240, 238, 250)}
    c = np.zeros((len(rows) + 2, 9, 4), np.uint8)
    for r, row in enumerate(rows):
        for k, ch in enumerate(row):
            if ch != ".":
                c[r + 1, k + 1] = (*col[ch], 255)
    return _img(_outline(c))


@lru_cache(maxsize=24)
def building(floors: int, fh: int = 15, w: int = 50) -> Image.Image:
    h = floors * fh + 6
    c = np.zeros((h + 4, w + 4, 4), np.uint8)
    for f in range(floors):
        y0 = h - (f + 1) * fh + 2
        c[y0:y0 + fh, 2:w + 2] = (84, 76, 128, 255)
        c[y0, 2:w + 2] = (120, 112, 170, 255)
        for k, wx in enumerate(range(7, w - 4, 12)):
            c[y0 + fh // 4:y0 + fh // 4 + max(4, fh // 2), wx:wx + 6] = (255, 214, 110, 255) if (f + k) % 3 else (40, 36, 72, 255)
    return _img(_outline(c))
