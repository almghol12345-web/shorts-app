"""Mariana Trench Short in the paper-and-marker look (20 Dec): Everest sinking out of sight, a globe
with the trench marked in red, the airliner compared with the depth, cold and dark, the weight of 50
jumbo jets, the translucent snailfish, Trieste's dive in 1960 and the plastic bag at the bottom.
Depth shots are drawn to scale on a ruler; the globe uses Natural Earth land (data/maps/world.json).

    python scripts/paper_mariana.py narration.m4a out.mp4
    python scripts/paper_mariana.py - out.mp4          (no voice, 3.2 s a line)
"""
import json
import math
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

import map_riyadh as K  # noqa: E402
from shorts import paper as M  # noqa: E402
from shorts import sketch as S  # noqa: E402
from shorts.cards import arabic_amount  # noqa: E402

TOPIC = "mariana trench 2"
W, H, SS = M.W, M.H, M.SS
RED, INK = M.RED, M.INK
DEEP = (14, 22, 46)
ROCK = (120, 104, 90)
ROCK_D = (92, 80, 70)
SNOW = (248, 248, 250)
PALE = (236, 200, 196)
CHALLENGER = (142.2, 11.35)
TRENCH = [(142.2, 11.35), (143.6, 11.6), (145.0, 12.4), (146.4, 13.6), (147.3, 15.4), (147.7, 17.5),
          (147.6, 19.6), (147.0, 21.6), (146.2, 23.4), (145.3, 24.8)]


@lru_cache(maxsize=2)
def sheet(night: bool = False) -> Image.Image:
    return M.paper(W, H, M.NIGHT if night else M.PAPER, seed=141 if night else 140, grain=0.7 if night else 1.0)


def mix(a, b, q):
    q = min(1.0, max(0.0, q))
    return tuple(int(a[i] + (b[i] - a[i]) * q) for i in range(3))


def water(over, d, top, t, bottom=3840, dark_at=None, seed=0, waves=True):
    """Water from `top` down, getting darker with depth, with marine snow drifting down."""
    dark_at = dark_at or bottom
    n = 48
    for i in range(n):
        y0 = top + (bottom - top) * i / n
        y1 = top + (bottom - top) * (i + 1) / n + 1
        d.rectangle((0, y0, W * 2, y1), fill=mix(S.SEA_B, DEEP, ((y0 - top) / max(1, dark_at - top)) ** 0.8) + (255,))
    if waves:
        pts = [(x, top + 12 * math.sin(x / 95 + t * 1.6 + seed)) for x in range(-40, W * 2 + 80, 30)]
        d.polygon(pts + [(W * 2 + 80, top + 30), (-40, top + 30)], fill=S.SEA_B + (255,))
        d.line(pts, fill=INK, width=5, joint="curve")
    rng = np.random.default_rng(60 + seed)
    L, d = lay()
    for i in range(90):                                          # marine snow
        x0, y0 = rng.uniform(0, W * 2), rng.uniform(top + 200, bottom)
        y = top + 200 + (y0 - top - 200 + t * 30) % max(1, bottom - top - 200)
        x = x0 + 12 * math.sin(t + i)
        r = rng.uniform(2, 5)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(220, 230, 240, int(90 + 80 * ((y - top) / (bottom - top)))))
    over.alpha_composite(L)


def sky(d, t, y1):
    d.rectangle((0, 0, W * 2, y1), fill=(222, 234, 240, 255))
    S.sun(d, 1780, 820, 90, t)
    S.cloud(d, 360 + 22 * t, 860, 1.0)
    S.cloud(d, 1200 + 14 * t, 1040, 0.7)


def seabed(over, d, rim, bottom, x_rim=(520, 1640), x_bot=(860, 1300), t=0.0):
    """The ocean floor with the trench cut into it, sketched rock with hatching."""
    low = max(bottom + 900, 3900)
    left = [(-40, rim), (x_rim[0] - 120, rim + 10), (x_rim[0], rim + 40), (x_rim[0] + 120, rim + 400),
            (x_bot[0], bottom - 60), (x_bot[0] + 60, bottom), (W, bottom + 12), (W, low), (-40, low)]
    right = [(W * 2 + 40, rim), (x_rim[1] + 120, rim + 10), (x_rim[1], rim + 40), (x_rim[1] - 120, rim + 420),
             (x_bot[1], bottom - 60), (x_bot[1] - 60, bottom), (W, bottom + 12), (W, low), (W * 2 + 40, low)]
    for poly, col in ((left, ROCK), (right, ROCK_D)):
        d.polygon(poly, fill=col + (255,))
        S.hatch(over, poly, spacing=30, angle=-0.8, colour=(40, 30, 24, 90), width=3)
        d.line(poly[:7], fill=INK, width=7, joint="curve")
    d.rectangle((x_bot[0] + 60, bottom + 4, x_bot[1] - 60, bottom + 40), fill=(150, 140, 120, 255))     # the soft ooze


def ruler(d, x, y_top, y_bot, km_top, km_bot, every=2, colour=INK, side=1):
    """A vertical depth ruler with km marks; km values grow downward."""
    d.line((x, y_top, x, y_bot), fill=colour, width=6)
    per = (y_bot - y_top) / (km_bot - km_top)
    for k in range(int(math.ceil(km_top)), int(km_bot) + 1):
        y = y_top + (k - km_top) * per
        L = 50 if k % every == 0 else 26
        d.line((x, y, x + side * L, y), fill=colour, width=5)
        if k % every == 0:
            M.text(d, (x + side * (L + 70), y), arabic_amount(abs(k)), M.number_font(56), colour)


