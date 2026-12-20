"""Red Sea Short in the paper-and-marker look (20 Dec): why it is called red, the two plates pulling
apart, and why it is so salty. Map shots use the real coastlines (Natural Earth); the rest are ink
sketches with a living sea backdrop (waves, a wooden boat, gulls, fish).

    python scripts/paper_redsea.py narration.m4a out.mp4
    python scripts/paper_redsea.py - out.mp4          (no voice, 3.2 s a line)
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
from PIL import Image, ImageDraw  # noqa: E402

import map_riyadh as K  # noqa: E402
from shorts import paper as M  # noqa: E402
from shorts import sketch as S  # noqa: E402
from shorts.cards import arabic_amount  # noqa: E402

TOPIC = "red sea"
W, H, SS = M.W, M.H, M.SS
RED, INK = M.RED, M.INK
BROWN = (168, 72, 50)
ROCK = (170, 150, 128)
ROCK_D = (138, 118, 98)
MAGMA = (236, 110, 40)

RS = M.Cam(38.3, 20.6, 13.0)                 # the whole Red Sea, Suez to Bab el-Mandeb
WIDE = M.Cam(41.0, 18.0, 21.0)               # with the Gulf of Aden
JEDDAH = (39.17, 21.54)
# a loose outline around the water of the Red Sea and its two gulfs; land is cut out of it
RED_SEA = [(32.2, 30.3), (35.3, 29.9), (35.6, 27.8), (37.5, 25.5), (39.5, 22.5), (41.5, 18.5), (43.0, 15.5),
           (43.6, 12.9), (43.5, 12.4), (42.8, 12.3), (41.5, 13.8), (39.0, 15.8), (37.0, 18.5), (35.5, 22.5),
           (33.5, 26.5), (32.2, 29.0)]
AXIS = [(34.4, 27.6), (35.6, 25.8), (36.9, 23.8), (38.3, 21.4), (39.6, 19.0), (40.9, 16.6), (42.2, 14.4),
        (43.3, 12.7), (45.5, 12.3), (48.5, 12.8), (51.0, 13.0)]


@lru_cache(maxsize=2)
def sheet(night: bool = False) -> Image.Image:
    return M.paper(W, H, M.NIGHT if night else M.PAPER, seed=121 if night else 120, grain=0.7 if night else 1.0)


def tinted(cam: M.Cam) -> Image.Image:
    return _tinted(cam.lon, cam.lat, cam.span)


@lru_cache(maxsize=4)
def _tinted(lon: float, lat: float, span: float) -> Image.Image:
    """The region map with the Red Sea washed sky blue (the land and other seas stay paper)."""
    cam = M.Cam(lon, lat, span)
    v = (K.region() if span > 16 else _plain()).view(cam).convert("RGB")
    land = Image.new("L", (W, H), 0)
    ld = ImageDraw.Draw(land)
    for f in json.loads((M.MAPS / "saudi.json").read_text())["features"]:
        for ring in M._rings(f["geometry"]):
            ld.polygon([cam.xy(lon, lat) for lon, lat in ring], fill=255)
    water = Image.new("L", (W, H), 0)
    ImageDraw.Draw(water).polygon([cam.xy(lon, lat) for lon, lat in RED_SEA], fill=255)
    a = np.minimum(np.asarray(water), 255 - np.asarray(land)).astype(np.uint8)
    from PIL import ImageFilter
    edge = np.asarray(Image.fromarray(a).filter(ImageFilter.MinFilter(5)))
    wash = np.asarray(v).astype(np.int16)
    blue = np.array(S.SEA_B, np.int16)
    k = (a.astype(np.int32) * 190 // 255)[..., None]
    wash = wash.astype(np.int32)
    wash = wash + (blue - wash) * k // 255
    rim = ((a > 0) & (edge == 0))[..., None]                       # darker watercolour edge
    wash = np.where(rim, wash * 0.78, wash)
    return Image.fromarray(np.clip(wash, 0, 255).astype(np.uint8))


@lru_cache(maxsize=1)
def _plain() -> M.Raster:
    return M.region_raster()                                     # no printed labels: the hook writes its own


def P(cam, lon, lat):
    return cam.xy(lon, lat, SS)


def sky(d, t, sun=True, gulls=True):
    if sun:
        S.sun(d, 1760, 860, 100, t)
    S.cloud(d, 360 + 22 * t, 840, 1.1)
    S.cloud(d, 1180 + 14 * t, 1060, 0.7)
    if gulls:
        S.birds(d, 650 + 28 * t, 1000, t, n=3, s=0.9)


def bubble_ring(d, cx, cy, rx, ry, ang, k, seed=0, width=16):
    """A hand-drawn marker ellipse, tilted by ang (radians)."""
    pts = M.ring_path(0, 0, rx, ry, seed=seed)
    c, s = math.cos(ang), math.sin(ang)
    pts = [(cx + x * c - y * s, cy + x * s + y * c) for x, y in pts]
    M.stroke(d, pts, k, width)


def arrow(d, x0, y0, x1, y1, k=1.0, width=18, colour=RED):
    if k <= 0:
        return
    x1, y1 = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
    M.stroke(d, [(x0, y0), (x1, y1)], 1, width, fill=colour + (235,))
    a = math.atan2(y1 - y0, x1 - x0)
    L = width * 3
    for s in (-1, 1):
        d.line((x1, y1, x1 - L * math.cos(a + s * 0.5), y1 - L * math.sin(a + s * 0.5)), fill=colour + (235,),
               width=int(width))


# ------------------------------------------------------------------ shots ------------------
def s_hook(span):
    def f(t):
        over, d = K.canvas()
        bubble_ring(d, *P(RS, 38.4, 21.2), 360, 1350, math.radians(-32), (t - 0.2) / 1.2, seed=3)
        jx, jy = P(RS, *JEDDAH)
        M.pin(d, jx, jy, (t - 0.6) / 0.5, s=1.6)
        K.write(over, jx + 230, jy + 40, "جدة", 110, (t - 0.9) / 0.4, INK)
        K.write(over, 1780, 1450, "السعودية", 120, (t - 0.2) / 0.4, (110, 84, 60))
        K.write(over, 330, 2250, "أفريقيا", 120, (t - 0.3) / 0.4, (110, 84, 60))
        K.write(over, 560, 1450, "أحمر؟", 260, (t - span * 0.45) / 0.5)
        K.write(over, 1650, 2650, "؟", 380, (t - span * 0.75) / 0.3)
        return K.finish(tinted(RS), over)
    return f


def colony(d, x, y, r, rot, colour=BROWN):
    """A tuft of hair-like algae threads (Trichodesmium colonies look like this under a lens)."""
    for i in range(9):
        a = rot + (i - 4) * 0.07
        bend = 0.12 * math.sin(i * 1.7)
        pts = [(x + (r * u) * math.cos(a + bend * u), y + (r * u) * math.sin(a + bend * u)) for u in np.linspace(-1, 1, 7)]
        d.line(pts, fill=colour + (230,), width=7, joint="curve")


def s_algae(span):
    def f(t):
        over, d = K.canvas()
        sky(d, t, gulls=False)
        top = 1650
        S.sea(d, top, t)
        k = M.ease((t - 0.3) / (span * 0.7))
        rng = np.random.default_rng(12)
        for i in range(26):                                       # red-brown streaks spreading on the surface
            x0, y0 = rng.uniform(-100, 2100), rng.uniform(top + 40, top + 900)
            L = rng.uniform(160, 420) * k
            if L < 10:
                continue
            pts = [(x0 + u, y0 + 10 * math.sin(u / 40 + i + t)) for u in np.linspace(0, L, 8)]
            d.line(pts, fill=BROWN + (int(200 * k),), width=int(rng.uniform(14, 30)), joint="curve")
        S.dhow(over, 520, top + 60, 620, t)
        cx, cy, r = 1430, 1150, 360                               # the magnifying glass
        q = M.ease((t - 0.5) / 0.5)
        if q > 0:
            d.line((cx + r * 0.7, cy + r * 0.7, cx + r * 1.25, cy + r * 1.45), fill=(110, 80, 50, 255), width=50)
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(236, 244, 240, int(245 * q)), outline=INK, width=16)
            for j in range(11):
                a = j * 2.4
                rr = (j % 4) * 85
                colony(d, cx + rr * math.cos(a), cy + rr * math.sin(a), 70, a + 0.4 * math.sin(t + j))
            d.arc((cx - r + 40, cy - r + 40, cx + r - 40, cy + r - 40), 200, 250, fill=(255, 255, 255, 230), width=14)
        K.write(over, 700, 1080, "طحالب", 190, (t - 0.9) / 0.4, BROWN)
        return K.finish(sheet(), over)
    return f


def s_south(span):
    def make(t):
        cw, ch = K.CW, 1650
        im = M.card(cw, ch, seed=123)
        d = ImageDraw.Draw(im)
        cx, cy, R = 40 + cw / 2, 40 + 780, 560
        d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(250, 246, 236, 255), outline=INK, width=12)
        d.ellipse((cx - R + 50, cy - R + 50, cx + R - 50, cy + R - 50), outline=INK, width=4)
        for i in range(32):                                       # ticks
            a = i * math.pi / 16
            r0 = R - (60 if i % 4 == 0 else 34)
            d.line((cx + r0 * math.cos(a), cy + r0 * math.sin(a), cx + (R - 8) * math.cos(a), cy + (R - 8) * math.sin(a)),
                   fill=INK, width=6 if i % 4 == 0 else 3)
        swing = 0.6 * math.exp(-t * 1.3) * math.sin(t * 6)        # the needle settles, red end down
        for j, (L, w) in enumerate(((R - 90, 70), (R - 90, 70), (R * 0.55, 46), (R * 0.55, 46))):
            a = swing + [math.pi / 2, -math.pi / 2, 0, math.pi][j]
            tip = (cx + L * math.cos(a), cy + L * math.sin(a))
            l = (cx + w * math.cos(a + math.pi / 2), cy + w * math.sin(a + math.pi / 2))
            r = (cx + w * math.cos(a - math.pi / 2), cy + w * math.sin(a - math.pi / 2))
            fill = RED + (255,) if j == 0 else ((60, 54, 50, 255) if j == 1 else (250, 246, 236, 255))
            d.polygon([tip, l, r], fill=fill, outline=INK)
        d.ellipse((cx - 34, cy - 34, cx + 34, cy + 34), fill=(200, 160, 60, 255), outline=INK, width=6)
        K.write(im, cx, cy - R - 70, "الشمال", 100, (t - 0.3) / 0.4, INK)
        K.write(im, cx, cy + R + 110, "الجنوب", 150, (t - 0.6) / 0.4)
        for i in range(5):                                        # little waves under the south arm
            x = cx - 420 + i * 210
            d.arc((x - 80, cy + R + 230, x + 80, cy + R + 290), 200, 340, fill=S.SEA_D + (255,), width=9)
        return im
    def f(t):
        over, _ = K.canvas()
        c = make(t)
        over.alpha_composite(c, (int(W - c.width / 2), int(1980 - c.height / 2)))
        return K.finish(sheet(), over)
    return f


def s_myth(span):
    def f(t):
        over, d = K.canvas()
        x, y = P(RS, 38.9, 21.0)
        M.pin(d, x, y, (t - 0.2) / 0.5, s=3.2)
        K.write(over, 620, 1400, "ثابت؟", 220, (t - 0.6) / 0.4, INK)
        q = (t - span * 0.6) / 0.35
        if q > 0:
            for o in (-1, 1):
                L = 330 * min(1, q)
                M.stroke(d, M.wobble([(x - L, y - 120 - L * o), (x + L, y - 120 + L * o)], 5 + o, 4), 1, 30)
            K.write(over, 620, 2350, "لا!", 320, (q - 0.4) / 0.4)
        return K.finish(tinted(RS), over)
    return f


def s_question(span):
    def f(t):
        over, d = K.canvas()
        sky(d, t)
        top = 1900
        S.sea(d, top, t, seed=1)
        for i in range(3):                                        # fish under the boat
            x = 2300 - ((t * 240 + i * 820) % 2700)
            S.fish(d, x, top + 520 + i * 170, 120, t, colour=[(240, 150, 60), (250, 210, 80), (230, 90, 90)][i])
        S.dhow(over, 1320, top + 70, 760, t)
        K.write(over, 560, 1200, "؟", 480, (t - 0.1) / 0.3)
        return K.finish(sheet(), over)
    return f


def rock(over, d, poly, colour=ROCK):
    d.polygon(poly, fill=colour + (255,))
    S.hatch(over, poly, spacing=26, angle=-0.7, colour=(70, 56, 44, 90), width=3)
    d.line(poly + [poly[0]], fill=INK, width=8, joint="curve")


def s_plates(span):
    def f(t):
        over, d = K.canvas()
        top, floor, base = 1650, 2020, 2560
        k = M.ease((t - 0.2) / (span * 0.8))
        g = 150 + 330 * k                                         # the gap opens
        xl, xr = W - g / 2, W + g / 2
        d.rectangle((0, base - 40, W * 2, 3000), fill=MAGMA + (255,))   # hot rock underneath
        for i in range(4):
            cx = [380, 1780, 820, 1340][i]
            a0 = (t * 40 + i * 90) % 360
            d.arc((cx - 260, base + 20, cx + 260, base + 380), a0, a0 + 220, fill=(180, 60, 20, 255), width=10)
        for i in range(6):                                        # magma rising in the crack
            p = (t * 0.8 + i / 6) % 1
            y = base - (base - floor) * p
            r = 26 * (1 - p) + 10
            d.ellipse((W - r, y - r, W + r, y + r), fill=(250, 170, 60, int(255 * (1 - p * 0.6))))
        d.polygon([(xl, top + 40), (xr, top + 40), (W + 40, floor), (W - 40, floor)], fill=S.SEA_B + (255,))
        d.line((xl, top + 40 + 8 * math.sin(t * 2), xr, top + 40 - 8 * math.sin(t * 2)), fill=INK, width=5)
        rock(over, d, [(80, top), (xl, top + 20), (W - 40, floor), (W - 50, base), (80, base)])
        rock(over, d, [(xr, top + 20), (2080, top), (2080, base), (W + 50, base), (W + 40, floor)], ROCK_D)
        d.polygon([(80, top - 26), (xl, top - 6), (xl, top + 20), (80, top)], fill=S.SAND + (255,), outline=INK)
        d.polygon([(xr, top - 6), (2080, top - 26), (2080, top), (xr, top + 20)], fill=S.SAND + (255,), outline=INK)
        S.palm(d, 1880, top - 20, 300, t)
        S.camel(over, 1600 + (xr - (W + 75)) * 0.6, top - 10, 240, t, walk=False)
        K.write(over, 560, top - 620, "أفريقيا", 160, (t - 0.3) / 0.4, INK)
        K.write(over, 1600, top - 620, "الجزيرة العربية", 140, (t - 0.5) / 0.4, INK)
        a = M.ease((t - 0.6) / 0.6)
        arrow(d, xl - 120, top - 400, xl - 620, top - 400, a, 22)
        arrow(d, xr + 120, top - 400, xr + 620, top - 400, a, 22)
        return K.finish(sheet(), over)
    return f


def finger(d, x, y, s, nail):
    """A finger pointing right, sketched; nail (0..1) is how far the nail has grown past the tip."""
    d.rounded_rectangle((x - 900 * s, y - 110 * s, x, y + 110 * s), int(110 * s), fill=(226, 184, 146, 255), outline=INK,
                        width=8)
    for i in range(3):                                            # knuckle creases
        cx = x - (520 + i * 30) * s
        d.arc((cx - 40 * s, y - 80 * s, cx + 40 * s, y + 80 * s), 250, 290, fill=(150, 100, 70), width=5)
    ext = 70 * s * nail
    d.rounded_rectangle((x - 230 * s, y - 92 * s, x - 20 * s + ext, y - 6 * s), int(40 * s), fill=(250, 232, 224, 255),
                        outline=INK, width=6)
    d.rounded_rectangle((x - 230 * s, y - 92 * s, x - 60 * s, y - 6 * s), int(40 * s), fill=(244, 206, 196, 255))


def s_nail(span):
    def f(t):
        over, d = K.canvas()
        k = M.ease((t - 0.2) / (span * 0.75))
        finger(d, 1900, 1080, 1.5, k)
        K.write(over, 1620, 760, "ظفرك", 170, (t - 0.2) / 0.4, INK)
        M.stroke(d, [(1700, 860), (1820, 960)], (t - 0.5) / 0.3, 12)
        x0, x1, y = 1900, 260, 2400                               # a ruler, 0..5 cm from right to left
        d.rectangle((x1 - 40, y, x0 + 60, y + 190), fill=(244, 214, 120, 255), outline=INK, width=8)
        cm = (x0 - x1) / 5
        for i in range(51):
            xx = x0 - i * cm / 10
            L = 90 if i % 10 == 0 else (60 if i % 5 == 0 else 36)
            d.line((xx, y, xx, y + L), fill=INK, width=5 if i % 10 == 0 else 3)
            if i % 10 == 0:
                M.text(d, (xx, y + 140), arabic_amount(i // 10), M.number_font(64), INK)
        nail_cm, sea_cm = 4.0 * k, 1.5 * k                       # one year: nail ~4 cm, the sea 1 to 1.5 cm
        d.rounded_rectangle((x0 - nail_cm * cm, y - 420, x0, y - 290), 40, fill=(244, 206, 196, 255), outline=INK, width=7)
        d.rounded_rectangle((x0 - sea_cm * cm, y - 230, x0, y - 100), 40, fill=S.SEA_B + (255,), outline=INK, width=7)
        K.write(over, x0 - nail_cm * cm - 190, y - 355, "ظفرك", 130, 1.0 if k > 0.05 else 0, INK)
        K.write(over, x0 - sea_cm * cm - 200, y - 165, "البحر", 130, 1.0 if k > 0.05 else 0, S.SEA_D)
        K.write(over, W, 1620, "بسنة وحدة", 190, (t - span * 0.5) / 0.4)
        return K.finish(sheet(), over)
    return f


def calendar(year: int, flip: float) -> Image.Image:
    im = M.card(560, 600, seed=130)
    d = ImageDraw.Draw(im)
    d.rectangle((40, 40, 600, 190), fill=RED + (255,))
    for x in (160, 480):
        d.ellipse((x - 22, 20, x + 22, 64), fill=(60, 50, 40, 255))
    M.text(d, (320, 118), "سنة", M.caption_font(70), (255, 250, 240))
    M.text(d, (320, 410), arabic_amount(year).replace("،", ""), M.number_font(150), INK)
    if flip > 0:                                                  # the old page lifting off
        h = 400 * (1 - flip)
        d.polygon([(40, 190), (600, 190), (600, 190 + h), (40, 190 + h * 0.8)], fill=(250, 246, 236, 255), outline=INK)
    return im


def s_ocean(span):
    def f(t):
        over, d = K.canvas()
        pts = [P(WIDE, lon, lat) for lon, lat in AXIS]
        M.stroke(d, M.wobble(pts, 8, 5), (t - 0.2) / 1.2, 18)
        q = (t - 1.0) / 0.4
        if q > 0:
            for i in range(1, len(pts) - 1, 2):                   # the two sides pushed apart
                (x0, y0), (x1, y1) = pts[i - 1], pts[i + 1]
                a = math.atan2(y1 - y0, x1 - x0) + math.pi / 2
                L = 140 + 30 * math.sin(t * 3 + i)
                mx, my_ = pts[i]
                for s in (-1, 1):
                    arrow(d, mx + s * 50 * math.cos(a), my_ + s * 50 * math.sin(a),
                          mx + s * L * math.cos(a), my_ + s * L * math.sin(a), min(1, q), 12)
        K.write(over, 560, 1900, "محيط شاب", 200, (t - span * 0.35) / 0.5)
        yr = 2026 + int(max(0.0, t - 0.4) * 3)
        flip = (max(0.0, t - 0.4) * 3) % 1
        c = calendar(yr, flip if t > 0.4 else 0).rotate(6, expand=True, resample=Image.BICUBIC)
        over.alpha_composite(c, (1440, 2200))
        return K.finish(tinted(WIDE), over)
    return f


def s_salt(span):
    def f(t):
        over, d = K.canvas()
        sky(d, t, sun=False)
        top = 2250
        S.sea(d, top, t, seed=2)
        jx, jy0, jy1 = 640, 1150, 2050                            # a jar of sea water, salt settling
        k = M.ease((t - 0.3) / (span * 0.7))
        d.rounded_rectangle((jx - 300, jy0, jx + 300, jy1), 60, fill=(230, 244, 250, 230), outline=INK, width=10)
        d.rectangle((jx - 280, jy0 + 120, jx + 280, jy1 - 30), fill=S.SEA_B + (200,))
        d.rectangle((jx - 200, jy0 - 70, jx + 200, jy0 + 10), fill=(180, 170, 160, 255), outline=INK, width=8)
        rng = np.random.default_rng(3)
        pile = 220 * k
        d.chord((jx - 260, jy1 - 30 - pile, jx + 260, jy1 - 30 + pile), 180, 360, fill=(250, 250, 250, 255), outline=INK,
                width=5)
        for i in range(40):                                       # grains falling
            gx = jx + rng.uniform(-240, 240)
            p = (t * 0.6 + i / 40) % 1
            gy = jy0 + 140 + (jy1 - jy0 - 200 - pile * 0.5) * p
            d.rectangle((gx - 7, gy - 7, gx + 7, gy + 7), fill=(255, 255, 255, 255), outline=(120, 120, 120))
        K.write(over, jx, jy1 + 130, "٤٠ غرام ملح بكل لتر", 110, (t - span * 0.4) / 0.5, INK, font="number")
        rx, ry = 1560, 1500                                       # a river, crossed out
        river = [(rx - 300 + i * 50, ry - 300 + i * 50 + 30 * math.sin(i)) for i in range(13)]
        d.line(river, fill=S.SEA_B + (255,), width=70, joint="curve")
        d.line(river, fill=INK, width=4, joint="curve")
        for i, (hx, hh) in enumerate(((rx - 380, 260), (rx - 200, 340))):
            d.polygon([(hx - 180, ry - 180), (hx, ry - 180 - hh), (hx + 180, ry - 180)], fill=ROCK + (255,), outline=INK)
        q = (t - span * 0.55) / 0.35
        if q > 0:
            for o in (-1, 1):
                L = 300 * min(1, q)
                M.stroke(d, M.wobble([(rx - L, ry - L * o), (rx + L, ry + L * o)], 7 + o, 4), 1, 26)
            K.write(over, rx, ry + 420, "ولا نهر", 150, (q - 0.4) / 0.4)
        return K.finish(sheet(), over)
    return f


def s_sun(span):
    def f(t):
        over, d = K.canvas()
        S.sun(d, 1080, 860, 150, t)
        floor, two_m = 2750, 1300                                 # a slice of sea, 2 m deep, next to a man
        bx0, bx1 = 1150, 1900
        drain = M.ease((t - 0.3) / (span * 0.5))
        fill = M.ease((t - span * 0.72) / (span * 0.22))
        level = floor - two_m * (1 - drain + fill * drain) if drain < 1 else floor - two_m * fill
        d.rectangle((bx0, floor - two_m - 40, bx1, floor), outline=INK, width=8)
        if level < floor - 10:
            d.rectangle((bx0 + 8, level, bx1 - 8, floor - 8), fill=S.SEA_B + (255,))
        d.line((bx0 + 8, level, bx1 - 8, level), fill=INK, width=5)
        for i in range(9):                                        # vapour going up
            p = (t * 0.7 + i / 9) % 1
            x = bx0 + 60 + (i % 5) * 150
            y0 = level - 40 - 900 * p
            pts = [(x + 26 * math.sin(u / 30 + i + t * 3), y0 - u) for u in range(0, 200, 20)]
            d.line(pts, fill=(150, 160, 170, int(220 * (1 - p))), width=7, joint="curve")
        S.person(d, 700, floor, two_m * 0.85, t)
        d.line((300, floor, 2000, floor), fill=INK, width=8)
        mx = bx1 + 110                                            # the 2 m mark
        d.line((mx, floor - two_m, mx, floor), fill=RED, width=10)
        for yy in (floor - two_m, floor):
            d.line((mx - 40, yy, mx + 40, yy), fill=RED, width=10)
        K.write(over, 1520, floor - two_m - 200, "مترين", 190, (t - 0.6) / 0.4)
        if fill > 0:
            arrow(d, bx1 - 40, floor - 120, bx0 + 200, floor - 120, fill, 16, S.SEA_D)
            K.write(over, 1520, floor + 130, "من المحيط", 120, fill, S.SEA_D)
        return K.finish(sheet(), over)
    return f


def s_end(span):
    def f(t):
        over, d = K.canvas()
        mx, my_ = 1560, 900
        d.ellipse((mx - 150, my_ - 150, mx + 150, my_ + 150), fill=(246, 238, 206, 255))
        for i in range(10):                                       # the city on the shore, windows lit
            x = 60 + i * 120
            h = [260, 420, 320, 560, 380, 300, 480, 340, 260, 200][i]
            d.rectangle((x, 1900 - h, x + 100, 1900), fill=(30, 34, 58, 255), outline=(70, 74, 100))
            for wy in range(int(1900 - h + 40), 1880, 70):
                for wx in (x + 25, x + 65):
                    if (wx * 7 + wy) % 3:
                        d.rectangle((wx - 10, wy - 12, wx + 10, wy + 12), fill=M.GOLD + (220,))
        S.sea(d, 1900, t, colour=S.SEA_N, deep=(26, 34, 62), night=True, seed=3)
        for i in range(8):                                        # the moon on the water
            y = 2000 + i * 90
            w = 220 - i * 18 + 30 * math.sin(t * 2 + i)
            d.line((mx - w / 2, y, mx + w / 2, y), fill=M.GOLD + (int(200 - i * 18),), width=10)
        S.dhow(over, 1750, 2010, 300, t)
        sx, sy = 820 + 40 * math.sin(t * 0.6), 2400                # a swimmer, front crawl
        for r in (150, 230, 310):
            d.arc((sx - r, sy - r * 0.25 + 40, sx + r, sy + r * 0.25 + 40), 0, 180, fill=(210, 214, 230, 150), width=5)
        a = t * 2.6
        for side in (0, math.pi):
            ph = a + side
            ax, ay = sx + 210 * math.cos(ph), sy - 40 - 150 * max(0.0, math.sin(ph))
            if math.sin(ph) > -0.2:
                d.line((sx, sy - 20, ax, ay), fill=(196, 150, 112, 255), width=46, joint="curve")
                d.ellipse((ax - 26, ay - 26, ax + 26, ay + 26), fill=(196, 150, 112, 255))
            else:
                d.arc((ax - 60, sy - 10, ax + 60, sy + 40), 0, 180, fill=(230, 234, 250, 200), width=8)
        d.ellipse((sx - 85, sy - 110, sx + 85, sy + 40), fill=(196, 150, 112, 255), outline=(230, 220, 180), width=5)
        d.chord((sx - 85, sy - 110, sx + 85, sy + 10), 180, 360, fill=(40, 40, 50, 255))
        d.arc((sx - 60, sy - 30, sx + 60, sy + 30), 20, 160, fill=(230, 234, 250, 220), width=8)
        K.write(over, W, 1350, "سبحان الله", 250, (t - 0.3) / 0.6, M.GOLD, font="number")
        return K.finish(sheet(True), over)
    return f


MAKERS = [s_hook, s_algae, s_south, s_myth, s_question, s_plates, s_nail, s_ocean, s_salt, s_sun, s_end]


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
