"""The Murabbaniyah Short in the pixel look: one drawn beat per narration line.

    python scripts/pixel_murabba.py narration.m4a out.mp4       (PIXEL_SCALE=4 PIXEL_FPS=30 for upload)
    python scripts/pixel_murabba.py - out.mp4                   (no voice: 3 s a line, for checking)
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
GROUND = 380


def _sprite(w: int, h: int, draw) -> Image.Image:
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im))
    c = np.array(im)
    return Image.fromarray(A._outline(c), "RGBA")


# ---------------------------------------------------------------- sprites ---------------
@lru_cache(maxsize=1)
def tent() -> Image.Image:
    def d(g):
        g.polygon([(4, 62), (20, 14), (80, 6), (140, 14), (156, 62)], fill=(34, 28, 32))
        for x in range(24, 140, 12):
            g.line((x, 12, x - 6 + (x - 80) // 8, 62), fill=(48, 40, 44))
        g.rectangle((56, 30, 104, 62), fill=(214, 124, 52))            # warm inside
        g.rectangle((60, 34, 100, 62), fill=(240, 160, 70))
        g.line((80, 6, 80, 62), fill=(120, 86, 56), width=2)            # pole
        for x in (56, 104):
            g.line((x, 28, x, 62), fill=(120, 86, 56), width=2)
    return _sprite(162, 66, d)


@lru_cache(maxsize=4)
def fire(frame: int) -> Image.Image:
    def d(g):
        g.line((6, 40, 40, 30), fill=(110, 70, 40), width=5)            # logs
        g.line((8, 30, 42, 40), fill=(90, 56, 32), width=5)
        sway = [0, 2, -1, 1][frame % 4]
        g.polygon([(10, 34), (14 + sway, 14), (20, 22), (24 + sway, 4), (30, 20), (34 - sway, 12), (36, 34)], fill=(230, 70, 40))
        g.polygon([(15, 34), (19 + sway, 20), (24, 26), (27 + sway, 12), (31, 34)], fill=(250, 160, 50))
        g.polygon([(20, 34), (23 + sway, 24), (27, 34)], fill=(255, 236, 140))
    return _sprite(48, 46, d)


@lru_cache(maxsize=1)
def dallah() -> Image.Image:
    def d(g):
        gold = A.GOLD
        g.polygon([(10, 40), (12, 22), (18, 18), (24, 22), (26, 40)], fill=gold[2])     # body
        g.line((12, 26, 12, 38), fill=gold[3])
        g.polygon([(14, 18), (16, 8), (20, 8), (22, 18)], fill=gold[1])                 # neck
        g.ellipse((15, 2, 21, 8), fill=gold[3])                                          # lid
        g.line((10, 24, 2, 12), fill=gold[2], width=2)                                   # spout
        g.line((26, 22, 32, 30), fill=gold[1], width=2)                                  # handle
        g.line((32, 30, 26, 38), fill=gold[1], width=2)
        g.rectangle((8, 40, 28, 42), fill=gold[0])
    return _sprite(36, 46, d)


@lru_cache(maxsize=1)
def man_farwa() -> Image.Image:
    """A man sitting, seen from behind and the side: brown farwa with a cream fur collar,
    red-and-white shemagh. No face."""
    def d(g):
        g.polygon([(8, 60), (10, 30), (18, 22), (34, 22), (42, 30), (46, 60)], fill=(120, 76, 44))   # farwa
        g.polygon([(14, 26), (20, 20), (32, 20), (38, 26), (32, 30), (20, 30)], fill=(236, 222, 190))  # fur
        for y in range(34, 58, 6):
            g.line((12, y, 44, y), fill=(100, 62, 36))
        g.ellipse((16, 4, 36, 24), fill=(206, 52, 70))                                     # shemagh
        for k in range(18, 36, 4):
            g.line((k, 6, k + 2, 22), fill=(240, 238, 250))
        g.polygon([(16, 14), (12, 30), (20, 22)], fill=(206, 52, 70))
        g.rectangle((10, 58, 48, 64), fill=(84, 52, 30))
    return _sprite(56, 68, d)


@lru_cache(maxsize=1)
def mud_house() -> Image.Image:
    def d(g):
        g.rectangle((4, 24, 96, 84), fill=(190, 140, 92))
        g.rectangle((4, 24, 96, 30), fill=(214, 166, 112))
        for x in range(6, 96, 12):                                      # Najdi crenellations
            g.polygon([(x, 24), (x + 5, 12), (x + 10, 24)], fill=(214, 166, 112))
        for x in (18, 44, 70):                                          # triangle vents
            g.polygon([(x, 44), (x + 5, 36), (x + 10, 44)], fill=(60, 40, 30))
        g.rectangle((40, 58, 60, 84), fill=(110, 70, 40))               # wooden door
        for y in range(62, 84, 5):
            g.line((41, y, 59, y), fill=(140, 92, 54))
        g.rectangle((0, 84, 100, 88), fill=(150, 108, 70))
    return _sprite(104, 92, d)


@lru_cache(maxsize=1)
def scroll() -> Image.Image:
    def d(g):
        g.rectangle((10, 8, 90, 62), fill=(238, 218, 172))
        for y in range(18, 56, 8):
            g.line((18, y, 82, y), fill=(196, 170, 120))
        for x in (4, 86):
            g.rectangle((x, 2, x + 10, 68), fill=(206, 180, 128))
            g.line((x + 2, 4, x + 2, 66), fill=(232, 210, 160))
    return _sprite(100, 72, d)


@lru_cache(maxsize=1)
def flashlight() -> Image.Image:
    def d(g):
        g.rectangle((6, 2, 22, 48), fill=(96, 100, 120))
        g.rectangle((8, 2, 11, 48), fill=(150, 154, 176))
        g.rectangle((2, 48, 26, 62), fill=(70, 74, 92))
        g.rectangle((4, 60, 24, 64), fill=(255, 240, 160))
        g.rectangle((10, 14, 18, 20), fill=(220, 60, 60))
    return _sprite(30, 68, d)


@lru_cache(maxsize=48)
def flashlight_at(deg: int) -> Image.Image:
    return flashlight().rotate(deg, resample=Image.NEAREST, expand=True)


@lru_cache(maxsize=24)
def thermometer(level: int) -> Image.Image:
    """level 0..60: height of the red column."""
    def d(g):
        g.rectangle((6, 2, 16, 74), fill=(232, 232, 244))
        g.ellipse((2, 70, 20, 88), fill=(214, 50, 60))
        g.rectangle((9, 74 - level, 13, 76), fill=(214, 50, 60))
        for y in range(10, 70, 8):
            g.line((16, y, 19, y), fill=(140, 140, 160))
    return _sprite(24, 92, d)


@lru_cache(maxsize=1)
def star() -> Image.Image:
    def d(g):
        g.polygon([(9, 0), (11, 7), (18, 9), (11, 11), (9, 18), (7, 11), (0, 9), (7, 7)], fill=(255, 244, 190))
        g.rectangle((8, 8, 10, 10), fill=(255, 255, 255))
    return _sprite(20, 20, d)


@lru_cache(maxsize=1)
def sun() -> Image.Image:
    def d(g):
        for k in range(12):
            a = k * math.pi / 6
            g.line((30 + 22 * math.cos(a), 30 + 22 * math.sin(a), 30 + 29 * math.cos(a), 30 + 29 * math.sin(a)),
                   fill=(255, 200, 70), width=3)
        g.ellipse((12, 12, 48, 48), fill=(255, 206, 80))
        g.ellipse((16, 16, 36, 36), fill=(255, 232, 140))
    return _sprite(62, 62, d)


# ---------------------------------------------------------------- scenery ---------------
def desert(img: Image.Image, t: float, dawn: bool = False) -> None:
    A.night(img, t, bottom=300, seed=5)
    d = ImageDraw.Draw(img)
    if dawn:
        for i, col in enumerate(((30, 24, 60), (60, 36, 76), (120, 60, 80), (196, 100, 70))):
            d.rectangle((0, 250 + i * 30, W, GROUND), fill=col)
    for i, (y, col) in enumerate(((GROUND - 10, (120, 86, 70)), (GROUND + 22, (98, 70, 58)), (GROUND + 60, (78, 56, 48)))):
        pts = [(x, y + 6 * math.sin(x / 40 + i)) for x in range(0, W + 10, 10)] + [(W, H), (0, H)]
        d.polygon(pts, fill=col)
        d.line(pts[:-2], fill=(150, 110, 88) if i == 0 else (110, 80, 64))


def wind(img: Image.Image, t: float) -> None:
    d = ImageDraw.Draw(img)
    for k in range(9):
        x = (k * 61 + t * 120) % (W + 60) - 30
        y = 120 + (k * 37) % 220
        d.line((x, y, x + 22, y), fill=(150, 170, 220))
        d.line((x + 26, y, x + 30, y), fill=(110, 130, 190))


# ---------------------------------------------------------------- beats -----------------
def b_hook(img, t, span):
    desert(img, t)
    wind(img, t)
    A.paste(img, tent(), 92, GROUND - 30)
    actors = [(fire(int(t * 8) % 4), 200, GROUND - 14)]
    for k in range(5):                                           # sparks rising
        p = (t * 0.7 + k / 5) % 1
        actors.append((_spark(), 196 + 8 * math.sin(k + t * 3), GROUND - 30 - p * 90))
    return actors


@lru_cache(maxsize=1)
def _spark() -> Image.Image:
    im = Image.new("RGBA", (3, 3), (0, 0, 0, 0))
    im.putpixel((1, 1), (255, 200, 90, 255))
    im.putpixel((1, 0), (255, 140, 60, 255))
    return im


def b_forty(img, t, span):
    desert(img, t)
    d = ImageDraw.Draw(img)
    y, x0, x1 = 300, 30, 240
    d.rectangle((x0 - 2, y - 7, x1 + 2, y + 7), fill=INK)
    d.rectangle((x0, y - 5, x1, y + 5), fill=(70, 64, 120))
    k = P.ease((t - 0.3) / max(span - 0.7, 0.8))
    d.rectangle((x1 - int((x1 - x0) * k), y - 5, x1, y + 5), fill=P.PINK)
    for i in range(41):                                          # one tick a day
        x = x1 - i * (x1 - x0) / 40
        d.line((x, y - 5, x, y - 2), fill=INK)
    return []


def l_forty(layer, t, at, span):
    k = P.ease((t - 0.3) / max(span - 0.7, 0.8))
    P.label(layer, at(CX, 190), arabic_amount(int(round(40 * k))), 60)
    P.label(layer, at(CX, 245), "يوم", 18, (230, 226, 255), shade=False)
    P.label(layer, at(226, 324), "٧ ديسمبر", 11, (230, 226, 255), shade=False)
    P.label(layer, at(44, 324), "نص يناير", 11, (230, 226, 255), shade=False)


def b_old(img, t, span):
    desert(img, t)
    A.paste(img, scroll(), CX, 240)
    k = P.ease((t - span * 0.55) / 0.25)
    if k > 0:
        d = ImageDraw.Draw(img)
        L = int(48 * k)
        for o in range(-5, 6):
            col = (150, 20, 40) if abs(o) > 3 else (240, 56, 76)
            d.line((CX - L + o, 240 - L, CX + L + o, 240 + L), fill=col)
            d.line((CX + L + o, 240 - L, CX - L + o, 240 + L), fill=col)
    return []


def l_old(layer, t, at, span):
    if t < span * 0.55:
        P.label(layer, at(CX, 240), "؟", 40, (120, 80, 40), shade=False)


def b_300(img, t, span):
    desert(img, t)
    A.paste(img, mud_house(), CX, GROUND - 46)
    return []


def l_300(layer, t, at, span):
    k = P.ease((t - 0.2) / max(span * 0.6, 0.6))
    P.label(layer, at(CX, 150), f"{arabic_amount(int(round(300 * k)))} سنة", 34)


STARS = [(200, 150), (CX, 120), (70, 150)]


def b_stars(img, t, span):
    desert(img, t, dawn=True)
    actors = []
    for i, (x, y) in enumerate(STARS):
        if t > 0.3 + i * span * 0.22:
            tw = 1 if math.sin(t * 5 + i) > -0.6 else 0
            if tw:
                actors.append((star(), x, y))
    return actors


def l_stars(layer, t, at, span):
    for i, (x, y) in enumerate(STARS):
        if t > 0.3 + i * span * 0.22:
            P.label(layer, at(x, y + 26), "١٣ يوم", 12, (255, 236, 190))


def b_question(img, t, span):
    desert(img, t)
    wind(img, t)
    lvl = int(50 - 34 * P.ease(t / max(span, 0.5)))
    return [(thermometer(lvl), 210, 270)]


def l_question(layer, t, at, span):
    P.label(layer, at(100, 230), "؟", 70 + 3 * math.sin(t * 5))


def b_sun(img, t, span):
    d = ImageDraw.Draw(img)
    for i, col in enumerate(((26, 40, 80), (40, 70, 120), (70, 110, 160), (120, 150, 190))):
        d.rectangle((0, 70 + i * 70, W, H), fill=col)
    d.rectangle((0, GROUND - 40, W, H), fill=(170, 130, 90))
    d.line((0, GROUND - 40, W, GROUND - 40), fill=(200, 160, 110))
    sx, sy = 40, 230 - 20 * P.ease(t / 1.2)
    for k in range(6):                                          # long slanted rays
        y0 = sy + 10 + k * 6
        x1 = 120 + k * 26
        d.line((sx + 20, y0, x1, GROUND - 40), fill=(255, 220, 120))
    return [(sun(), sx, sy)]


def _beam(img, tip, angle_deg, k_bright):
    """Light from the lens to the ground: straight down = a small bright spot; tilted = a long,
    dim one (same light, bigger area)."""
    lx, ly = tip
    a = math.radians(angle_deg)
    gx = lx + math.tan(a) * (GROUND - 40 - ly)
    half = 12 + 40 * (1 - math.cos(a)) / (1 - math.cos(math.radians(60)))
    over = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = ImageDraw.Draw(over)
    alpha = int(150 * k_bright)
    g.polygon([(lx - 5, ly), (lx + 5, ly), (gx + half, GROUND - 40), (gx - half, GROUND - 40)],
              fill=(255, 236, 140, alpha // 3))
    g.ellipse((gx - half, GROUND - 46, gx + half, GROUND - 34), fill=(255, 240, 150, alpha))
    img.paste(over, (0, 0), over)


def _night_ground(img, t):
    A.night(img, t, bottom=200)
    d = ImageDraw.Draw(img)
    d.rectangle((0, GROUND - 40, W, H), fill=(110, 84, 70))
    d.line((0, GROUND - 40, W, GROUND - 40), fill=(150, 116, 96))


def b_torch_down(img, t, span):
    _night_ground(img, t)
    _beam(img, (CX, 200), 0, 1.0)
    return [(flashlight_at(180), CX, 166)]


def b_torch_tilt(img, t, span):
    _night_ground(img, t)
    k = P.ease(t / 1.2)
    ang = 60 * k
    tipx = CX - 34 * math.sin(math.radians(ang))
    tipy = 200 - 34 * (1 - math.cos(math.radians(ang)))
    _beam(img, (tipx, tipy), ang, 1.0 - 0.55 * k)
    return [(flashlight_at(int(round(180 - ang))), CX - 34 * math.sin(math.radians(ang)) / 2 - 8 * k, 166 + 4 * k)]


def b_night(img, t, span):
    A.night(img, t, bottom=300)
    d = ImageDraw.Draw(img)
    x0, x1, y = 25, 245, 300
    k = P.ease((t - 0.2) / 1.2)
    night = 0.5 + 0.08 * k                                      # the night's share of the day
    split = x0 + (x1 - x0) * (1 - night)
    d.rectangle((x0 - 2, y - 14, x1 + 2, y + 14), fill=INK)
    d.rectangle((x0, y - 12, split, y + 12), fill=(250, 210, 90))
    d.rectangle((split, y - 12, x1, y + 12), fill=(30, 30, 70))
    for i in range(1, 24):
        x = x0 + (x1 - x0) * i / 24
        d.line((x, y + 8, x, y + 12), fill=INK)
    return []


def l_night(layer, t, at, span):
    P.label(layer, at(CX, 190), "٢١ ديسمبر", 26)
    P.label(layer, at(60, 330), "نهار", 12, (250, 210, 90), shade=False)
    P.label(layer, at(190, 330), "ليل", 12, (190, 190, 255), shade=False)


def b_cool(img, t, span):
    _night_ground(img, t)
    actors = []
    for k in range(7):                                         # warmth leaving the ground
        p = (t * 0.5 + k / 7) % 1
        x = 30 + k * 34 + 4 * math.sin(t * 3 + k)
        if p < 0.9:
            actors.append((_heat(), x, GROUND - 50 - p * 170))
    lvl = int(40 - 26 * P.ease(t / max(span, 0.5)))
    actors.append((thermometer(lvl), 236, 250))
    return actors


@lru_cache(maxsize=1)
def _heat() -> Image.Image:
    def d(g):
        for y in range(0, 22, 2):
            g.point((3 + (1 if (y // 4) % 2 else -1), y), fill=(250, 140, 60))
            g.point((4 + (1 if (y // 4) % 2 else -1), y), fill=(255, 190, 90))
        g.polygon([(0, 4), (4, 0), (8, 4)], fill=(255, 190, 90))
    return _sprite(10, 24, d)


def b_close(img, t, span):
    desert(img, t)
    A.paste(img, tent(), 70, GROUND - 40)
    A.paste(img, man_farwa(), 150, GROUND - 22)
    A.paste(img, dallah(), 236, GROUND - 14)
    actors = [(fire(int(t * 8) % 4), 200, GROUND - 12)]
    for k in range(4):
        p = (t * 0.7 + k / 4) % 1
        actors.append((_spark(), 198 + 6 * math.sin(k + t * 3), GROUND - 28 - p * 80))
    return actors


BEATS = [(b_hook, None, False), (b_forty, l_forty, True), (b_old, l_old, True), (b_300, l_300, True),
         (b_stars, l_stars, True), (b_question, l_question, True), (b_sun, None, True),
         (b_torch_down, None, True), (b_torch_tilt, None, False), (b_night, l_night, True),
         (b_cool, None, True), (b_close, None, True), (b_close, None, False)]
ZOOMS = [(1.2, 1.0), (1.0, 1.05), (1.0, 1.08), (1.08, 1.0), (1.0, 1.06), (1.0, 1.08), (1.0, 1.05),
         (1.0, 1.05), (1.05, 1.0), (1.0, 1.05), (1.0, 1.06), (1.0, 1.12), (1.12, 1.18)]


def main() -> None:
    audio, out = sys.argv[1], sys.argv[2]
    P.make("murabbaniyah winter", BEATS, ZOOMS, Path(out), audio=None if audio == "-" else Path(audio), focus=(CX, 270))


if __name__ == "__main__":
    main()