def everest(over, d, cx, base, h, wbase):
    """A sketched mountain with a snow cap and a little flag on top."""
    peak = (cx, base - h)
    poly = [(cx - wbase / 2, base), (cx - wbase * 0.28, base - h * 0.45), (cx - wbase * 0.12, base - h * 0.72), peak,
            (cx + wbase * 0.10, base - h * 0.78), (cx + wbase * 0.3, base - h * 0.5), (cx + wbase / 2, base)]
    d.polygon(poly, fill=(150, 140, 132, 255))
    S.hatch(over, poly[3:] + [(cx, base)], spacing=24, angle=-1.1, colour=(50, 40, 34, 110), width=3)
    cap = [(cx - wbase * 0.16, base - h * 0.66), peak, (cx + wbase * 0.13, base - h * 0.72), (cx + wbase * 0.05, base - h * 0.66),
           (cx - wbase * 0.02, base - h * 0.70), (cx - wbase * 0.08, base - h * 0.64)]
    d.polygon(cap, fill=SNOW + (255,))
    d.line(poly + [poly[0]], fill=INK, width=7, joint="curve")
    d.line((peak[0], peak[1], peak[0], peak[1] - 120), fill=INK, width=5)
    d.polygon([(peak[0], peak[1] - 120), (peak[0] + 80, peak[1] - 98), (peak[0], peak[1] - 76)], fill=RED + (255,))


def bracket(d, x, y0, y1, k=1.0, colour=RED, w=10):
    if k <= 0:
        return
    y1 = y0 + (y1 - y0) * k
    d.line((x, y0, x, y1), fill=colour + (240,), width=w)
    for y in (y0, y1):
        d.line((x - 40, y, x + 40, y), fill=colour + (240,), width=w)


def canvas():
    return K.canvas()


def lay():
    """A clear layer for see-through things (light, snow, the bag, the fish); composite it onto the overlay.
    Pillow replaces RGBA pixels instead of blending them, so translucent shapes need their own layer."""
    im = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


# ------------------------------------------------------------------ shots ------------------
SURF, PXKM = 1150, 165                      # the to-scale cross-section: surface y and px per km
BOTTOM = SURF + 10.935 * PXKM


def s_hook(span):
    def f(t):
        over, d = canvas()
        sky(d, t, SURF)
        water(over, d, SURF, t, bottom=3400)
        k = M.ease((t - 0.2) / (span * 0.5))
        drop = (1 - k) * 2100
        h = 8.849 * PXKM
        everest(over, d, 1080, BOTTOM + 20 - drop, h, 900)
        if 0.05 < k < 0.7:                                       # splash as it goes through the surface
            for i in range(7):
                a = math.pi * (0.15 + 0.7 * i / 6)
                L = 160 * math.sin(k / 0.7 * math.pi)
                d.line((1080 + 400 * math.cos(a) * (i - 3) / 3, SURF, 1080 + (420 + L) * math.cos(a) * (i - 3) / 3,
                        SURF - L * math.sin(a)), fill=(255, 255, 255, 220), width=12)
        seabed(over, d, SURF + 6.0 * PXKM, BOTTOM, t=t)
        q = (t - span * 0.55) / 0.6
        top_peak = BOTTOM + 20 - h
        bracket(d, 1640, SURF, top_peak, q)
        K.write(over, 1880, (SURF + top_peak) / 2, "٢ كيلو", 130, (q - 0.5) / 0.5, RED, font="number")
        K.write(over, 400, SURF - 260, "إيفرست", 160, (t - 0.1) / 0.4, INK)
        return K.finish(sheet(), over)
    return f


@lru_cache(maxsize=1)
def land_mask() -> np.ndarray | None:
    """Equirectangular land mask, 0.25 degree cells (None if world.json is missing)."""
    p = M.MAPS / "world.json"
    if not p.exists():
        return None
    w, h = 1440, 720
    im = Image.new("L", (w, h), 0)
    dr = ImageDraw.Draw(im)
    for f in json.loads(p.read_text())["features"]:
        for ring in M._rings(f["geometry"]):
            dr.polygon([((lon + 180) * 4, (90 - lat) * 4) for lon, lat in ring], fill=255)
    return np.asarray(im) > 0


def ortho(lon, lat, lon0, lat0, R):
    lo, la, lo0, la0 = map(math.radians, (lon, lat, lon0, lat0))
    x = R * math.cos(la) * math.sin(lo - lo0)
    y = R * (math.cos(la0) * math.sin(la) - math.sin(la0) * math.cos(la) * math.cos(lo - lo0))
    return x, -y


