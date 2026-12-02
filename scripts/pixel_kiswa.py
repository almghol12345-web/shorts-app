"""The kiswa Short in the pixel look, smooth motion (60 fps, moving sprites placed to the screen
pixel). Culture review: the Kaaba is a plain cube, no people around it, no writing on the band,
colours change by a calm fade and end on black.

    python scripts/pixel_kiswa.py narration.m4a out.mp4
    python scripts/pixel_kiswa.py - out.mp4          (no voice: 3 s per line, for checking)
"""
import math
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw  # noqa: E402

from shorts import pixel as P  # noqa: E402
from shorts import pixel_art as A  # noqa: E402
from shorts.cards import arabic_amount  # noqa: E402

INK = A.INK
W, H = P.GW, P.GH
CX = W // 2
FLOOR = 372                       # where the cube stands


@lru_cache(maxsize=256)
def fade(a: str, b: str, step: int, size: float = 2) -> Image.Image:
    """A calm cross-fade between two cloth colours (12 steps)."""
    return Image.blend(A.kaaba(a, size), A.kaaba(b, size), step / 12)


def courtyard(img: Image.Image) -> None:
    d = ImageDraw.Draw(img)
    for i, y in enumerate(range(FLOOR - 6, H, 14)):           # marble rows, lighter far away
        tone = 196 - i * 10
        d.rectangle((0, y, W, y + 14), fill=(tone, tone, tone + 10))
        d.line((0, y, W, y), fill=(tone - 30, tone - 30, tone - 20))
    for x in range(-200, W + 200, 30):                         # tile joints in perspective
        d.line((CX + (x - CX) * 0.6, FLOOR - 6, CX + (x - CX) * 1.6, H), fill=(150, 150, 162))


def desert(img: Image.Image) -> None:
    d = ImageDraw.Draw(img)
    for i, col in enumerate(((46, 30, 56), (74, 40, 64), (120, 60, 70), (176, 92, 72))):    # dusk sky
        d.rectangle((0, 70 + i * 70, W, H), fill=col)
    d.ellipse((190, 210, 240, 260), fill=(250, 196, 110), outline=INK)
    for i, (y, col) in enumerate(((FLOOR - 4, (196, 150, 96)), (FLOOR + 30, (176, 130, 80)), (FLOOR + 70, (150, 108, 64)))):
        d.rectangle((0, y, W, H), fill=col)
        d.line((0, y, W, y), fill=(220, 178, 120) if i == 0 else (130, 92, 56))


def kaaba_at(scheme="black", size=2.0, y=FLOOR):
    s = A.kaaba(scheme, size)
    return (s, CX, y - s.height / 2 + 4)


# ---------------------------------------------------------------- beats -----------------
def b_hook(img, t, span):
    A.night(img, t)
    courtyard(img)
    k = P.ease((t - span * 0.5) / max(span * 0.35, 0.4))
    if k <= 0:
        return [kaaba_at("black")]
    s = fade("black", "stripes", int(round(k * 12)))
    return [(s, CX, FLOOR - s.height / 2 + 4)]


HISTORY = ["stripes", "white", "red", "yellow", "green", "black"]


def b_history_row(img, t, span):
    A.night(img, t)
    courtyard(img)
    actors = []
    for i, scheme in enumerate(HISTORY):                       # each slides in from below, smoothly
        appear = P.ease((t - 0.2 - i * span * 0.1) / 0.5)
        if appear <= 0:
            continue
        x = 30 + i * 42
        y = FLOOR - 26 + (1 - appear) * 60
        actors.append((A.kaaba(scheme, 0.45), x, y))
    return actors


def b_prophet(img, t, span):
    desert(img)
    d = ImageDraw.Draw(img)
    for px in (30, 244):                                       # two palms
        A.paste(img, A.palm(150), px, FLOOR - 92)
    _ = d
    return [kaaba_at("stripes")]


COLOURS = ["white", "red", "yellow", "green"]
NAMES = {"white": "أبيض", "red": "أحمر", "yellow": "أصفر", "green": "أخضر"}


def _colour_at(t, span):
    q = min(3.999, max(0.0, t / max(span, 0.1) * 4))
    i = int(q)
    k = (q - i - 0.75) / 0.25                                  # the last quarter of each fades on
    return i, k


def b_colours(img, t, span):
    A.night(img, t)
    courtyard(img)
    i, k = _colour_at(t, span)
    if k > 0 and i < 3:
        s = fade(COLOURS[i], COLOURS[i + 1], int(round(P.ease(k) * 12)))
    else:
        s = A.kaaba(COLOURS[i], 2)
    return [(s, CX, FLOOR - s.height / 2 + 4)]


