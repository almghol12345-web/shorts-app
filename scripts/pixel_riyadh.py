"""The Riyadh Season Short in the pixel look: one drawn beat per narration line.

    python scripts/pixel_riyadh.py narration.m4a out.mp4       (PIXEL_SCALE=4 PIXEL_FPS=30 for upload)
    python scripts/pixel_riyadh.py - out.mp4                   (no voice: 3 s a line, for checking)

Everything is generic: a festive gate, a Ferris wheel, people seen from behind, no logos.
"""
import math
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from shorts import pixel as P  # noqa: E402
from shorts import pixel_art as A  # noqa: E402
from shorts.cards import arabic_amount  # noqa: E402

INK = A.INK
W, H = P.GW, P.GH
CX = W // 2
FLOOR = 300
SOFT = (230, 226, 255)


def _sprite(w: int, h: int, draw) -> Image.Image:
    """Draw on a w x h canvas, then add a 1-pixel margin and the dark outline."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im))
    c = np.pad(np.array(im), ((1, 1), (1, 1), (0, 0)))
    return Image.fromarray(A._outline(c), "RGBA")


# ---------------------------------------------------------------- people ----------------
SAND = (84, 58, 40)


@lru_cache(maxsize=16)
def person(kind: int, frame: int) -> Image.Image:
    """A visitor seen from behind, 2 walking frames. 0: red shemagh, 1: white ghutra,
    2: abaya, 3: boy, 4: girl."""
    f = frame % 2

    def d(g):
        if kind in (0, 1):
            g.polygon([(2, 8), (9, 8), (10, 20), (1, 20)], fill=(236, 236, 246))          # thobe
            g.line((8, 9, 9, 20), fill=(196, 196, 214))
            g.line((5, 12, 5, 20), fill=(214, 214, 228))
            col = (210, 52, 66) if kind == 0 else (248, 248, 252)
            g.polygon([(3, 1), (8, 1), (9, 4), (10, 11), (1, 11), (2, 4)], fill=col)         # ghutra
            if kind == 0:
                for x in range(2, 10, 2):
                    g.line((x, 4, x, 10), fill=(250, 236, 240))
                for y in range(5, 11, 2):
                    g.line((2, y, 9, y), fill=(250, 236, 240))
            else:
                g.line((8, 4, 9, 10), fill=(206, 206, 222))
            g.rectangle((3, 2, 8, 3), fill=(24, 20, 30))                                      # agal
            g.rectangle((2, 20 + f, 4, 21 + f), fill=SAND)                                    # feet
            g.rectangle((7, 21 - f, 9, 22 - f), fill=SAND)
        elif kind == 2:
            g.ellipse((2, 0, 9, 7), fill=(34, 32, 46))
            g.polygon([(3, 5), (8, 5), (10, 21), (1, 21)], fill=(34, 32, 46))                 # abaya
            g.line((3, 7, 2, 20), fill=(70, 66, 92))
            g.line((5, 9, 5, 21), fill=(52, 48, 70))
            g.rectangle((2, 21 + f, 4, 22), fill=(20, 18, 28))
            g.rectangle((7, 22 - f, 9, 22), fill=(20, 18, 28))
        elif kind == 3:
            g.ellipse((3, 7, 8, 12), fill=(40, 30, 24))                                       # hair
            g.rectangle((2, 12, 9, 17), fill=(64, 128, 232))                                  # shirt
            g.line((2, 12, 2, 17), fill=(110, 170, 250))
            g.rectangle((3, 18, 8, 20), fill=(48, 58, 108))                                   # jeans
            g.rectangle((3, 20 + f, 4, 21 + f), fill=(240, 240, 250))
            g.rectangle((7, 21 - f, 8, 22 - f), fill=(240, 240, 250))
        else:
            g.ellipse((3, 7, 8, 12), fill=(40, 30, 24))
            g.rectangle((5, 12, 6, 14), fill=(40, 30, 24))                                    # pony tail
            g.polygon([(3, 12), (8, 12), (10, 20), (1, 20)], fill=(240, 110, 170))            # dress
            g.line((3, 13, 2, 19), fill=(255, 160, 206))
            g.rectangle((3, 20, 4, 21 + f), fill=(250, 220, 120))
            g.rectangle((7, 20, 8, 22 - f), fill=(250, 220, 120))
    return _sprite(12, 23, d)


KINDS = [0, 2, 1, 3, 2, 0, 4, 1, 2, 0, 1, 2]


def crowd(t: float, n: int, period: float = 4.0, gate_x: float = CX, end_y: float = FLOOR - 2,
          spread: float = 120, narrow: float = 38, start_y: float = H + 14, seed: int = 0):
    """People walking away from the camera into the gate, evenly spaced, nearest drawn last."""
    out = []
    for i in range(n):
        p = (t / period + i / n + (i * 0.37 % 0.06)) % 1
        lane = ((i * 37 + seed * 11) % 9 - 4) / 4
        x = gate_x + lane * spread + (lane * narrow - lane * spread) * p
        y = start_y + (end_y - start_y) * p
        out.append((person(KINDS[(i + seed) % len(KINDS)], int(t * 6 + i) % 2), x, y - 12, y))
    out.sort(key=lambda a: a[3])
    return [(s, x, y) for s, x, y, _ in out]


# ---------------------------------------------------------------- the season ------------
BULBS = [(255, 138, 216), (245, 211, 107), (90, 222, 232), (255, 255, 255)]
PURPLE = [(62, 38, 116), (96, 62, 170), (140, 104, 220)]


@lru_cache(maxsize=16)
def gate(w: int = 150, frame: int = 0, shut: bool = False) -> Image.Image:
    """A festive entrance arch: two pillars, a bulb-lit arch, a lit floor inside."""
    h = int(w * 0.9)
    pw = w // 7
    top = h // 3

    def d(g):
        g.ellipse((0, 0, w - 1, 2 * top + 10), fill=(120, 80, 200))                          # arch band
        g.ellipse((pw, pw, w - 1 - pw, 2 * top + 10 - pw // 2), fill=(30, 22, 58))           # inside
        g.rectangle((pw, top + 4, w - 1 - pw, h - 1), fill=(30, 22, 58))
        for i, col in enumerate(((44, 32, 80), (66, 48, 108), (96, 70, 140))):              # lit floor inside
            y = h - 22 + i * 7
            g.rectangle((pw, y, w - 1 - pw, h - 1), fill=col)
        for k in range(15):                                                                  # bulbs on the arch
            a = math.pi + math.pi * (k + 0.5) / 15
            bx = w / 2 + (w / 2 - pw / 2) * math.cos(a)
            by = top + 5 + (top + 5 - pw / 2) * math.sin(a)
            g.rectangle((bx - 1, by - 1, bx + 1, by + 1), fill=BULBS[(k + frame) % 4])
        for x0 in (0, w - pw):                                                               # pillars
            g.rectangle((x0, top, x0 + pw - 1, h - 1), fill=PURPLE[1])
            g.rectangle((x0, top, x0 + 2, h - 1), fill=PURPLE[2])
            g.rectangle((x0 + pw - 3, top, x0 + pw - 1, h - 1), fill=PURPLE[0])
            g.rectangle((x0, top - 6, x0 + pw - 1, top - 1), fill=A.GOLD[2])
            g.line((x0, top - 6, x0 + pw - 1, top - 6), fill=A.GOLD[3])
            g.rectangle((x0, h - 9, x0 + pw - 1, h - 1), fill=A.GOLD[1])
            g.line((x0, h - 9, x0 + pw - 1, h - 9), fill=A.GOLD[3])
            for y in range(top + 6, h - 12, 9):                                              # pillar bulbs
                g.rectangle((x0 + pw // 2 - 1, y, x0 + pw // 2, y + 1), fill=BULBS[(y // 9 + frame) % 4])
        if shut:                                                                             # closed shutter
            for y in range(top + 2, h - 1, 5):
                g.rectangle((pw, y, w - 1 - pw, y + 3), fill=(120, 124, 146))
                g.line((pw, y, w - 1 - pw, y), fill=(160, 164, 186))
    return _sprite(w, h, d)


@lru_cache(maxsize=64)
def wheel(step: int, r: int = 44) -> Image.Image:
    """A Ferris wheel; step 0..47 turns it one cabin gap at a time."""
    s = 2 * r + 12
    c = s / 2

    def d(g):
        g.line((c, c, c - r * 0.55, s - 1), fill=(150, 150, 190), width=3)                  # legs
        g.line((c, c, c + r * 0.55, s - 1), fill=(150, 150, 190), width=3)
        g.ellipse((c - r, c - r, c + r, c + r), outline=(220, 220, 246), width=2)
        g.ellipse((c - r + 6, c - r + 6, c + r - 6, c + r - 6), outline=(150, 150, 200))
        for k in range(10):
            a = 2 * math.pi * k / 10 + step * 2 * math.pi / 480
            ex, ey = c + r * math.cos(a), c + r * math.sin(a)
            g.line((c, c, ex, ey), fill=(150, 150, 200))
            g.rectangle((ex - 3, ey, ex + 3, ey + 5), fill=BULBS[k % 3])
        g.ellipse((c - 4, c - 4, c + 4, c + 4), fill=A.GOLD[2])
    return _sprite(int(s), int(s), d)


def plaza(img: Image.Image, t: float, lights: bool = True, skyline: bool = True) -> None:
    """Night sky, a far skyline, the paved plaza and a string of bulbs."""
    A.night(img, t, bottom=200)
    d = ImageDraw.Draw(img)
    if skyline:
        for x, w, h in ((0, 30, 50), (26, 22, 78), (46, 34, 40), (78, 20, 96), (96, 40, 56),
                        (150, 26, 66), (174, 36, 46), (206, 22, 88), (226, 44, 54)):
            d.rectangle((x, FLOOR - h, x + w, FLOOR), fill=(30, 26, 62))
            for wy in range(FLOOR - h + 6, FLOOR - 4, 8):
                for wx in range(x + 4, x + w - 3, 7):
                    if (wx * 7 + wy * 3) % 5:
                        d.rectangle((wx, wy, wx + 1, wy + 2), fill=(90, 80, 130))
    d.rectangle((0, FLOOR, W, H), fill=(46, 38, 80))
    for k in range(9):                                                                       # tiles in depth
        y = FLOOR + int(4 + (k ** 1.7) * 4.2)
        if y < H:
            d.line((0, y, W, y), fill=(62, 52, 104))
    for k in range(-6, 7):
        d.line((CX + k * 10, FLOOR, CX + k * 70, H), fill=(62, 52, 104))
    if lights:
        for side in (0, 1):
            px = 6 if side == 0 else W - 7
            d.rectangle((px - 1, 92, px + 1, FLOOR), fill=(70, 66, 110))
        pts = [(x, 96 + 18 * math.sin(math.pi * x / W)) for x in range(6, W - 6, 4)]
        d.line(pts, fill=(80, 76, 120))
        for i, (x, y) in enumerate(pts[1::3]):
            d.rectangle((x - 1, y + 1, x + 1, y + 3), fill=BULBS[(i + int(t * 3)) % 4])


def season(img, t, wheel_x=212, gate_w=150):
    plaza(img, t)
    A.paste(img, wheel(int(t * 40) % 48), wheel_x, FLOOR - 62)
    A.paste(img, gate(gate_w, int(t * 4) % 4), CX, FLOOR - int(gate_w * 0.9) / 2)


# ---------------------------------------------------------------- objects ---------------
@lru_cache(maxsize=24)
def calendar(cols: int, rows: int, bw: int, bh: int, lit: int, gap: int = 2) -> Image.Image:
    """A wall calendar; days light up from the top right (Arabic order)."""
    cw, ch = cols * (bw + gap) + gap + 4, rows * (bh + gap) + gap + 16

    def d(g):
        g.rectangle((0, 4, cw - 1, ch - 1), fill=(236, 232, 246))
        g.rectangle((0, 4, cw - 1, 14), fill=(210, 52, 66))
        g.line((0, 4, cw - 1, 4), fill=(240, 100, 110))
        for x in range(8, cw - 6, max(12, cw // 6)):
            g.rectangle((x, 0, x + 2, 8), fill=(70, 66, 90))
        for i in range(cols * rows):
            r, c = divmod(i, cols)
            x1 = cw - 3 - gap - c * (bw + gap)
            y0 = 16 + gap + r * (bh + gap)
            on = i < lit
            g.rectangle((x1 - bw + 1, y0, x1, y0 + bh - 1), fill=(250, 206, 80) if on else (204, 200, 224))
            if on:
                g.line((x1 - bw + 1, y0, x1, y0), fill=(255, 236, 150))
    return _sprite(cw, ch, d)


@lru_cache(maxsize=64)
def clock(step: int, r: int = 44) -> Image.Image:
    """A wall clock; step 0..59 is the minute hand."""
    s = 2 * r + 4
    c = s / 2

    def d(g):
        g.ellipse((0, 0, s - 1, s - 1), fill=(96, 62, 170))
        g.ellipse((5, 5, s - 6, s - 6), fill=(244, 240, 252))
        for k in range(12):
            a = 2 * math.pi * k / 12
            g.line((c + (r - 10) * math.sin(a), c - (r - 10) * math.cos(a),
                    c + (r - 5) * math.sin(a), c - (r - 5) * math.cos(a)), fill=(60, 50, 90), width=2)
        a = 2 * math.pi * step / 60
        g.line((c, c, c + (r - 12) * math.sin(a), c - (r - 12) * math.cos(a)), fill=(30, 26, 50), width=3)
        b = 2 * math.pi * (8 + step / 60) / 12
        g.line((c, c, c + (r - 24) * math.sin(b), c - (r - 24) * math.cos(b)), fill=(210, 52, 66), width=4)
        g.ellipse((c - 3, c - 3, c + 3, c + 3), fill=(30, 26, 50))
    return _sprite(int(s), int(s), d)


@lru_cache(maxsize=64)
def stopwatch(step: int, r: int = 34) -> Image.Image:
    s = 2 * r + 4
    c = s / 2 + 8

    def d(g):
        g.rectangle((c - 5, 0, c + 5, 6), fill=A.GOLD[2])                                    # button
        g.rectangle((c - 2, 6, c + 2, 10), fill=A.GOLD[1])
        g.ellipse((0, 8, s - 1, s + 7), fill=A.GOLD[2])
        g.ellipse((4, 12, s - 5, s + 3), fill=(244, 240, 252))
        for k in range(12):
            a = 2 * math.pi * k / 12
            g.point((s / 2 + (r - 7) * math.sin(a), c - (r - 7) * math.cos(a)), fill=(60, 50, 90))
        a = 2 * math.pi * step / 60
        g.line((s / 2, c, s / 2 + (r - 9) * math.sin(a), c - (r - 9) * math.cos(a)), fill=(210, 52, 66), width=3)
        g.ellipse((s / 2 - 3, c - 3, s / 2 + 3, c + 3), fill=(30, 26, 50))
    return _sprite(int(s), int(s) + 8, d)


@lru_cache(maxsize=4)
def post(green: bool) -> Image.Image:
    def d(g):
        g.rectangle((0, 6, 15, 49), fill=(120, 124, 150))
        g.rectangle((0, 6, 3, 49), fill=(170, 174, 200))
        g.rectangle((12, 6, 15, 49), fill=(86, 90, 114))
        g.rectangle((0, 0, 15, 7), fill=(70, 74, 96))
        g.rectangle((4, 12, 11, 17), fill=(60, 230, 120) if green else (230, 60, 70))
    return _sprite(16, 50, d)


@lru_cache(maxsize=24)
def arm(deg: int) -> Image.Image:
    """The barrier arm, hinged at its left end, lifted by deg degrees."""
    L = 70
    s = 2 * L + 8

    def d(g):
        a = math.radians(deg)
        ex, ey = s / 2 + L * math.cos(a), s / 2 - L * math.sin(a)
        g.line((s / 2, s / 2, ex, ey), fill=(240, 240, 250), width=5)
        for k in range(1, 5, 2):                                                             # red stripes
            x0, y0 = s / 2 + L * k / 5 * math.cos(a), s / 2 - L * k / 5 * math.sin(a)
            x1, y1 = s / 2 + L * (k + 1) / 5 * math.cos(a), s / 2 - L * (k + 1) / 5 * math.sin(a)
            g.line((x0, y0, x1, y1), fill=(220, 50, 64), width=5)
    return _sprite(int(s), int(s), d)


@lru_cache(maxsize=32)
def phone(step: int) -> Image.Image:
    """A phone playing a video: a mini gate on the screen and the progress bar (step 0..30)."""
    def d(g):
        g.rounded_rectangle((0, 0, 75, 141), 10, fill=(34, 34, 46))
        g.rounded_rectangle((1, 1, 74, 140), 9, outline=(80, 80, 104))
        g.rectangle((5, 12, 70, 126), fill=(18, 16, 40))                                    # screen
        for i, col in enumerate(((18, 16, 40), (24, 20, 52), (30, 24, 62))):
            g.rectangle((5, 12 + i * 20, 70, 126), fill=col)
        g.rectangle((5, 92, 70, 126), fill=(46, 38, 80))
        g.rectangle((20, 60, 26, 92), fill=PURPLE[1])                                        # mini gate
        g.rectangle((49, 60, 55, 92), fill=PURPLE[1])
        g.arc((20, 44, 55, 76), 180, 360, fill=(120, 80, 200), width=5)
        for k in range(5):
            g.point((24 + k * 7, 49 + abs(2 - k) * 2), fill=BULBS[k % 4])
        g.rectangle((8, 118, 67, 120), fill=(80, 80, 104))                                   # progress bar
        g.rectangle((8, 118, 8 + int(59 * step / 30), 120), fill=(230, 50, 64))
        g.rectangle((30, 4, 45, 6), fill=(60, 60, 80))                                       # speaker
        g.ellipse((33, 130, 42, 137), outline=(80, 80, 104))
    return _sprite(76, 142, d)


@lru_cache(maxsize=1)
def sun() -> Image.Image:
    def d(g):
        for k in range(12):
            a = k * math.pi / 6
            g.line((24 + 17 * math.cos(a), 24 + 17 * math.sin(a), 24 + 23 * math.cos(a), 24 + 23 * math.sin(a)),
                   fill=(255, 200, 70), width=3)
        g.ellipse((10, 10, 38, 38), fill=(255, 206, 80))
        g.ellipse((13, 13, 28, 28), fill=(255, 232, 140))
    return _sprite(49, 49, d)


@lru_cache(maxsize=1)
def moon() -> Image.Image:
    def d(g):
        g.ellipse((0, 0, 29, 29), fill=(244, 236, 200))
        g.ellipse((9, -3, 35, 23), fill=(0, 0, 0, 0))
        g.point((6, 14), fill=(214, 204, 170))
        g.point((9, 21), fill=(214, 204, 170))
    return _sprite(30, 30, d)


@lru_cache(maxsize=8)
def tower(kind: int) -> Image.Image:
    """Generic tall towers for the closing skyline."""
    if kind == 0:
        w, h = 34, 190

        def d(g):
            g.polygon([(4, h - 1), (10, 40), (17, 0), (24, 40), (30, h - 1)], fill=(52, 46, 100))
            g.line((10, 40, 4, h - 1), fill=(86, 78, 150))
            for y in range(50, h - 6, 7):
                for x in range(10, 26, 5):
                    if (x + y) % 3:
                        g.rectangle((x, y, x + 1, y + 2), fill=(255, 214, 110))
            g.rectangle((16, 0, 18, 6), fill=(255, 90, 110))
    elif kind == 1:
        w, h = 44, 160

        def d(g):
            g.rectangle((4, 30, 40, h - 1), fill=(46, 42, 92))
            g.rectangle((4, 30, 8, h - 1), fill=(80, 74, 140))
            g.polygon([(4, 30), (22, 10), (40, 30)], fill=(64, 58, 120))
            for y in range(38, h - 6, 8):
                for x in range(11, 38, 6):
                    if (x * 3 + y) % 4:
                        g.rectangle((x, y, x + 2, y + 3), fill=(120, 220, 240) if y % 3 else (255, 214, 110))
    else:
        w, h = 30, 110

        def d(g):
            g.rectangle((2, 0, 28, h - 1), fill=(40, 36, 80))
            g.rectangle((2, 0, 5, h - 1), fill=(70, 64, 124))
            for y in range(6, h - 6, 8):
                for x in range(8, 26, 6):
                    if (x + y * 7) % 3:
                        g.rectangle((x, y, x + 2, y + 3), fill=(255, 214, 110))
    return _sprite(w, h, d)


def fireworks(img: Image.Image, t: float, n: int = 4) -> None:
    d = ImageDraw.Draw(img)
    spots = [(70, 120), (200, 110), (130, 150), (230, 170), (40, 180)]
    for b in range(n):
        p = ((t + b * 0.55) % 1.8) / 1.8
        if p > 0.85:
            continue
        x, y = spots[b % len(spots)]
        r = 4 + 34 * P.ease(p / 0.7)
        col = BULBS[b % 3] if p < 0.6 else tuple(int(c * 0.6) for c in BULBS[b % 3])
        for k in range(14):
            a = 2 * math.pi * k / 14 + b
            px, py = x + r * math.cos(a), y + r * math.sin(a) + 10 * p * p
            d.rectangle((px - 1, py - 1, px + 1, py + 1), fill=col)
            qx, qy = x + r * 0.6 * math.cos(a), y + r * 0.6 * math.sin(a) + 8 * p * p
            d.point((qx, qy), fill=(255, 255, 255) if p < 0.4 else col)


def big_x(img: Image.Image, cx: float, cy: float, k: float, size: int = 60) -> None:
    if k <= 0:
        return
    d = ImageDraw.Draw(img)
    L = int(size * k)
    for o in range(-6, 7):
        col = INK if abs(o) > 4 else (240, 56, 76)
        d.line((cx - L + o, cy - L, cx + L + o, cy + L), fill=col)
        d.line((cx + L + o, cy - L, cx - L + o, cy + L), fill=col)


# ---------------------------------------------------------------- beats -----------------
def b_hook(img, t, span):
    season(img, t)
    return crowd(t, 16)


def l_hook(layer, t, at, span):
    k = P.ease((t - 0.3) / max(span * 0.7, 0.8))
    P.label(layer, at(CX, 140), arabic_amount(int(round(1_200_000 * k / 1000)) * 1000), 30)
    if k > 0.95:
        P.label(layer, at(CX, 166), "زائر", 14, SOFT, shade=False)


def b_season_all(img, t, span):
    A.night(img, t, bottom=300)
    A.paste(img, calendar(10, 7, 18, 14, 0), CX, 240)
    big_x(img, CX, 240, P.ease((t - span * 0.5) / 0.25))
    return []


def l_season_all(layer, t, at, span):
    P.label(layer, at(CX, 330), "الموسم كله؟", 20, SOFT)


def b_ten(img, t, span):
    A.night(img, t, bottom=300)
    lit = min(10, int(10 * P.ease((t - 0.2) / max(span * 0.75, 0.8)) + 0.001))
    A.paste(img, calendar(5, 2, 34, 30, lit, gap=4), CX, 260)
    return []


def l_ten(layer, t, at, span):
    lit = min(10, int(10 * P.ease((t - 0.2) / max(span * 0.75, 0.8)) + 0.001))
    P.label(layer, at(CX, 150), arabic_amount(lit), 50)
    P.label(layer, at(CX, 195), "أيام", 18, SOFT, shade=False)
    P.label(layer, at(CX, 330), "إجازة الخريف", 16, (245, 211, 107))


def _sky_arc(t, span):
    """The sun crosses the sky, then the moon: one whole day."""
    p = min(1.0, t / max(span, 0.5))
    if p < 0.5:
        q = p / 0.5
        return sun(), 30 + 210 * q, 150 - 60 * math.sin(math.pi * q)
    q = (p - 0.5) / 0.5
    return moon(), 30 + 210 * q, 150 - 60 * math.sin(math.pi * q)


def b_day(img, t, span):
    season(img, t)
    body, x, y = _sky_arc(t, span)
    return [(body, x, y)] + crowd(t, 22, period=3.2)


def l_day(layer, t, at, span):
    k = P.ease((t - 0.2) / max(span * 0.7, 0.8))
    P.label(layer, at(CX, 250), arabic_amount(int(round(120_000 * k / 100)) * 100), 26)


def b_city(img, t, span):
    plaza(img, t, lights=False, skyline=False)
    for x, fl in ((22, 7), (58, 10), (94, 6)):                               # the small city, left
        A.paste(img, A.building(fl, 12, 30), x, FLOOR - fl * 6 - 2)
    A.paste(img, gate(96, int(t * 4) % 4), 214, FLOOR - 43)
    out = []
    for i in range(18):                                                      # its people walk to the gate
        p = (t / 3.6 + i / 18) % 1
        lane = (i * 5 % 7 - 3) * 6
        x = 60 + 154 * p + lane * (1 - p)
        y = H + 10 + (FLOOR - 2 - H - 10) * p
        out.append((person(KINDS[i % len(KINDS)], int(t * 6 + i) % 2), x, y - 12, y))
    out.sort(key=lambda a: a[3])
    return [(s, x, y) for s, x, y, _ in out]


def l_city(layer, t, at, span):
    P.label(layer, at(60, 180), "مدينة", 16, SOFT)
    P.label(layer, at(214, 225), "الموسم", 14, (245, 211, 107))


def b_hour(img, t, span):
    plaza(img, t)
    step = int(60 * min(1.0, t / max(span * 0.85, 0.6))) % 60 if t < span * 0.85 else 0
    A.paste(img, clock(step), CX, 200)
    return crowd(t, 14, period=3.0, end_y=FLOOR + 8, narrow=80)


def l_hour(layer, t, at, span):
    k = P.ease((t - 0.2) / max(span * 0.7, 0.8))
    P.label(layer, at(CX, 280), arabic_amount(int(round(5000 * k / 10)) * 10), 30)


def b_question(img, t, span):
    plaza(img, t)
    A.paste(img, stopwatch(int(t * 30) % 60), 92, 220)
    return []


def l_question(layer, t, at, span):
    P.label(layer, at(196, 215), "؟", 70 + 4 * math.sin(t * 5))


GAP = 0.72          # seconds between two visitors: 1.2 million in 10 days is 1.39 a second


WINDOW = 5.0        # the stopwatch runs 5 seconds fast during the line: 6 visitors pass


def _virtual(t, span):
    return WINDOW * min(1.0, t / max(span * 0.85, 0.6))


def b_second(img, t, span):
    plaza(img, t, skyline=False)
    v = _virtual(t, span)
    d = ImageDraw.Draw(img)
    d.rectangle((CX - 34, FLOOR - 10, CX + 34, H), fill=(58, 48, 98))       # the lane
    d.line((CX - 34, FLOOR - 10, CX - 34, H), fill=(90, 80, 140))
    d.line((CX + 34, FLOOR - 10, CX + 34, H), fill=(90, 80, 140))
    out, lift = [], 0
    for i in range(0, int(WINDOW / GAP) + 6):                               # person i crosses the bar at (i+1)*GAP
        dv = v - (i + 1) * GAP
        y = 340 - dv * 70                                                    # walking up the lane
        if -0.15 < dv < 0.3:
            lift = max(lift, 80 * (1 - abs(dv - 0.05) / 0.3))
        if FLOOR - 2 < y < H + 14:
            out.append((person(KINDS[i % len(KINDS)], int(t * 8 + i) % 2), CX + (i % 3 - 1) * 4, y - 12, y))
    out.sort(key=lambda a: a[3])
    actors = [(s_, x, y) for s_, x, y, _ in out]
    green = lift > 20
    A.paste(img, post(green), CX - 44, 340)
    A.paste(img, post(green), CX + 44, 340)
    A.paste(img, arm(int(min(80, max(0, lift)))), CX - 44, 326)
    A.paste(img, stopwatch(int((v % 1.0) * 60) if v < WINDOW else 0, r=22), 46, 150)
    return actors


def l_second(layer, t, at, span):
    v = _virtual(t, span)
    n = int(v / GAP + 1e-6)
    P.label(layer, at(CX + 50, 150), arabic_amount(n), 40)
    P.label(layer, at(CX + 50, 185), "زائر" if n < 2 or n > 10 else ("زائرين" if n == 2 else "زوار"), 14, SOFT, shade=False)
    sec = int(v + 1e-6)
    P.label(layer, at(46, 192), ("ثانيتين" if sec == 2 else f"{arabic_amount(sec)} {'ثواني' if 3 <= sec <= 10 else 'ثانية'}"), 12, SOFT, shade=False)


def b_phone(img, t, span):
    plaza(img, t, lights=False)
    k = min(1.0, t / max(span * 0.85, 0.6))
    A.paste(img, phone(int(30 * k)), 82, 230)
    return crowd(t, 12, period=2.6, gate_x=200, spread=50, narrow=20, end_y=FLOOR + 30)


def l_phone(layer, t, at, span):
    k = min(1.0, t / max(span * 0.85, 0.6))
    secs = int(30 * k)
    P.label(layer, at(82, 268), f"٠:{arabic_amount(secs).rjust(2, '٠')}", 12, (238, 236, 250), shade=False)
    P.label(layer, at(200, 190), arabic_amount(int(41 * k)), 46)
    P.label(layer, at(200, 230), "زائر", 14, SOFT, shade=False)


def b_hours(img, t, span):
    day = t < span * 0.45
    if day:
        d = ImageDraw.Draw(img)
        for i, col in enumerate(((70, 130, 200), (96, 156, 216), (130, 180, 228), (170, 206, 236))):
            d.rectangle((0, i * 75, W, FLOOR), fill=col)
        d.rectangle((0, FLOOR, W, H), fill=(150, 140, 160))
        for k in range(9):
            y = FLOOR + int(4 + (k ** 1.7) * 4.2)
            if y < H:
                d.line((0, y, W, y), fill=(130, 120, 146))
        A.paste(img, sun(), 60, 120)
        A.paste(img, wheel(0), 212, FLOOR - 62)
        A.paste(img, gate(150, 0, shut=True), CX, FLOOR - 67.5)
        return []
    season(img, t)
    return [(moon(), 60, 120)] + crowd(t, 30, period=3.0)


def l_hours(layer, t, at, span):
    if t < span * 0.45:
        P.label(layer, at(CX, 330), "الصبح", 18, (40, 36, 80), shade=False)
    else:
        P.label(layer, at(CX, 160), "العصر لين بعد نص الليل", 15, (245, 211, 107))


def b_close(img, t, span):
    A.night(img, t, bottom=200)
    fireworks(img, t)
    d = ImageDraw.Draw(img)
    d.rectangle((0, FLOOR + 20, W, H), fill=(46, 38, 80))
    A.paste(img, wheel(int(t * 40) % 48, r=40), 46, FLOOR - 30)
    for x, kind in ((96, 2), (128, 0), (170, 1), (214, 2), (248, 1)):
        tw = tower(kind)
        A.paste(img, tw, x, FLOOR + 20 - tw.height / 2)
    return crowd(t, 14, period=4.0, end_y=FLOOR + 30, narrow=110, spread=130)


BEATS = [(b_hook, l_hook, False), (b_season_all, l_season_all, True), (b_ten, l_ten, True),
         (b_day, l_day, True), (b_city, l_city, True), (b_hour, l_hour, True),
         (b_question, l_question, True), (b_second, l_second, True), (b_phone, l_phone, True),
         (b_hours, l_hours, True), (b_close, None, True), (b_close, None, False)]
ZOOMS = [(1.2, 1.0), (1.0, 1.06), (1.0, 1.06), (1.0, 1.05), (1.05, 1.0), (1.0, 1.06), (1.0, 1.08),
         (1.0, 1.05), (1.0, 1.05), (1.0, 1.04), (1.0, 1.1), (1.1, 1.16)]


def main() -> None:
    audio, out = sys.argv[1], sys.argv[2]
    P.make("riyadh season per second", BEATS, ZOOMS, Path(out), audio=None if audio == "-" else Path(audio),
           focus=(CX, 270))


if __name__ == "__main__":
    main()