@lru_cache(maxsize=2)
def globe(lon0: float = 140.0, lat0: float = 14.0, R: int = 760) -> Image.Image:
    """An ink-and-watercolour globe: blue sea, paper land with an ink coastline, faint grid."""
    size = 2 * R + 40
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    x, y = (xx - size / 2) / R, -(yy - size / 2) / R
    rho = np.sqrt(x * x + y * y)
    inside = rho <= 1
    c = np.arcsin(np.clip(rho, 0, 1))
    la0, lo0 = math.radians(lat0), math.radians(lon0)
    with np.errstate(invalid="ignore", divide="ignore"):
        lat = np.arcsin(np.cos(c) * math.sin(la0) + np.where(rho > 0, y * np.sin(c) * math.cos(la0) / rho, 0))
        lon = lo0 + np.arctan2(x * np.sin(c), rho * np.cos(c) * math.cos(la0) - y * np.sin(c) * math.sin(la0))
    latd, lond = np.degrees(lat), (np.degrees(lon) + 540) % 360 - 180
    mask = land_mask()
    land = np.zeros_like(inside)
    if mask is not None:
        iy = np.clip(((90 - latd) * 4).astype(int), 0, 719)
        ix = np.clip(((lond + 180) * 4).astype(int), 0, 1439)
        land = mask[iy, ix] & inside
    img = np.zeros((size, size, 4), np.uint8)
    shade = (0.75 + 0.25 * np.sqrt(np.clip(1 - rho ** 2, 0, 1)))[..., None]
    img[..., :3] = np.where(land[..., None], np.array((232, 214, 170)) * shade, np.array(S.SEA_B) * shade).astype(np.uint8)
    img[..., 3] = np.where(inside, 255, 0)
    g = (np.abs((latd + 90) % 15 - 7.5) > 7.2) | (np.abs((lond + 180) % 15 - 7.5) > 7.2)
    img[g & inside, :3] = (img[g & inside, :3] * 0.85).astype(np.uint8)
    out = Image.fromarray(img, "RGBA")
    lm = Image.fromarray((land * 255).astype(np.uint8))
    coast = np.asarray(lm.filter(ImageFilter.MaxFilter(5))).astype(int) - np.asarray(lm.filter(ImageFilter.MinFilter(3))).astype(int)
    a = np.asarray(out).copy()
    a[coast > 0, :3] = (70, 58, 48)
    out = Image.fromarray(a, "RGBA")
    ImageDraw.Draw(out).ellipse((20, 20, size - 20, size - 20), outline=INK, width=10)
    return out


def s_globe(span):
    def f(t):
        over, d = canvas()
        R = 760
        g = globe(140.0, 14.0, R)
        gx, gy = W - g.width // 2, 1650 - g.height // 2
        over.alpha_composite(g, (gx, gy))
        cx, cy = gx + g.width / 2, gy + g.height / 2
        pts = [(cx + px, cy + py) for px, py in (ortho(lon, lat, 140.0, 14.0, R) for lon, lat in TRENCH)]
        M.stroke(d, M.wobble(pts, 4, 3), (t - 0.2) / 0.9, 22)
        px, py = pts[0]
        M.pin(d, px, py, (t - 0.9) / 0.5, s=1.8)
        K.write(over, px + 330, py + 150, "ماريانا", 150, (t - 1.0) / 0.4)
        k = M.ease((t - 0.6) / (span * 0.7))
        K.write(over, W, 2780, f"{arabic_amount(int(10935 * k)).replace('،', '')} متر", 200, 1.0 if k > 0 else 0, RED,
                font="number")
        return K.finish(sheet(), over)
    return f


def jet(d, x, y, s, colour=(236, 238, 242), facing=1, line=INK):
    """A side-view airliner, s ~ length in px."""
    fx = facing
    body = [(x - fx * 0.5 * s, y), (x - fx * 0.42 * s, y - 0.06 * s), (x + fx * 0.38 * s, y - 0.06 * s),
            (x + fx * 0.5 * s, y + 0.0 * s), (x + fx * 0.40 * s, y + 0.05 * s), (x - fx * 0.44 * s, y + 0.05 * s)]
    d.polygon([(x - fx * 0.40 * s, y - 0.04 * s), (x - fx * 0.52 * s, y - 0.22 * s), (x - fx * 0.46 * s, y - 0.22 * s),
               (x - fx * 0.30 * s, y - 0.04 * s)], fill=colour + (255,), outline=line)
    d.polygon(body, fill=colour + (255,), outline=line)
    d.polygon([(x - fx * 0.05 * s, y + 0.02 * s), (x - fx * 0.22 * s, y + 0.2 * s), (x - fx * 0.12 * s, y + 0.2 * s),
               (x + fx * 0.12 * s, y + 0.02 * s)], fill=(210, 214, 222, 255), outline=line)
    for i in range(6):
        wx = x + fx * (0.25 - i * 0.08) * s
        d.ellipse((wx - 0.012 * s, y - 0.035 * s, wx + 0.012 * s, y - 0.01 * s), fill=(80, 120, 170, 255))


def s_plane(span):
    def f(t):
        over, d = canvas()
        px = 110                                                  # px per km here: 10 km up and 11 km down
        surf = 700 + 10 * px
        bot = surf + 10.935 * px
        d.rectangle((0, 0, W * 2, surf), fill=(222, 234, 240, 255))
        S.cloud(d, 400 + 20 * t, 1200, 0.9)
        S.cloud(d, 1500 + 12 * t, 1450, 0.7)
        water(over, d, surf, t, bottom=3400)
        seabed(over, d, surf + 6.0 * px, bot, x_rim=(700, 1700), x_bot=(1000, 1360), t=t)
        jet(d, 1180 + 30 * math.sin(t), 760, 520)
        ruler(d, 320, 760, surf, -10, 0, every=5)
        ruler(d, 320, surf, bot, 0, 10.935, every=5)
        k = M.ease((t - 0.4) / (span * 0.6))
        gy = surf + (surf - 760) * k                               # the same 10 km, mirrored below the surface
        for y in np.arange(surf + 30, gy, 60):
            d.line((1180, y, 1180, y + 30), fill=RED + (230,), width=10)
        if k > 0:
            jet(d, 1180, gy, 520, colour=(236, 238, 242), line=RED)
        q = (t - span * 0.75) / 0.4
        bracket(d, 1560, gy, bot, q)
        K.write(over, 640, bot - 40, "ما يوصل!", 140, (q - 0.3) / 0.5)
        K.write(over, 640, 900, "١٠ كيلو", 130, (t - 0.2) / 0.4, INK, font="number")
        return K.finish(sheet(), over)
    return f


