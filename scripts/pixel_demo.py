"""Style demo of the pixel look on an approved script (Zamzam), three beats, no voice:
the well and the crowd, how deep it is (a 10-floor building underground), and where the water
comes from (rain on the mountains seeping through the ground to the well).

    python scripts/pixel_demo.py out.mp4
"""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from shorts import pixel as P  # noqa: E402
from shorts.cards import arabic_amount  # noqa: E402

SURFACE = 140
WELL_X = 108
WATER_TOP = 246


def ground(img: Image.Image, wide: bool = False) -> None:
    d = ImageDraw.Draw(img)
    layers = [(SURFACE, 196, (62, 44, 82)), (196, 244, (46, 38, 78)), (244, 300, (30, 27, 60)), (300, 384, (18, 16, 40))]
    for top, bottom, c in layers:
        d.rectangle((0, top, P.GW, bottom), fill=c)
    g = np.random.default_rng(11)
    px = img.load()
    for _ in range(520):                       # dithered grain: sand, then gravel
        x, y = int(g.uniform(0, P.GW)), int(g.uniform(SURFACE + 2, 244))
        base = px[x, y]
        px[x, y] = tuple(min(255, v + 14) for v in base)
    for _ in range(70):
        x, y = int(g.uniform(0, P.GW - 3)), int(g.uniform(200, 242))
        d.rectangle((x, y, x + 2, y + 1), fill=(64, 56, 100))
    for k in range(9):                         # cracks in the rock
        x = int(g.uniform(10, P.GW - 10))
        y = 250
        for _ in range(8):
            nx, ny = x + int(g.integers(-4, 5)), y + int(g.integers(3, 7))
            d.line((x, y, nx, ny), fill=(14, 12, 32))
            x, y = nx, ny
    d.line((0, SURFACE, P.GW, SURFACE), fill=(98, 76, 120))


def well(img: Image.Image, light: P.Light, t: float, water_glow: float = 1.0) -> None:
    d = ImageDraw.Draw(img)
    d.rectangle((WELL_X - 9, SURFACE, WELL_X + 9, WATER_TOP + 14), fill=(70, 64, 104))      # stone lining
    d.rectangle((WELL_X - 6, SURFACE, WELL_X + 6, WATER_TOP + 12), fill=(7, 7, 20))         # shaft
    for y in range(SURFACE + 3, WATER_TOP + 12, 6):
        d.line((WELL_X - 9, y, WELL_X - 7, y), fill=(52, 48, 84))
        d.line((WELL_X + 7, y + 3, WELL_X + 9, y + 3), fill=(52, 48, 84))
    d.rectangle((WELL_X - 13, SURFACE - 7, WELL_X + 13, SURFACE), fill=(120, 112, 160))     # rim
    for x in range(WELL_X - 13, WELL_X + 13, 6):
        d.line((x, SURFACE - 7, x, SURFACE), fill=(84, 78, 124))
    d.line((WELL_X - 13, SURFACE - 7, WELL_X + 13, SURFACE - 7), fill=(160, 152, 200))
    wave = int(1.5 * math.sin(t * 4))
    d.rectangle((WELL_X - 6, WATER_TOP + wave, WELL_X + 6, WATER_TOP + 12), fill=(40, 150, 190))
    d.line((WELL_X - 6, WATER_TOP + wave, WELL_X + 6, WATER_TOP + wave), fill=(170, 250, 255))
    light.glow(WELL_X, WATER_TOP + 6, 26, P.CYAN, 0.55 * water_glow * (0.85 + 0.15 * math.sin(t * 3)))


def crowd(img: Image.Image, t: float) -> None:
    d = ImageDraw.Draw(img)
    g = np.random.default_rng(5)
    colours = [(238, 236, 250), (200, 196, 230), (170, 164, 214)]
    for k in range(46):
        side = -1 if k % 2 else 1
        start = g.uniform(18, 100)
        speed = g.uniform(6, 14)
        x = WELL_X + side * (start - (t * speed) % (start - 16))
        h = int(g.integers(4, 6))
        c = colours[k % 3]
        d.rectangle((x, SURFACE - 1 - h, x + 1, SURFACE - 1), fill=c)
        d.point((x, SURFACE - 2 - h), fill=c)


