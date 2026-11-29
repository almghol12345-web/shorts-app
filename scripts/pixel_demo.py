"""Style demo of the pixel look on an approved script (Zamzam), three beats, no voice:
the well and the crowd, how deep it is (a 10-floor building underground), and where the water
comes from (rain on the mountains seeping through the ground to the well).

Pixel-art rules used here (owner, 30 Nov: "make the pixels clear"): flat colours, a dark outline
around every object, a light edge on top, no random grain, few big sprites.

    python scripts/pixel_demo.py out.mp4
"""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw  # noqa: E402

from shorts import pixel as P  # noqa: E402
from shorts.cards import arabic_amount  # noqa: E402

SURFACE, WELL_X, WATER_TOP = 118, 90, 205
INK = (8, 7, 22)
SAND, SAND_HI = (96, 68, 118), (128, 96, 150)
GRAVEL, PEBBLE = (66, 52, 104), (98, 84, 140)
ROCK, CRACK = (42, 36, 80), (20, 17, 44)
DEEP = (24, 21, 50)


def ground(img: Image.Image) -> None:
    d = ImageDraw.Draw(img)
    d.rectangle((0, SURFACE, P.GW, 162), fill=SAND)
    d.rectangle((0, 162, P.GW, 204), fill=GRAVEL)
    d.rectangle((0, 204, P.GW, 252), fill=ROCK)
    d.rectangle((0, 252, P.GW, P.GH), fill=DEEP)
    d.line((0, SURFACE, P.GW, SURFACE), fill=SAND_HI)
    d.line((0, 162, P.GW, 162), fill=INK)
    d.line((0, 204, P.GW, 204), fill=INK)
    d.line((0, 252, P.GW, 252), fill=INK)
    for y in range(126, 160, 8):                       # sand: a calm dotted pattern
        for x in range((y // 8 % 2) * 6, P.GW, 12):
            d.point((x, y), fill=SAND_HI)
    for y in range(168, 202, 9):                       # gravel: small pebbles with an outline
        for x in range((y // 9 % 2) * 9, P.GW, 18):
            d.rectangle((x, y, x + 3, y + 2), fill=PEBBLE, outline=INK)
    for x0 in (14, 46, 120, 152):                      # cracks in the rock
        pts = [(x0, 206), (x0 + 4, 214), (x0 - 2, 224), (x0 + 3, 236), (x0, 250)]
        d.line(pts, fill=CRACK, width=1)


def well(img: Image.Image, light: P.Light, t: float, glow: float = 1.0) -> None:
    d = ImageDraw.Draw(img)
    d.rectangle((WELL_X - 9, SURFACE, WELL_X + 9, WATER_TOP + 12), fill=(110, 102, 156), outline=INK)
    for y in range(SURFACE + 4, WATER_TOP + 10, 7):    # stone courses
        d.line((WELL_X - 8, y, WELL_X - 6, y), fill=INK)
        d.line((WELL_X + 6, y + 3, WELL_X + 8, y + 3), fill=INK)
    d.rectangle((WELL_X - 5, SURFACE, WELL_X + 5, WATER_TOP + 10), fill=(5, 5, 14))
    d.rectangle((WELL_X - 13, SURFACE - 8, WELL_X + 13, SURFACE), fill=(160, 152, 204), outline=INK)
    d.line((WELL_X - 12, SURFACE - 7, WELL_X + 12, SURFACE - 7), fill=(214, 208, 244))
    for x in range(WELL_X - 7, WELL_X + 12, 7):
        d.line((x, SURFACE - 6, x, SURFACE - 1), fill=(110, 102, 156))
    wave = 1 if math.sin(t * 5) > 0 else 0
    d.rectangle((WELL_X - 5, WATER_TOP + wave, WELL_X + 5, WATER_TOP + 10), fill=(40, 160, 205))
    d.line((WELL_X - 5, WATER_TOP + wave, WELL_X + 5, WATER_TOP + wave), fill=(200, 252, 255))
    light.glow(WELL_X, WATER_TOP + 5, 20, P.CYAN, 0.5 * glow)


MAN = ["..RRR..", ".RWRWR.", "RRFFFRR", "R.FFF.R", ".WWWWW.", "WWWWWWW", "WWWWWWW",
       ".WWWWW.", ".WWWWW.", ".WWWWW.", ".WWWWW."]
COLOURS = {"R": (214, 52, 72), "W": (242, 240, 252), "F": (226, 184, 144)}


def person(img: Image.Image, x: int, y: int, step: int) -> None:
    """A 7x13 pixel man in a white thobe and a red shemagh, dark outline, standing on y."""
    d = ImageDraw.Draw(img)
    rows = MAN + ([".W...W."] if step else ["..W.W.."])
    top = y - len(rows)
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch != ".":
                px, py = x - 3 + c, top + r
                d.rectangle((px - 1, py - 1, px + 1, py + 1), fill=INK)
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch != ".":
                d.point((x - 3 + c, top + r), fill=COLOURS[ch])


def crowd(img: Image.Image, t: float) -> None:
    for k in range(10):
        side = -1 if k % 2 else 1
        x = int(WELL_X + side * (20 + ((k // 2) * 13 + 6 * (k % 2) - t * 8) % 65))
        person(img, x, SURFACE, int(t * 5 + k) % 2)


def rising_drops(img: Image.Image, light: P.Light, t: float) -> None:
    d = ImageDraw.Draw(img)
    for k in range(5):
        p = (t * 0.9 + k / 5) % 1
        y = int(WATER_TOP - p * (WATER_TOP - SURFACE + 4))
        x = WELL_X - 2 + (k * 3) % 4
        d.rectangle((x, y, x + 1, y + 1), fill=(200, 252, 255))
        d.point((x, y + 3), fill=(60, 170, 200))
        light.glow(x, y, 5, P.CYAN, 0.3)


def beat1(img, t, light):
    P.stars(img, t)
    ground(img)
    well(img, light, t)
    crowd(img, t)
    rising_drops(img, light, t)


def beat1_text(layer, t):
    P.header(layer, "زمزم.. ملايين يشربون منه", "وما يخلص! ليش؟", reveal=t / 0.5)


DEPTH = WATER_TOP + 10 - SURFACE


def beat2(img, t, light):
    P.stars(img, t)
    ground(img)
    well(img, light, t)
    d = ImageDraw.Draw(img)
    tip = SURFACE + DEPTH * P.ease((t - 0.2) / 2.0)
    d.rectangle((107, SURFACE, 108, tip), fill=P.PINK)
    for y in range(SURFACE, int(tip) + 1, 10):
        d.rectangle((104, y, 111, y + 1), fill=P.PINK)
    light.glow(108, tip, 9, P.PINK, 0.45)
    floors = int(10 * P.ease((t - 0.3) / 2.2) + 0.001)
    fh = DEPTH / 10
    for f in range(floors):
        y0 = int(SURFACE + f * fh)
        d.rectangle((44, y0, 72, int(y0 + fh)), fill=(58, 46, 110), outline=INK)
        d.line((45, y0 + 1, 71, y0 + 1), fill=(110, 92, 190))
        for wx in (48, 56, 64):
            d.rectangle((wx, y0 + 3, wx + 3, y0 + 5), fill=(255, 214, 110) if (f + wx) % 3 else (34, 28, 70))
    if floors:
        light.glow(58, SURFACE + floors * fh / 2, 18 + floors, P.VIOLET, 0.22)


def beat2_world(img, t):
    grow = P.ease((t - 0.2) / 2.0)
    P.big_number(img, 132, SURFACE + DEPTH * grow - 2, f"{arabic_amount(round(30 * grow))} م", size=17)
    if int(10 * P.ease((t - 0.3) / 2.2) + 0.001) == 10:
        d = ImageDraw.Draw(img)
        d.fontmode = "1"
        P.text(d, 58, SURFACE - 10, "١٠ أدوار", 10, (190, 170, 255))


def beat2_text(layer, t):
    P.header(layer, "البير عمقه ٣٠ متر بس", "كأنه عمارة ١٠ أدوار تحت الأرض", reveal=t / 0.5)


PATHS = [[(20, 126), (34, 160), (60, 190), (84, 210)], [(160, 126), (146, 158), (120, 190), (96, 210)],
         [(50, 124), (60, 150), (76, 182), (87, 208)], [(130, 124), (122, 152), (106, 184), (93, 208)]]


def _along(path, p):
    seg = min(int(p * (len(path) - 1)), len(path) - 2)
    q = p * (len(path) - 1) - seg
    (x0, y0), (x1, y1) = path[seg], path[seg + 1]
    return x0 + (x1 - x0) * q, y0 + (y1 - y0) * q


def mountains(img):
    d = ImageDraw.Draw(img)
    for pts in ([(0, SURFACE), (0, 80), (18, 70), (36, 82), (52, 74), (78, SURFACE)],
                [(102, SURFACE), (126, 76), (142, 68), (160, 80), (180, 72), (180, SURFACE)]):
        d.polygon(pts, fill=(48, 42, 92), outline=INK)
        d.line(pts[1:-1], fill=(120, 108, 190))


def beat3(img, t, light):
    P.stars(img, t, top=36, bottom=66)
    ground(img)
    mountains(img)
    well(img, light, t, glow=1.0 + 0.8 * P.ease(t / 3))
    d = ImageDraw.Draw(img)
    for k in range(34):                                   # rain over the mountains
        x0 = (k * 23) % 78 if k % 2 else 102 + (k * 19) % 78
        y = 40 + ((k * 13) % 76 + t * (95 + (k % 4) * 12)) % 76
        d.line((x0, y, x0, y + 3), fill=P.CYAN if k % 3 else (120, 150, 255))
    for i, path in enumerate(PATHS):                      # water seeping to the well
        for k in range(4):
            p = (t * 0.32 + k / 4 + i * 0.13) % 1
            for tail in range(1, 5):
                x, y = _along(path, max(0.0, p - tail * 0.02))
                c = 200 - tail * 40
                d.point((int(x), int(y)), fill=(c // 4, c, c))
            x, y = _along(path, p)
            d.rectangle((int(x), int(y), int(x) + 1, int(y) + 1), fill=(200, 252, 255))
            light.glow(x, y, 6, P.CYAN, 0.35)


def beat3_text(layer, t):
    P.header(layer, "المطر ينزل على الجبال", "والموية تمشي تحت الأرض للبير", reveal=t / 0.5)


def main(out: str) -> None:
    shots = [
        P.Shot(3.2, beat1, zoom=(1.7, 1.35), focus=(90, 160), extra={"overlay": beat1_text}),
        P.Shot(3.4, beat2, zoom=(1.3, 1.15), focus=(88, 166), extra={"overlay": beat2_text, "world": beat2_world}),
        P.Shot(3.8, beat3, zoom=(1.0, 1.06), focus=(90, 150), mosaic_in=True, extra={"overlay": beat3_text}),
    ]
    P.render(shots, Path(out))
    print("[pixel] wrote", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "pixel_demo.mp4")