def fridge(d, x, y, s, k):
    d.rounded_rectangle((x - 0.3 * s, y - 0.5 * s, x + 0.3 * s, y + 0.5 * s), int(0.05 * s), fill=(246, 248, 250, 255),
                        outline=INK, width=8)
    d.line((x - 0.3 * s, y - 0.12 * s, x + 0.3 * s, y - 0.12 * s), fill=INK, width=6)
    for yy in (y - 0.3 * s, y + 0.1 * s):
        d.rounded_rectangle((x + 0.2 * s, yy, x + 0.24 * s, yy + 0.16 * s), 8, fill=(170, 170, 176, 255))
    for i in range(int(8 * k)):                                  # frost sparkles
        a = i * 2.3
        cx, cy = x + 0.2 * s * math.cos(a), y - 0.32 * s + 0.1 * s * math.sin(a * 1.7)
        for b in range(3):
            ang = b * math.pi / 3
            d.line((cx - 18 * math.cos(ang), cy - 18 * math.sin(ang), cx + 18 * math.cos(ang), cy + 18 * math.sin(ang)),
                   fill=(120, 170, 220, 255), width=4)


def s_cold(span):
    def f(t):
        over, d = canvas()
        water(over, d, 560, t, bottom=3200, dark_at=1500, waves=False)
        k = M.ease((t - 0.1) / (span * 0.6))
        lyr, dl = lay()
        for i in range(7):                                       # sunbeams that die out
            x = 300 + i * 260 + 40 * math.sin(t + i)
            L = 300 + 900 * (1 - k)
            dl.polygon([(x - 40, 560), (x + 40, 560), (x + 90, 560 + L), (x - 10, 560 + L)], fill=(255, 250, 220, int(70 * (1 - k * 0.8))))
        over.alpha_composite(lyr)
        K.write(over, W, 1200, "ظلام", 230, (t - 0.3) / 0.4, (235, 235, 240))
        fridge(d, 760, 2250, 900, k)
        tx, ty0, ty1 = 1560, 1750, 2650                          # thermometer down to 4
        d.rounded_rectangle((tx - 50, ty0, tx + 50, ty1), 50, fill=(252, 252, 252, 255), outline=INK, width=7)
        d.ellipse((tx - 95, ty1 - 50, tx + 95, ty1 + 140), fill=(80, 140, 220, 255), outline=INK, width=7)
        level = ty0 + 80 + (ty1 - ty0 - 140) * (0.25 + 0.65 * k)
        d.rectangle((tx - 24, level, tx + 24, ty1 + 20), fill=(80, 140, 220, 255))
        K.write(over, 1820, level, "٤°", 170, (t - 0.5) / 0.4, (235, 235, 240), font="number")
        return K.finish(sheet(True), over)
    return f


def s_pressure(span):
    def f(t):
        over, d = canvas()
        water(over, d, 560, t, bottom=3300, dark_at=1200, waves=False)
        base = 2820
        cx = W
        d.ellipse((cx - 120, base - 120, cx + 120, base + 120), fill=(240, 240, 236, 255), outline=INK, width=10)  # a little sphere
        d.ellipse((cx - 50, base - 50, cx + 50, base + 50), fill=(255, 220, 120, 255), outline=INK, width=6)
        n = int(min(50, max(0, (t - 0.2) / (span * 0.75) * 50)))
        for i in range(n):                                       # 50 jumbo jets piling up
            r_, c_ = divmod(i, 5)
            x = cx - 640 + c_ * 320 + (r_ % 2) * 60
            y = base - 200 - r_ * 140
            jet(d, x, y, 300, facing=1 if r_ % 2 else -1)
        K.count(over, 1700, 900, n, 240, (255, 236, 160))
        K.write(over, 1100, 900, "جامبو", 190, 1.0 if n else 0, (235, 235, 240))
        return K.finish(sheet(True), over)
    return f


def s_myth(span):
    def f(t):
        over, d = canvas()
        water(over, d, 560, t, bottom=3300, dark_at=900, waves=False, seed=2)
        K.write(over, W, 1500, "مستحيل؟", 220, (t - 0.2) / 0.4, (235, 235, 240))
        q = (t - span * 0.5) / 0.35
        if q > 0:
            for o in (-1, 1):
                L = 380 * min(1, q)
                M.stroke(d, M.wobble([(W - L, 1500 - L * 0.5 * o), (W + L, 1500 + L * 0.5 * o)], 9 + o, 4), 1, 28)
            K.write(over, W, 2300, "لا!", 340, (q - 0.4) / 0.4)
        for i in range(3):                                       # glints of eyes in the dark
            a = int(255 * max(0.0, math.sin(t * 2 + i * 2)))
            x, y = 400 + i * 640, 2700 + 80 * math.sin(i)
            for dx in (-22, 22):
                d.ellipse((x + dx - 9, y - 9, x + dx + 9, y + 9), fill=mix(DEEP, (255, 250, 200), a / 255) + (255,))
        return K.finish(sheet(True), over)
    return f