def rising_drops(img: Image.Image, light: P.Light, t: float) -> None:
    px = img.load()
    for k in range(7):
        p = (t * 0.9 + k / 7) % 1
        y = WATER_TOP - p * (WATER_TOP - SURFACE + 6)
        x = WELL_X - 3 + (k * 5) % 7
        for tail in range(4):
            yy = int(y + tail * 3)
            if SURFACE - 6 < yy < WATER_TOP:
                c = int(255 - tail * 50)
                px[int(x), yy] = (c // 3, c, c)
        light.glow(x, y, 6, P.CYAN, 0.35)


# ---- beat 1: the well and the crowd -------------------------------------------------------
def beat1(img, t, light):
    P.stars(img, t)
    ground(img)
    well(img, light, t)
    crowd(img, t)
    rising_drops(img, light, t)


def beat1_post(img, t):
    P.header(img, "زمزم.. ملايين يشربون منه", "وما يخلص! ليش؟", reveal=t / 0.5)


# ---- beat 2: 30 metres, a 10-floor building underground ----------------------------------
def beat2(img, t, light):
    P.stars(img, t)
    ground(img)
    well(img, light, t)
    d = ImageDraw.Draw(img)
    depth = WATER_TOP + 12 - SURFACE
    grow = P.ease((t - 0.2) / 2.0)
    tip = SURFACE + depth * grow
    d.line((128, SURFACE, 128, tip), fill=P.PINK)
    for y in range(SURFACE, int(tip) + 1, 12):
        d.line((125, y, 131, y), fill=P.PINK)
    light.glow(128, tip, 10, P.PINK, 0.5)
    floors = int(10 * P.ease((t - 0.3) / 2.2) + 0.001)
    fh = depth / 10
    for f in range(floors):
        y0 = SURFACE + f * fh
        d.rectangle((54, y0, 86, y0 + fh), outline=P.VIOLET)
        for wx in (59, 67, 75):
            d.rectangle((wx, y0 + 4, wx + 3, y0 + 7), fill=(255, 220, 120) if (f + wx) % 3 else (90, 80, 160))
    if floors:
        light.glow(70, SURFACE + floors * fh / 2, 22 + floors * 2, P.VIOLET, 0.25)


def beat2_post(img, t):
    P.header(img, "البير عمقه ٣٠ متر بس", "كأنه عمارة ١٠ أدوار تحت الأرض", reveal=t / 0.5)


def beat2_world(img, t):
    depth = WATER_TOP + 12 - SURFACE
    grow = P.ease((t - 0.2) / 2.0)
    n = arabic_amount(round(30 * grow))
    P.big_number(img, 150, SURFACE + depth * grow - 2, f"{n} م", size=22)
    floors = int(10 * P.ease((t - 0.3) / 2.2) + 0.001)
    if floors == 10:
        d = ImageDraw.Draw(img)
        d.fontmode = "1"
        P.text(d, 70, SURFACE - 12, "١٠ أدوار", 11, P.VIOLET)


# ---- beat 3: rain on the mountains seeps through the ground to the well ------------------
PATHS = [[(26, 150), (40, 190), (70, 226), (98, 250)], [(190, 150), (176, 186), (146, 226), (118, 250)],
         [(60, 146), (72, 176), (90, 214), (104, 248)], [(156, 146), (146, 180), (128, 216), (112, 248)]]


def _along(path, p):
    seg = min(int(p * (len(path) - 1)), len(path) - 2)
    q = p * (len(path) - 1) - seg
    (x0, y0), (x1, y1) = path[seg], path[seg + 1]
    return x0 + (x1 - x0) * q, y0 + (y1 - y0) * q


def mountains(img):
    d = ImageDraw.Draw(img)
    for pts, edge in (([(0, SURFACE), (0, 96), (22, 84), (44, 98), (62, 88), (92, SURFACE)], (90, 80, 150)),
                      ([(124, SURFACE), (150, 92), (170, 82), (192, 96), (216, 88), (216, SURFACE)], (90, 80, 150))):
        d.polygon(pts, fill=(36, 32, 70))
        d.line(pts[1:-1], fill=edge)


def beat3(img, t, light):
    P.stars(img, t, top=40, bottom=80)
    ground(img)
    mountains(img)
    well(img, light, t, water_glow=1.0 + 0.8 * P.ease(t / 3))
    d = ImageDraw.Draw(img)
    g = np.random.default_rng(21)
    for k in range(60):                                       # rain over the mountains
        x0 = g.uniform(0, 92) if k % 2 else g.uniform(124, 216)
        speed = g.uniform(90, 140)
        y = 50 + (g.uniform(0, 90) + t * speed) % 90
        c = P.CYAN if k % 3 else P.BLUE
        d.line((x0, y, x0 - 1, y + 4), fill=c)
    px = img.load()
    for i, path in enumerate(PATHS):                          # water seeping to the well
        for k in range(5):
            p = (t * 0.32 + k / 5 + i * 0.13) % 1
            for tail in range(6):
                x, y = _along(path, max(0.0, p - tail * 0.018))
                if 0 <= x < P.GW and 0 <= y < P.GH:
                    c = 255 - tail * 38
                    px[int(x), int(y)] = (c // 4, c, c)
            x, y = _along(path, p)
            light.glow(x, y, 7, P.CYAN, 0.4)


def beat3_post(img, t):
    P.header(img, "المطر ينزل على الجبال", "والموية تمشي تحت الأرض للبير", reveal=t / 0.5)


def main(out: str) -> None:
    shots = [
        P.Shot(3.2, beat1, zoom=(2.2, 1.7), focus=(108, 192), extra={"overlay": beat1_post}),
        P.Shot(3.4, beat2, zoom=(1.6, 1.42), focus=(104, 196), extra={"overlay": beat2_post, "world": beat2_world}),
        P.Shot(3.8, beat3, zoom=(1.12, 1.2), focus=(108, 172), mosaic_in=True, extra={"overlay": beat3_post}),
    ]
    P.render(shots, Path(out))
    print("[pixel] wrote", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "pixel_demo.mp4")
