"""The falcon Short in the pixel look: one drawn beat per narration line.

    PIXEL_SCALE=4 PIXEL_FPS=30 python scripts/pixel_falcon.py narration.m4a out.mp4
    python scripts/pixel_falcon.py - out.mp4          (no voice: 3 s a line, for checking)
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
from shorts import falcon_art as F  # noqa: E402

INK = A.INK
W, H = P.GW, P.GH
CX = W // 2
GROUND = 392
SLATE, SLATE_D, CHEST, BAR = (92, 100, 122), (58, 64, 84), (236, 228, 212), (150, 140, 128)
YELLOW = (246, 196, 60)


def _sprite(w, h, draw, flip=False):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im))
    im = Image.fromarray(A._outline(np.array(im)), "RGBA")
    return im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im


# ---------------------------------------------------------------- sprites ---------------
@lru_cache(maxsize=4)
def falcon_perched(flip: bool = False, head_side: bool = False) -> Image.Image:
    """A shaheen sitting, facing left: slate back, pale barred chest, dark moustache mark,
    yellow cere and feet."""
    def d(g):
        g.polygon([(22, 70), (30, 92), (38, 92), (40, 70)], fill=SLATE_D)                  # tail
        g.ellipse((10, 26, 46, 76), fill=CHEST)                                             # body
        for y in range(40, 72, 5):
            g.line((14, y, 40, y), fill=BAR)
        g.polygon([(28, 28), (50, 36), (48, 74), (34, 80), (26, 60)], fill=SLATE)           # wing
        for k in range(4):
            g.line((32 + k * 4, 46 + k * 6, 46, 50 + k * 6), fill=SLATE_D)
        g.ellipse((12, 6, 40, 34), fill=SLATE)                                              # head
        g.polygon([(14, 18), (20, 32), (24, 22)], fill=SLATE_D)                             # moustache
        g.ellipse((14, 24, 30, 36), fill=CHEST)
        if head_side:
            g.ellipse((22, 12, 32, 22), fill=YELLOW)
            g.ellipse((24, 14, 30, 20), fill=INK)
            g.polygon([(36, 18), (44, 20), (38, 26)], fill=YELLOW)
        else:
            g.ellipse((14, 12, 24, 22), fill=YELLOW)                                        # eye ring
            g.ellipse((16, 14, 22, 20), fill=INK)
            g.point((17, 15), fill=(255, 255, 255))
            g.polygon([(12, 18), (4, 22), (10, 26), (14, 24)], fill=YELLOW)                 # cere
            g.polygon([(6, 22), (2, 26), (8, 26)], fill=SLATE_D)                            # hooked beak
        for x in (20, 30):                                                                   # feet
            g.rectangle((x, 76, x + 4, 84), fill=YELLOW)
    return _sprite(56, 96, d, flip)


@lru_cache(maxsize=6)
def falcon_fly(frame: int) -> Image.Image:
    """Seen from below, wings spread; frame 0..3 flaps."""
    up = [0, 6, 10, 6][frame % 4]
    def d(g):
        g.polygon([(40, 30), (4, 20 - up), (0, 26 - up), (36, 40)], fill=SLATE)            # left wing
        g.polygon([(48, 30), (84, 20 - up), (88, 26 - up), (52, 40)], fill=SLATE)          # right wing
        for k in range(3):
            g.line((10 + k * 8, 24 - up + k, 36, 34), fill=SLATE_D)
            g.line((78 - k * 8, 24 - up + k, 52, 34), fill=SLATE_D)
        g.ellipse((36, 18, 52, 50), fill=CHEST)
        for y in range(28, 48, 4):
            g.line((38, y, 50, y), fill=BAR)
        g.polygon([(38, 48), (44, 60), (50, 48)], fill=SLATE_D)                             # tail
        g.ellipse((38, 10, 50, 24), fill=SLATE)
        g.polygon([(42, 10), (44, 4), (46, 10)], fill=YELLOW)
    return _sprite(90, 64, d)


@lru_cache(maxsize=2)
def falcon_dive() -> Image.Image:
    """Wings folded, a teardrop pointing down."""
    def d(g):
        g.polygon([(16, 2), (30, 2), (34, 40), (23, 70), (12, 40)], fill=SLATE)
        g.polygon([(18, 10), (28, 10), (30, 40), (23, 58), (16, 40)], fill=CHEST)
        for y in range(16, 50, 5):
            g.line((18, y, 28, y), fill=BAR)
        g.polygon([(19, 58), (23, 76), (27, 58)], fill=YELLOW)
        g.polygon([(14, 0), (23, -6), (32, 0)], fill=SLATE_D)
    return _sprite(46, 80, d)


@lru_cache(maxsize=4)
def houbara(scale: int = 1) -> Image.Image:
    def d(g):
        s = scale
        g.ellipse((4 * s, 8 * s, 22 * s, 20 * s), fill=(206, 176, 120))                      # body
        for k in range(3):
            g.line(((8 + k * 4) * s, 10 * s, (10 + k * 4) * s, 18 * s), fill=(160, 126, 80))
        g.rectangle((5 * s, 2 * s, 8 * s, 12 * s), fill=(230, 220, 196))                    # neck
        g.rectangle((5 * s, 6 * s, 6 * s, 12 * s), fill=(40, 34, 30))                       # black stripe
        g.ellipse((3 * s, 0, 9 * s, 5 * s), fill=(200, 180, 140))                           # head
        g.point((4 * s, 2 * s), fill=INK)
        g.polygon([(3 * s, 2 * s), (0, 3 * s), (3 * s, 4 * s)], fill=(90, 80, 70))
        for x in (10, 16):
            g.line((x * s, 20 * s, x * s, 24 * s), fill=(150, 120, 80), width=max(1, s))
    return _sprite(26 * scale, 27 * scale, d)


@lru_cache(maxsize=4)
def eye_section(kind: str) -> Image.Image:
    """An eye cut in half: white wall, dark inside, lens in front, retina at the back with the
    sharp-vision spot(s) in pink. kind 'human' (one spot) or 'falcon' (two, one deep)."""
    def d(g):
        g.ellipse((6, 6, 124, 124), fill=(236, 236, 244))
        g.ellipse((14, 14, 116, 116), fill=(24, 24, 44))
        g.arc((16, 16, 114, 114), 120, 240, fill=(220, 120, 140), width=4)                 # retina (back = left)
        g.ellipse((104, 44, 126, 86), fill=(150, 200, 236))                                  # lens (front = right)
        g.ellipse((108, 52, 120, 78), fill=(200, 230, 250))
        pink = (255, 110, 190)
        if kind == "human":
            g.ellipse((12, 58, 24, 70), fill=pink)
        else:
            g.ellipse((12, 58, 24, 70), fill=pink)                                           # deep one
            g.polygon([(16, 60), (8, 64), (16, 68)], fill=(24, 24, 44))                     # the pit
            g.ellipse((22, 26, 32, 36), fill=pink)                                           # second, shallow
    return _sprite(132, 132, d)


@lru_cache(maxsize=1)
def binoculars() -> Image.Image:
    def d(g):
        for x in (4, 40):
            g.rectangle((x, 10, x + 28, 52), fill=(60, 62, 76))
            g.rectangle((x + 4, 14, x + 9, 48), fill=(96, 100, 120))
            g.ellipse((x + 2, 46, x + 26, 60), fill=(150, 200, 236))
        g.rectangle((28, 20, 44, 34), fill=(40, 42, 54))
    return _sprite(74, 64, d)


@lru_cache(maxsize=1)
def car() -> Image.Image:
    def d(g):
        g.polygon([(4, 30), (14, 14), (50, 12), (66, 28), (86, 30), (86, 42), (4, 42)], fill=(236, 236, 244))
        g.polygon([(18, 16), (30, 16), (30, 28), (12, 28)], fill=(120, 170, 220))
        g.polygon([(34, 16), (48, 16), (60, 28), (34, 28)], fill=(120, 170, 220))
        for x in (20, 68):
            g.ellipse((x - 8, 34, x + 8, 50), fill=(30, 30, 40))
            g.ellipse((x - 4, 38, x + 4, 46), fill=(150, 150, 170))
        g.rectangle((80, 32, 86, 36), fill=(255, 220, 120))
    return _sprite(92, 54, d)


@lru_cache(maxsize=1)
def glove_arm() -> Image.Image:
    def d(g):
        g.polygon([(0, 60), (70, 30), (78, 44), (8, 76)], fill=(240, 238, 250))            # sleeve
        g.polygon([(60, 26), (100, 14), (108, 34), (70, 48)], fill=(150, 100, 56))         # glove
        for k in range(3):
            g.line((70 + k * 10, 30 - k * 3, 76 + k * 10, 44 - k * 3), fill=(120, 76, 40))
    return _sprite(112, 80, d)


# ---------------------------------------------------------------- scenery ---------------
def day_sky(img):
    d = ImageDraw.Draw(img)
    for i, col in enumerate(((52, 96, 168), (74, 124, 196), (106, 156, 216), (150, 190, 230))):
        d.rectangle((0, i * 100, W, H), fill=col)


def desert_ground(img, y=GROUND):
    d = ImageDraw.Draw(img)
    for i, (yy, col) in enumerate(((y, (214, 172, 112)), (y + 30, (196, 152, 96)), (y + 64, (176, 132, 80)))):
        pts = [(x, yy + 4 * math.sin(x / 36 + i)) for x in range(0, W + 10, 10)] + [(W, H), (0, H)]
        d.polygon(pts, fill=col)
        d.line(pts[:-2], fill=(236, 200, 140) if i == 0 else (160, 118, 70))


def sunset(img):
    d = ImageDraw.Draw(img)
    for i, col in enumerate(((40, 30, 70), (90, 50, 90), (170, 80, 80), (230, 140, 80))):
        d.rectangle((0, 60 + i * 80, W, H), fill=col)
    d.ellipse((150, 280, 230, 360), fill=(255, 200, 110), outline=INK)


def dashed(d, a, b, colour, dash=6, gap=4, progress=1.0):
    (x0, y0), (x1, y1) = a, b
    L = math.hypot(x1 - x0, y1 - y0) * progress
    n = int(L // (dash + gap)) + 1
    ux, uy = (x1 - x0) / max(math.hypot(x1 - x0, y1 - y0), 1), (y1 - y0) / max(math.hypot(x1 - x0, y1 - y0), 1)
    for k in range(n):
        s = k * (dash + gap)
        e = min(s + dash, L)
        if e > s:
            d.line((x0 + ux * s, y0 + uy * s, x0 + ux * e, y0 + uy * e), fill=colour, width=2)


# ---------------------------------------------------------------- beats -----------------
def _cone(img, origin, target, half, colour=(255, 236, 140), alpha=110):
    """A sight beam from the eye to a point (soft, so it reads as 'looking')."""
    over = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = ImageDraw.Draw(over)
    (ox, oy), (tx, ty) = origin, target
    dx, dy = tx - ox, ty - oy
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    g.polygon([(ox, oy), (tx + nx * half, ty + ny * half), (tx - nx * half, ty - ny * half)], fill=(*colour, alpha))
    img.paste(over, (0, 0), over)


def b_hook(img, t, span):
    day_sky(img)
    desert_ground(img)
    A.paste(img, houbara(2), 205, GROUND - 14)
    fx = 50 + 60 * (t / max(span, 1))
    fy = 150 + 5 * math.sin(t * 2.5)
    k = P.ease((t - span * 0.4) / 0.8)
    if k > 0:
        dashed(ImageDraw.Draw(img), (fx, fy + 6), (205, GROUND - 26), P.PINK, progress=k)
    return [(F.glide(2), fx, fy)]


def b_acuity(img, t, span):
    day_sky(img)
    desert_ground(img)
    d = ImageDraw.Draw(img)
    k = P.ease((t - 0.3) / 1.2)
    for x, val, col in ((80, 1, (236, 236, 244)), (190, 2, P.PINK)):
        h = int(80 * val * k)
        if h < 4:
            continue
        d.rectangle((x - 24, 370 - h, x + 24, 370), fill=INK)
        d.rectangle((x - 22, 372 - h, x + 22, 370), fill=col)
    A.paste(img, F.human_eye(2), 80, 392 - 18)
    return [(F.head(2), 190, 392 - 6)]


def l_acuity(layer, t, at, span):
    k = P.ease((t - 0.3) / 1.2)
    if k > 0.6:
        P.label(layer, at(80, 370 - 80 * k - 16), "مرة", 16, (250, 250, 255))
        P.label(layer, at(190, 370 - 160 * k - 16), "مرتين", 20)


def b_question(img, t, span):
    sunset(img)
    desert_ground(img)
    return [(F.perched(3), 180, GROUND - 70)]


def l_question(layer, t, at, span):
    P.label(layer, at(60, 200), "؟", 80 + 3 * math.sin(t * 5))


def b_eye_human(img, t, span):
    A.night(img, t, bottom=420)
    k = P.ease((t - 0.2) / 0.8)
    if k > 0:
        _cone(img, (CX, 300), (CX, 300 - 170 * k), 14)
    A.paste(img, F.human_eye(6), CX, 330)
    return []


def b_eye_falcon(img, t, span):
    A.night(img, t, bottom=420)
    k = P.ease((t - 0.2) / 0.8)
    eye = (64, 236)                                       # the eye in the big head below
    if k > 0:
        _cone(img, eye, (eye[0] - 60 * k, eye[1] - 150 * k), 16)                  # forward
        _cone(img, eye, (eye[0] + 150 * k, eye[1] - 90 * k), 16, (255, 150, 210))  # to the side
    A.paste(img, F.head(5), CX + 2, 250)
    return []


def l_eye(name):
    def f(layer, t, at, span):
        P.label(layer, at(CX, 418), name, 18, (246, 246, 255))
    return f


def b_binoculars(img, t, span):
    A.night(img, t, bottom=420)
    d = ImageDraw.Draw(img)
    k = P.ease((t - 0.4) / 1.2)
    d.ellipse((140, 170, 250, 280), fill=INK)                                   # magnified view
    d.ellipse((142, 172, 248, 278), fill=(214, 172, 112))
    A.paste(img, F.head(3), 80, 330)
    return [(binoculars(), 70, 220), (houbara(1 if k < 0.33 else 2 if k < 0.66 else 3), 195, 225)]


def b_head_turn(img, t, span):
    day_sky(img)
    desert_ground(img)
    side = int(t * 1.4) % 2 == 1
    A.paste(img, houbara(2), 236 if side else 30, GROUND - 14)
    return [(F.perched(3, flip=side), CX, GROUND - 70)]


SPIRAL_TOP, SPIRAL_BOTTOM = (CX, 110), (CX, GROUND - 14)


def _spiral(p):
    y = SPIRAL_TOP[1] + (SPIRAL_BOTTOM[1] - SPIRAL_TOP[1]) * p
    r = 70 * (1 - p) + 6
    a = p * math.pi * 3
    return CX + r * math.cos(a), y + r * 0.25 * math.sin(a)


def b_straight(img, t, span):
    day_sky(img)
    desert_ground(img)
    A.paste(img, houbara(2), CX, GROUND - 14)
    d = ImageDraw.Draw(img)
    dashed(d, (CX, 140), (CX, GROUND - 32), (250, 250, 255), progress=P.ease(t / 1.0))
    k = P.ease((t - span * 0.6) / 0.25)
    if k > 0:
        L = int(30 * k)
        for o in range(-4, 5):
            col = (150, 20, 40) if abs(o) > 2 else (240, 56, 76)
            d.line((CX - L + o, 260 - L, CX + L + o, 260 + L), fill=col)
            d.line((CX + L + o, 260 - L, CX - L + o, 260 + L), fill=col)
    return [(F.stoop(2), CX, 100)]


def b_spiral(img, t, span):
    day_sky(img)
    desert_ground(img)
    A.paste(img, houbara(2), CX, GROUND - 14)
    p = min(1.0, t / max(span - 0.3, 0.8))
    d = ImageDraw.Draw(img)
    pts = [_spiral(q / 100 * p) for q in range(101)]
    for a, b in zip(pts, pts[1:]):
        d.line((a, b), fill=P.PINK, width=2)
    x, y = _spiral(p)
    return [(F.stoop(2), x, y - 30)]


def b_speed(img, t, span):
    day_sky(img)
    desert_ground(img)
    d = ImageDraw.Draw(img)
    for k in range(12):                                                         # speed streaks
        x = 92 + (k * 17) % 90
        y = (k * 53 + t * 900) % 420
        d.line((x, y, x, y + 26), fill=(230, 240, 255))
    return [(F.stoop(3), CX, 220 + 6 * math.sin(t * 9))]


def l_speed(layer, t, at, span):
    v = int(round(320 * P.ease((t - 0.2) / 1.4)))
    P.label(layer, at(CX, 360), f"{arabic_amount(v)} كم بالساعة", 24)


def b_car(img, t, span):
    day_sky(img)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 330, W, H), fill=(70, 72, 84))
    for x in range(int(-t * 120) % 40 - 40, W, 40):
        d.rectangle((x, 372, x + 22, 376), fill=(240, 240, 240))
    k = P.ease((t - 0.3) / 1.2)
    for y, val, col in ((150, 120, (236, 236, 244)), (200, 320, P.PINK)):
        w = int(200 * val / 320 * k)
        if w < 4:
            continue
        d.rectangle((30, y - 12, 30 + w, y + 12), fill=INK)
        d.rectangle((31, y - 11, 29 + w, y + 11), fill=col)
    return [(car(), 80 + 20 * math.sin(t), 352), (F.glide(2), 190 + 30 * math.sin(t * 2), 270)]


def l_car(layer, t, at, span):
    k = P.ease((t - 0.3) / 1.2)
    if k > 0.5:
        P.label(layer, at(30 + 200 * 120 / 320 + 22, 150), "١٢٠", 14, (250, 250, 255))
        P.label(layer, at(120, 200), "٣٢٠", 16, (60, 20, 50), shade=False)


def b_close(img, t, span):
    sunset(img)
    desert_ground(img)
    return [(F.perched(3), 110, GROUND - 70)]


BEATS = [(b_hook, None, False), (b_acuity, l_acuity, True), (b_question, l_question, True),
         (b_eye_human, l_eye("إحنا: مكان واحد للنظر الحاد"), True), (b_eye_falcon, l_eye("الصقر: مكانين"), False),
         (b_binoculars, None, True), (b_head_turn, None, True), (b_straight, None, True),
         (b_spiral, None, False), (b_speed, l_speed, True), (b_car, l_car, True),
         (b_close, None, True), (b_close, None, False)]
ZOOMS = [(1.15, 1.0), (1.0, 1.05), (1.0, 1.08), (1.0, 1.06), (1.06, 1.1), (1.0, 1.08), (1.1, 1.0),
         (1.0, 1.04), (1.04, 1.0), (1.0, 1.08), (1.0, 1.05), (1.0, 1.12), (1.12, 1.18)]


def main() -> None:
    audio, out = sys.argv[1], sys.argv[2]
    P.make("falcon eyes", BEATS, ZOOMS, Path(out), audio=None if audio == "-" else Path(audio), focus=(CX, 260))


if __name__ == "__main__":
    main()