def lamp(over, x, y, ang, L=1600, spread=0.28, a=70):
    """A soft cone of light, brighter near the lamp (two see-through cones, one inside the other)."""
    for q in (1.0, 0.5):
        lyr, d = lay()
        Lq = L * q
        p1 = (x + Lq * math.cos(ang - spread * q), y + Lq * math.sin(ang - spread * q))
        p2 = (x + Lq * math.cos(ang + spread * q), y + Lq * math.sin(ang + spread * q))
        d.polygon([(x, y), p1, p2], fill=(255, 248, 200, int(a * 0.8)))
        over.alpha_composite(lyr)


def trieste(d, x, y, s, t=0.0):
    """The bathyscaphe: a long float with a small crew sphere under it."""
    d.rounded_rectangle((x - 0.5 * s, y - 0.14 * s, x + 0.5 * s, y + 0.14 * s), int(0.14 * s), fill=(214, 216, 220, 255),
                        outline=INK, width=8)
    d.rectangle((x - 0.08 * s, y - 0.24 * s, x + 0.08 * s, y - 0.14 * s), fill=(214, 216, 220, 255), outline=INK, width=6)
    for k in range(-3, 4):
        d.line((x + k * 0.12 * s, y - 0.13 * s, x + k * 0.12 * s, y + 0.13 * s), fill=(160, 160, 168), width=3)
    d.line((x, y + 0.14 * s, x, y + 0.2 * s), fill=INK, width=8)
    r = 0.13 * s
    d.ellipse((x - r, y + 0.2 * s, x + r, y + 0.2 * s + 2 * r), fill=(190, 192, 198, 255), outline=INK, width=8)
    d.ellipse((x - r * 0.35, y + 0.2 * s + r * 0.7, x + r * 0.35, y + 0.2 * s + r * 1.4), fill=(255, 220, 120, 255),
              outline=INK, width=5)


def snailfish(d, x, y, s, t, facing=-1):
    """The Mariana snailfish: small, pale pink and see-through, a soft tadpole body."""
    fx = facing
    wig = 0.06 * math.sin(t * 6 + x)
    head = (x - 0.3 * s, y - 0.18 * s, x + 0.1 * s, y + 0.2 * s) if fx < 0 else (x - 0.1 * s, y - 0.18 * s, x + 0.3 * s, y + 0.2 * s)
    tail = [(x + fx * -0.05 * s, y - 0.16 * s), (x - fx * 0.55 * s, y - (0.04 - wig) * s), (x - fx * 0.62 * s, y + wig * s),
            (x - fx * 0.55 * s, y + (0.05 + wig) * s), (x + fx * -0.05 * s, y + 0.18 * s)]
    d.polygon(tail, fill=PALE + (150,))
    d.ellipse(head, fill=PALE + (170,), outline=(255, 230, 230, 220), width=3)
    d.line((x, y, x - fx * 0.55 * s, y + wig * s), fill=(255, 240, 240, 160), width=3)  # the see-through spine
    d.ellipse((x + fx * 0.05 * s - 0.05 * s, y - 0.02 * s - 0.05 * s, x + fx * 0.05 * s + 0.05 * s, y - 0.02 * s + 0.05 * s),
              fill=(200, 120, 120, 200))
    ex = x + fx * 0.18 * s
    d.ellipse((ex - 0.03 * s, y - 0.08 * s, ex + 0.03 * s, y - 0.02 * s), fill=(30, 30, 40, 230))


def s_fish(span):
    def f(t):
        over, d = canvas()
        water(over, d, 560, t, bottom=3300, dark_at=1000, waves=False, seed=4)
        d.rectangle((0, 2780, W * 2, 3840), fill=(60, 58, 64, 255))
        d.line([(x, 2780 + 14 * math.sin(x / 120)) for x in range(0, W * 2 + 40, 40)], fill=(150, 150, 150), width=5)
        lamp(over, 200, 700, 0.9, 2600, 0.3, 50)
        lyr, dl = lay()
        for i in range(5):
            x = 2300 - ((t * (120 + 30 * i) + i * 520) % 2700)
            y = 1600 + i * 230 + 30 * math.sin(t + i)
            snailfish(dl, x, y, 440 - i * 40, t)
        over.alpha_composite(lyr)
        rng = np.random.default_rng(8)
        for i in range(12):                                      # little shrimp-like amphipods on the floor
            x = rng.uniform(100, 2060) + 20 * math.sin(t * 2 + i)
            yb = 2770
            d.arc((x - 30, yb - 30, x + 30, yb + 10), 180, 360, fill=(240, 220, 200, 255), width=10)
            for j in range(3):
                d.line((x - 20 + j * 20, yb - 6, x - 26 + j * 20, yb + 10), fill=(240, 220, 200, 255), width=3)
        K.write(over, 560, 1100, "شفاف!", 190, (t - 0.4) / 0.4, (255, 236, 160))
        K.write(over, 1650, 1100, "٨ كيلو", 170, (t - 0.8) / 0.4, (255, 236, 160), font="number")
        return K.finish(sheet(True), over)
    return f


GLOW = (150, 240, 255)