def l_colours(layer, t, at, span):
    i, k = _colour_at(t, span)
    name = NAMES[COLOURS[i + 1] if (k > 0.5 and i < 3) else COLOURS[i]]
    P.label(layer, at(CX, 140), name, 26, (246, 246, 255))


def b_question(img, t, span):
    A.night(img, t)
    courtyard(img)
    actors = []
    for i, scheme in enumerate(COLOURS):
        x = 34 + i * 30 + (124 if i >= 2 else 0)
        actors.append((A.kaaba(scheme, 0.4), x, FLOOR - 22))
    pulse = 1 + 0.03 * math.sin(t * 4)
    s = A.kaaba("black", 1.2)
    actors.append((s, CX, FLOOR - s.height / 2 + 4 - 2 * pulse))
    return actors


def l_question(layer, t, at, span):
    P.label(layer, at(CX, 160), "؟", 70 + 3 * math.sin(t * 5))


def b_abbasid(img, t, span):
    A.night(img, t)
    courtyard(img)
    s = A.kaaba("black", 1.6)
    return [(A.banner(int(t * 10) % 12), 56, FLOOR - 92), (s, 176, FLOOR - s.height / 2 + 4)]


def b_timeline(img, t, span):
    A.night(img, t)
    d = ImageDraw.Draw(img)
    y = 300
    d.rectangle((26, y - 3, 244, y + 3), fill=INK)
    d.rectangle((27, y - 2, 243, y + 2), fill=(90, 84, 150))
    k = P.ease((t - 0.3) / max(span - 0.8, 0.8))
    d.rectangle((243 - int(216 * k), y - 2, 243, y + 2), fill=P.PINK)
    for x in (27, 243):
        d.rectangle((x - 3, y - 8, x + 3, y + 8), fill=(220, 214, 250), outline=INK)
    s = A.kaaba("black", 0.6)
    return [(s, 243 - 216 * k, y - 4 - s.height / 2)]


def l_timeline(layer, t, at, span):
    k = P.ease((t - 0.3) / max(span - 0.8, 0.8))
    P.label(layer, at(232, 330), "٦٢٢ هـ", 14, (230, 226, 255))
    P.label(layer, at(36, 330), "اليوم", 14, (230, 226, 255))
    n = int(round(800 * k))
    P.label(layer, at(CX, 160), "أكثر من ٨٠٠ سنة" if k >= 0.999 else f"{arabic_amount(n)} سنة", 26)


def b_loom(img, t, span):
    A.night(img, t, bottom=120)
    d = ImageDraw.Draw(img)
    x0, x1, y0, y1 = 40, 230, 120, 380
    d.rectangle((x0 - 8, y0 - 8, x1 + 8, y1 + 8), fill=INK)
    d.rectangle((x0 - 7, y0 - 7, x1 + 7, y1 + 7), fill=(130, 88, 54))       # wooden frame
    d.rectangle((x0, y0, x1, y1), fill=(24, 22, 40))
    for x in range(x0 + 3, x1, 6):                                         # warp threads
        d.line((x, y0, x, y1), fill=(70, 66, 92))
    k = P.ease(t / max(span, 0.5))
    top = int(y1 - (y1 - y0 - 30) * k)
    for y in range(top, y1):                                               # woven black silk grows
        for x in range(x0, x1 + 1):
            d.point((x, y), fill=A.KISWA["black"][2 if (x + y) % 4 else 1])
    d.line((x0, top, x1, top), fill=A.GOLD[2])
    shuttle_x = x0 + 10 + (x1 - x0 - 20) * (0.5 + 0.5 * math.sin(t * 3.2))
    shuttle = _shuttle()
    return [(shuttle, shuttle_x, top - 4)]


@lru_cache(maxsize=1)
def _shuttle() -> Image.Image:
    im = Image.new("RGBA", (30, 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(0, 5), (6, 1), (24, 1), (29, 5), (24, 9), (6, 9)], fill=INK)
    d.polygon([(2, 5), (7, 2), (23, 2), (27, 5), (23, 8), (7, 8)], fill=(176, 126, 72))
    d.rectangle((11, 4, 19, 6), fill=A.GOLD[3])
    return im


def b_materials(img, t, span):
    A.night(img, t)
    A.table(img, 330)
    actors = []
    for i, kind in enumerate(("silk", "gold", "silver")):
        a = P.ease((t - 0.2 - i * 0.35) / 0.5)
        if a <= 0:
            continue
        actors.append((_big_spool(kind), 50 + i * 85, 300 + (1 - a) * 40))
    return actors


@lru_cache(maxsize=3)
def _big_spool(kind: str) -> Image.Image:
    s = A.spool(kind)
    return s.resize((s.width * 2, s.height * 2), Image.NEAREST) if False else s