def halo(over, blobs, blur=10):
    """Soft light: bright blobs drawn at quarter size, blurred, scaled up and laid over the scene."""
    q = 4
    im = Image.new("RGBA", (W * SS // q, H * SS // q), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for x, y, r, col, a in blobs:
        d.ellipse(((x - r) / q, (y - r) / q, (x + r) / q, (y + r) / q), fill=col + (int(max(0, min(255, a))),))
    im = im.filter(ImageFilter.GaussianBlur(blur)).resize((W * SS, H * SS), Image.BILINEAR)
    over.alpha_composite(im)


def jelly(d, x, y, s, t, col=GLOW):
    """A see-through jellyfish: a pulsing bell and wavy trailing threads (draw on a lay() layer)."""
    p = 1 + 0.08 * math.sin(t * 3 + x)
    d.chord((x - 0.5 * s * p, y - 0.4 * s, x + 0.5 * s * p, y + 0.4 * s), 180, 360, fill=col + (110,), outline=col + (230,), width=5)
    for i in range(7):
        x0 = x - 0.4 * s + i * 0.133 * s
        pts = [(x0 + 0.06 * s * math.sin(t * 2 + i + u * 3), y + u * s * 1.4) for u in np.linspace(0, 1, 8)]
        d.line(pts, fill=col + (170,), width=4, joint="curve")


def fishshape(d, x, y, s, col, facing=-1, line=None):
    fx = facing
    d.polygon([(x - fx * 0.4 * s, y), (x - fx * 0.75 * s, y - 0.25 * s), (x - fx * 0.75 * s, y + 0.25 * s)], fill=col + (255,))
    d.ellipse((x - 0.5 * s, y - 0.22 * s, x + 0.5 * s, y + 0.22 * s), fill=col + (255,), outline=line)
    ex = x + fx * 0.28 * s
    d.ellipse((ex - 0.05 * s, y - 0.08 * s, ex + 0.05 * s, y + 0.02 * s), fill=(250, 250, 250, 255))


def s_glow(span):
    def f(t):
        over, d = canvas()
        water(over, d, 560, t, bottom=3300, dark_at=800, waves=False, seed=8)
        lyr, dl = lay()
        rng = np.random.default_rng(21)
        spots = []
        for i in range(7):                                        # jellyfish drifting, glowing
            x, y = rng.uniform(150, 2000), rng.uniform(1600, 2800) - 40 * t
            col = [GLOW, (120, 255, 170), (200, 160, 255)][i % 3]
            jelly(dl, x, y, rng.uniform(120, 220), t + i, col)
            spots.append((x, y, 140, col, 120 + 80 * math.sin(t * 3 + i)))
        for k in range(4):                                        # little bursts, like fireworks
            ph = (t * 0.7 + k * 0.25) % 1
            cx, cy = 300 + k * 520, 1600 + (k % 2) * 900
            for j in range(12):
                a = j * math.pi / 6
                r = 40 + 220 * ph
                spots.append((cx + r * math.cos(a), cy + r * math.sin(a), 18, (255, 240, 160), 255 * (1 - ph)))
        over.alpha_composite(lyr)
        halo(over, spots, 8)
        n_lit = min(3, int(max(0.0, t - 0.4) / 0.5))              # four fish: three light up, one stays dark
        lit_spots = []
        for i in range(4):
            x = 1680 - i * 400
            lit = i < n_lit
            if lit:
                lit_spots.append((x, 1000, 200, (255, 240, 150), 160))
            fishshape(d, x, 1000, 300, (255, 246, 190) if lit else (40, 44, 60), line=(90, 96, 120))
        if lit_spots:
            halo(over, lit_spots, 10)
        K.write(over, W, 1330, "٣ من ٤", 170, (t - 1.8) / 0.4, (255, 236, 160), font="number")
        return K.finish(sheet(True), over)
    return f


def angler(d, x, y, s, t, mouth=0.3):
    """A deep-sea anglerfish facing left: a dark lumpy body, a wide toothy mouth, a rod with a bulb."""
    body = S.smooth([(x - 0.42 * s, y - 0.05 * s), (x - 0.30 * s, y - 0.36 * s), (x + 0.05 * s, y - 0.42 * s),
                     (x + 0.40 * s, y - 0.22 * s), (x + 0.50 * s, y + 0.05 * s), (x + 0.35 * s, y + 0.32 * s),
                     (x - 0.05 * s, y + 0.40 * s), (x - 0.38 * s, y + 0.25 * s)], 2)
    d.polygon([(x + 0.48 * s, y), (x + 0.75 * s, y - 0.25 * s), (x + 0.72 * s, y + 0.25 * s)], fill=(52, 46, 52, 255),
              outline=(110, 100, 110))
    d.polygon(body, fill=(52, 46, 52, 255))
    d.line(body + [body[0]], fill=(110, 100, 110), width=6, joint="curve")
    m = 0.08 + 0.22 * mouth                                         # the mouth opens and shuts
    up, lo = y - m * s, y + m * s + 0.05 * s
    d.polygon([(x - 0.46 * s, up), (x - 0.05 * s, y - 0.02 * s), (x - 0.46 * s, lo)], fill=(18, 14, 20, 255))
    for i in range(7):                                             # needle teeth along both jaws
        u = i / 7
        tx = x - 0.44 * s + 0.34 * s * u
        yu = up + (y - 0.02 * s - up) * u
        yl = lo + (y - 0.02 * s - lo) * u
        d.polygon([(tx, yu), (tx + 0.025 * s, yu), (tx + 0.012 * s, yu + 0.08 * s)], fill=(240, 236, 220, 255))
        d.polygon([(tx, yl), (tx + 0.025 * s, yl), (tx + 0.012 * s, yl - 0.08 * s)], fill=(240, 236, 220, 255))
    ex, ey = x - 0.18 * s, y - 0.2 * s
    d.ellipse((ex - 0.05 * s, ey - 0.05 * s, ex + 0.05 * s, ey + 0.05 * s), fill=(230, 230, 210, 255))
    d.ellipse((ex - 0.02 * s, ey - 0.02 * s, ex + 0.02 * s, ey + 0.02 * s), fill=(10, 10, 10, 255))
    sway = 0.04 * s * math.sin(t * 2)
    rod = [(x - 0.10 * s, y - 0.40 * s), (x - 0.25 * s, y - 0.72 * s), (x - 0.55 * s + sway, y - 0.62 * s)]
    d.line(rod, fill=(110, 100, 110), width=max(4, int(0.015 * s)), joint="curve")
    return rod[-1]


def s_angler(span):
    def f(t):
        over, d = canvas()
        water(over, d, 560, t, bottom=3300, dark_at=700, waves=False, seed=9)
        k = (t - 0.2) / (span * 0.7)
        snap = k > 0.85
        bx, by = angler(d, 1350, 2150, 1300, t, mouth=0.9 if snap else 0.25)
        a = 0.75 + 0.25 * math.sin(t * 5)
        halo(over, [(bx, by, 170, GLOW, 200 * a), (bx, by, 60, (240, 255, 255), 255)], 9)
        d.ellipse((bx - 30, by - 30, bx + 30, by + 30), fill=(230, 255, 255, 255))
        if not snap:                                               # a small fish swims to the light
            fx = 200 + (bx - 300) * M.ease(max(0.0, k))
            fishshape(d, fx, by + 40 + 20 * math.sin(t * 4), 150, (200, 170, 120), facing=1, line=(90, 80, 60))
        K.write(over, 560, 1000, "لمبة!", 210, (t - 0.4) / 0.4, (255, 236, 160))
        return K.finish(sheet(True), over)
    return f


def squid(d, x, y, s, t, col=(226, 120, 110)):
    """A squid swimming up and to the right: mantle with fins, big eye, eight arms and two long tentacles."""
    ang = -0.7
    ca, sa = math.cos(ang), math.sin(ang)

    def P(u, v):                                                   # u along the body, v across
        return (x + (u * ca - v * sa) * s, y + (u * sa + v * ca) * s)

    for i in range(10):                                            # arms trail behind
        v0 = -0.06 + i * 0.013
        L = 0.75 if i in (3, 6) else 0.42
        pts = [P(-0.05 - L * w, v0 * 1.5 + 0.05 * math.sin(t * 3 + i + w * 4) * w) for w in np.linspace(0, 1, 7)]
        d.line(pts, fill=col + (255,), width=max(4, int(0.025 * s * (1 if L < 0.5 else 0.6))), joint="curve")
    mantle = [P(-0.05, -0.12), P(0.4, -0.10), P(0.62, 0.0), P(0.4, 0.10), P(-0.05, 0.12)]
    d.polygon(S.smooth(mantle, 2), fill=col + (255,), outline=(120, 50, 50, 255))
    d.polygon([P(0.42, -0.08), P(0.6, -0.22), P(0.6, 0.0)], fill=col + (255,), outline=(120, 50, 50, 255))
    d.polygon([P(0.42, 0.08), P(0.6, 0.22), P(0.6, 0.0)], fill=col + (255,), outline=(120, 50, 50, 255))
    ex, ey = P(0.02, -0.03)
    d.ellipse((ex - 0.05 * s, ey - 0.05 * s, ex + 0.05 * s, ey + 0.05 * s), fill=(250, 250, 240, 255), outline=(60, 30, 30))
    d.ellipse((ex - 0.025 * s, ey - 0.025 * s, ex + 0.025 * s, ey + 0.025 * s), fill=(10, 10, 10, 255))
    for i in range(8):                                             # spots
        sx, sy = P(0.1 + i * 0.06, (-1) ** i * 0.04)
        d.ellipse((sx - 6, sy - 6, sx + 6, sy + 6), fill=(170, 60, 60, 255))


def s_squid(span):
    def f(t):
        over, d = canvas()
        water(over, d, 560, t, bottom=3300, dark_at=700, waves=False, seed=10)
        k = (t - 0.3) / (span * 0.55)
        burst = max(0.0, k - 0.45)
        sx, sy = 1050 + 700 * M.ease(burst * 1.5), 2050 - 600 * M.ease(burst * 1.5)
        fishshape(d, 300 + 500 * min(1.0, max(0.0, k)) - 300 * M.ease(burst * 2), 2400, 520, (70, 74, 90), facing=1,
                  line=(120, 126, 150))
        if burst > 0:                                               # a cloud of light instead of ink
            rng = np.random.default_rng(4)
            blobs = []
            for i in range(40):
                a, r = rng.uniform(0, 2 * math.pi), rng.uniform(0, 1) * 420 * min(1.0, burst * 2)
                blobs.append((1000 + r * math.cos(a), 2150 + r * math.sin(a) * 0.8, rng.uniform(30, 80), GLOW, 230 * (1 - burst * 0.5)))
            halo(over, blobs, 7)
        squid(d, sx, sy, 900, t)
        K.write(over, W, 1050, "بدل الحبر.. نور!", 180, (t - span * 0.45) / 0.5, (255, 236, 160))
        return K.finish(sheet(True), over)
    return f


def shrimp(d, x, y, s, t, col):
    for i in range(6):
        px = x - i * 0.12 * s
        py = y + 0.02 * s * i * i * 0.4
        r = (0.11 - i * 0.012) * s
        d.ellipse((px - r, py - r * 0.9, px + r, py + r * 0.9), fill=col + (255,))
    for i in range(5):
        lx = x - 0.05 * s - i * 0.1 * s
        d.line((lx, y + 0.06 * s, lx - 0.03 * s + 0.02 * s * math.sin(t * 8 + i), y + 0.2 * s), fill=col + (255,), width=4)
    d.line((x + 0.08 * s, y - 0.04 * s, x + 0.6 * s, y - 0.25 * s), fill=col + (255,), width=4)
    d.line((x + 0.08 * s, y - 0.02 * s, x + 0.55 * s, y - 0.1 * s), fill=col + (255,), width=4)
    d.ellipse((x + 0.02 * s, y - 0.06 * s, x + 0.07 * s, y - 0.01 * s), fill=(10, 10, 10, 255))


def s_red(span):
    def f(t):
        over, d = canvas()
        water(over, d, 560, t, bottom=3300, dark_at=700, waves=False, seed=11)
        off = M.ease((t - span * 0.5) / 0.5)                       # the white light goes out: red turns black
        if off < 1:
            lyr, dl = lay()
            dl.polygon([(2100, 600), (200, 2900), (1600, 3000)], fill=(255, 250, 230, int(70 * (1 - off))))
            over.alpha_composite(lyr)
        red = mix((214, 40, 40), (24, 22, 30), off)
        red2 = mix((236, 80, 70), (26, 24, 34), off)
        shrimp(d, 1400 + 30 * math.sin(t), 1700, 800, t, red)
        lyr, dl = lay()
        jelly(dl, 600, 2000, 380, t, red2)
        over.alpha_composite(lyr)
        fishshape(d, 1500 - 40 * t, 2600, 420, red, line=mix((120, 30, 30), (20, 20, 26), off) + (255,))
        K.write(over, 560, 1100, "أحمر", 200, (t - 0.3) / 0.4, (240, 80, 70))
        K.write(over, 1600, 1100, "اختفى!", 200, (off - 0.4) / 0.5, (255, 236, 160))
        return K.finish(sheet(True), over)
    return f


def s_end(span):
    def f(t):
        over, d = canvas()
        surf = 1500
        d.ellipse((1640, 760, 1880, 1000), fill=(246, 238, 206, 255))
        water(over, d, surf, t, bottom=3600, dark_at=2600, seed=6)
        seabed(over, d, surf + 6.0 * 120, surf + 10.935 * 120, x_rim=(620, 1540), x_bot=(980, 1180), t=t)
        jet(d, 300 + 60 * t, 820, 260, colour=(200, 204, 214))
        x0 = 1080
        trieste(d, x0 - 300, surf - 10 - 40 * math.sin(t), 260, t)
        by = surf + 10.935 * 120 - 40
        halo(over, [(x0, by - 30, 70, GLOW, 200 + 50 * math.sin(t * 4))], 6)
        d.ellipse((x0 - 14, by - 44, x0 + 14, by - 16), fill=(230, 255, 255, 255))
        M.stroke(d, M.ring_path(x0, by - 30, 120, 95, seed=2), (t - 0.8) / 0.6, 14)
        K.write(over, x0, by - 640, "جزء ٢؟", 220, (t - span * 0.55) / 0.5, RED, font="number")
        K.write(over, W, 1200, "سبحان الله", 240, (t - 0.3) / 0.6, M.GOLD, font="number")
        return K.finish(sheet(True), over)
    return f


MAKERS = [s_hook, s_globe, s_plane, s_cold, s_pressure, s_myth, None, s_glow, s_angler, s_squid, s_red, s_fish, s_end]


def s_question(span):
    def f(t):
        over, d = canvas()
        water(over, d, 560, t, bottom=3300, dark_at=900, waves=False, seed=7)
        lamp(over, 300, 900, 0.5 + 0.5 * math.sin(t * 0.9), 2200, 0.22, 80)
        trieste(d, 300, 760, 340, t)
        K.write(over, W + 200, 1900, "؟", 520, (t - 0.1) / 0.3, (255, 236, 160))
        return K.finish(sheet(True), over)
    return f


MAKERS[6] = s_question


def build(spans, headers):
    return [M.Shot(sp, MAKERS[i](sp), *headers[i], fade_in=i > 0) for i, sp in enumerate(spans)]


def main() -> None:
    audio, out = sys.argv[1], sys.argv[2]
    entry = next(e for e in json.loads((ROOT / "data" / "requests.json").read_text()) if e["topic"] == TOPIC)
    headers = entry["headers"]
    if audio == "-":
        spans, audio_path = [3.2] * len(headers), None
    else:
        from shorts import pixel as P_
        audio_path = Path(audio)
        spans = P_.spans_for(entry, audio_path)
    M.render(build(spans, headers), Path(out), audio_path)


if __name__ == "__main__":
    main()