def l_materials(layer, t, at, span):
    for i, (n, colour) in enumerate(((800, (230, 230, 245)), (120, A.GOLD[3]), (100, (226, 228, 238)))):
        a = P.ease((t - 0.2 - i * 0.35) / 0.8)
        if a <= 0:
            continue
        val = arabic_amount(int(round(n * a)))
        P.label(layer, at(50 + i * 85, 236), val, 20, colour)
        P.label(layer, at(50 + i * 85, 356), "كيلو", 12, (200, 196, 230), shade=False)


def b_workers(img, t, span):
    A.night(img, t, bottom=120)
    courtyard(img)
    n = int(200 * P.ease(t / max(span * 0.75, 0.5)))
    wk = A.worker()
    for k in range(n):
        r, c = divmod(k, 20)
        A.paste(img, wk, 20 + c * 11.5, 170 + r * 17)
    return []


def l_workers(layer, t, at, span):
    n = int(200 * P.ease(t / max(span * 0.75, 0.5)))
    P.label(layer, at(CX, 140), arabic_amount(n), 30)


def b_height(img, t, span):
    A.night(img, t)
    courtyard(img)
    s = A.kaaba("black", 1.6)
    floors = int(5 * P.ease((t - 0.3) / max(span * 0.6, 0.6)) + 0.001)
    actors = [(s, 84, FLOOR - s.height / 2 + 4)]
    if floors:
        b = A.building(floors, 28, 60)
        actors.append((b, 224, FLOOR - b.height / 2 + 2))
    d = ImageDraw.Draw(img)
    top = FLOOR - s.height + 12
    k = P.ease((t - 0.1) / 1.0)
    yy = FLOOR - (FLOOR - top) * k
    d.rectangle((174, yy, 177, FLOOR), fill=P.PINK)
    for y in range(int(yy), FLOOR, 14):
        d.rectangle((170, y, 181, y + 1), fill=P.PINK)
    return actors


def l_height(layer, t, at, span):
    P.label(layer, at(176, 196), "١٤ م", 20)


def b_muharram(img, t, span):
    A.night(img, t)
    d = ImageDraw.Draw(img)
    x0, x1, y0, y1 = 70, 200, 170, 330                                     # a calendar page
    d.rectangle((x0 - 2, y0 - 2, x1 + 2, y1 + 2), fill=INK)
    d.rectangle((x0, y0, x1, y1), fill=(246, 244, 236))
    d.rectangle((x0, y0, x1, y0 + 30), fill=(46, 120, 80))
    for x in (90, 180):
        d.rectangle((x - 3, y0 - 10, x + 3, y0 + 6), fill=(150, 150, 170), outline=INK)
    rise = P.ease(t / max(span * 0.7, 0.5))
    return [(_moon(), 224, 150 - 40 * rise)]


@lru_cache(maxsize=1)
def _moon() -> Image.Image:
    im = Image.new("RGBA", (34, 34), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((1, 1, 32, 32), fill=INK)
    d.ellipse((2, 2, 31, 31), fill=(250, 236, 180))
    d.ellipse((10, -2, 40, 28), fill=(0, 0, 0, 0))
    return im


def l_muharram(layer, t, at, span):
    P.label(layer, at(135, 185), "محرم", 14, (246, 246, 255), shade=False)
    P.label(layer, at(135, 262), "١", 60, (40, 36, 60), shade=False)


def b_close(img, t, span):
    A.night(img, t, seed=8)
    courtyard(img)
    actors = [kaaba_at("black")]
    for k in range(5):                                                       # soft twinkles in the sky
        if math.sin(t * 2 + k * 1.7) > 0.7:
            img.putpixel((30 + k * 50, 100 + (k * 37) % 80), (255, 250, 220))
    return actors


BEATS = [(b_hook, None, False), (b_history_row, None, True), (b_prophet, None, True), (b_colours, l_colours, True),
         (b_question, l_question, True), (b_abbasid, None, True), (b_timeline, l_timeline, True),
         (b_loom, None, True), (b_materials, l_materials, True), (b_workers, l_workers, True),
         (b_height, l_height, True), (b_muharram, l_muharram, True), (b_close, None, True), (b_close, None, False)]
ZOOMS = [(1.25, 1.0), (1.0, 1.06), (1.0, 1.1), (1.08, 1.0), (1.0, 1.08), (1.0, 1.08), (1.0, 1.05),
         (1.1, 1.0), (1.0, 1.08), (1.0, 1.05), (1.0, 1.06), (1.0, 1.08), (1.0, 1.15), (1.15, 1.2)]


def main() -> None:
    audio, out = sys.argv[1], sys.argv[2]
    P.make("kaaba kiswa colours", BEATS, ZOOMS, Path(out), audio=None if audio == "-" else Path(audio), focus=(CX, 270))


if __name__ == "__main__":
    main()
