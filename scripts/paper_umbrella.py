"""Prophet's Mosque umbrellas Short in the paper-and-marker look: ink sketches of an umbrella opening
like a flower, a row of 250, the motor in the column, the worshippers it shades, the misting fans.
No faces, no photos, no detailed reproduction of the mosque.

    python scripts/paper_umbrella.py narration.m4a out.mp4
    python scripts/paper_umbrella.py - out.mp4          (no voice, 3.2 s a line)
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
from shorts.cards import arabic_amount  # noqa: E402

TOPIC = "prophets mosque umbrellas"
W, H, SS = M.W, M.H, M.SS
RED, INK, GOLD = M.RED, M.INK, M.GOLD
CLOTH = (244, 236, 216)
CLOTH_SHADE = (220, 208, 182)
STONE = (226, 216, 196)
BLUE = (70, 140, 210)


@lru_cache(maxsize=2)
def sheet(night: bool = False) -> Image.Image:
    return M.paper(W, H, M.NIGHT if night else M.PAPER, seed=41 if night else 40, grain=0.7 if night else 1.0)


def umbrella(d, cx, base, s=1.0, k=1.0, night=False, lit=False):
    """Front view of one umbrella: a column with a mosaic band and a gold cap; the canopy folds up
    (k=0) or spreads out like a flower (k=1)."""
    line = GOLD if night else INK
    colh, colw = 900 * s, 70 * s
    top = base - colh
    d.rectangle((cx - colw / 2, top, cx + colw / 2, base), fill=(28, 34, 62, 255) if night else STONE + (255,),
                outline=line, width=int(6 * s))
    for i in range(6 if s > 0.4 else 0):                   # the mosaic band low on the column
        y = base - 260 * s + i * 22 * s
        for j in range(3):
            col = [(60, 120, 170), (200, 160, 70), (170, 60, 50)][(i + j) % 3]
            x = cx - colw / 2 + 6 * s + j * (colw - 12 * s) / 3
            d.rectangle((x, y, x + max(1, (colw - 12 * s) / 3 - 3), y + 16 * s), fill=col)
    q = M.ease(k)
    half = (60 + (640 - 60) * q) * s                       # canopy half width
    drop = (520 - 360 * q) * s                             # how far the edge hangs below the top
    sag = (40 + 70 * q) * s
    edge_y = top + drop
    apex = (cx, top - 40 * s)
    left, right = (cx - half, edge_y), (cx + half, edge_y)
    mid = (cx, edge_y + sag * 0.2)
    cloth = [apex, left] + [(cx - half + 2 * half * u, edge_y + sag * math.sin(math.pi * u) * 0.6)
                            for u in np.linspace(0, 1, 30)] + [right]
    d.polygon(cloth, fill=(36, 44, 78, 255) if night else CLOTH + (255,))
    d.polygon([apex, mid, right], fill=(44, 52, 90, 255) if night else CLOTH_SHADE + (255,))
    d.line(cloth + [apex], fill=line, width=int(6 * s), joint="curve")
    for p in (left, mid, right):                           # the ribs
        d.line((apex, p), fill=line, width=int(5 * s))
    d.line((cx, edge_y + sag * 0.2, cx, top), fill=line, width=int(4 * s))
    d.ellipse((cx - 30 * s, top - 80 * s, cx + 30 * s, top - 20 * s), fill=(232, 186, 80, 255), outline=line,
              width=int(4 * s))
    if lit:
        for x in (cx - half * 0.6, cx + half * 0.6):
            d.ellipse((x - 16 * s, edge_y - 10 * s, x + 16 * s, edge_y + 22 * s), fill=(255, 226, 140, 255))


def tent(d, cx, base, s=1.0):
    d.polygon([(cx - 380 * s, base), (cx, base - 520 * s), (cx + 380 * s, base)], fill=(236, 226, 200, 255),
              outline=INK, width=8)
    d.polygon([(cx - 70 * s, base), (cx, base - 220 * s), (cx + 70 * s, base)], fill=(90, 70, 50, 255))
    d.line((cx, base - 520 * s, cx, base - 600 * s), fill=INK, width=6)


def gear(d, cx, cy, r, a, teeth=10, colour=(150, 150, 160)):
    pts = []
    for i in range(teeth * 2):
        rr = r if i % 2 == 0 else r * 0.78
        ang = a + i * math.pi / teeth
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=colour + (255,), outline=INK, width=5)
    d.ellipse((cx - r * 0.3, cy - r * 0.3, cx + r * 0.3, cy + r * 0.3), fill=INK)


def car(d, x, y, s=1.0, col=(200, 70, 60)):
    d.rounded_rectangle((x - 60 * s, y - 34 * s, x + 60 * s, y), int(10 * s), fill=col + (255,), outline=INK, width=3)
    d.rounded_rectangle((x - 34 * s, y - 56 * s, x + 30 * s, y - 30 * s), int(8 * s), fill=(200, 220, 236, 255),
                        outline=INK, width=3)
    for wx in (x - 36 * s, x + 36 * s):
        d.ellipse((wx - 14 * s, y - 12 * s, wx + 14 * s, y + 14 * s), fill=INK)


GROUND = 2950


def ground(d, night=False):
    d.line((100, GROUND, W * 2 - 100, GROUND), fill=GOLD if night else INK, width=6)


# ------------------------------------------------------------------ shots ------------------
def s_hook(span):
    def f(t):
        over, d = K.canvas()
        k = M.ease((t - 0.4) / (span * 0.55))
        umbrella(d, W, GROUND, 1.6, k)
        ground(d)
        K.write(over, W, 1000, "نحو ٤٠ طن", 240, (t - 0.8) / 0.5, font="number")
        K.write(over, W + 820, 1000, "؟", 420, (t - span * 0.7) / 0.4)
        return K.finish(sheet(), over)
    return f


def s_row(span):
    def f(t):
        over, d = K.canvas()
        k = M.ease(t / (span * 0.6))
        n = int(250 * k)
        cols, cell, x0, y0 = 10, 120, W - 600, 700          # seen from above: 25 rows of 10 squares
        for i in range(n):
            r_, c_ = divmod(i, cols)
            x, y = x0 + c_ * cell, y0 + r_ * cell * 0.62
            d.rectangle((x + 8, y + 6, x + cell - 8, y + cell * 0.62 - 6), fill=CLOTH + (255,), outline=INK, width=4)
            d.line((x + 8, y + 6, x + cell - 8, y + cell * 0.62 - 6), fill=INK, width=2)
            d.line((x + cell - 8, y + 6, x + 8, y + cell * 0.62 - 6), fill=INK, width=2)
        q = (t - span * 0.62) / (span * 0.3)
        if q <= 0:
            K.count(over, W, 2740, n, 240)
            K.write(over, W, 2940, "مظلة", 120, 1.0 if n else 0, INK)
        else:                                               # then the same umbrellas in one line
            M.stroke(d, M.wobble([(W + 980, 2720), (W - 980, 2720)], 7, 4), q, 26)
            K.write(over, W, 2900, "أكثر من ٦ كيلو", 170, (q - 0.6) / 0.4)
        return K.finish(sheet(), over)
    return f


def s_not_tent(span):
    def f(t):
        over, d = K.canvas()
        tent(d, W, GROUND, 1.5)
        ground(d)
        k = M.ease((t - span * 0.45) / 0.3)
        if k > 0:
            for o in (-1, 1):
                L = 560 * k
                M.stroke(d, M.wobble([(W - L, 2500 - L * o * 0.7), (W + L, 2500 + L * o * 0.7)], 3 + o, 4), 1, 28)
            K.write(over, W, 1400, "لا!", 300, (t - span * 0.45 - 0.3) / 0.3)
        return K.finish(sheet(), over)
    return f


def _sun(d, x, y, r, col=(250, 196, 70)):
    for i in range(12):
        a = i * math.pi / 6
        d.line((x + r * 1.3 * math.cos(a), y + r * 1.3 * math.sin(a), x + r * 1.7 * math.cos(a),
                y + r * 1.7 * math.sin(a)), fill=col, width=10)
    d.ellipse((x - r, y - r, x + r, y + r), fill=col + (255,), outline=INK, width=6)


def s_day(span):
    def f(t):
        over, d = K.canvas()
        p = min(1.0, t / (span * 0.9))
        a = math.pi * p                                     # the sun crosses the sky
        sx, sy = W - 820 * math.cos(a), 1500 - 560 * math.sin(a)
        _sun(d, sx, sy, 90)
        k = M.ease(p / 0.25) if p < 0.75 else 1 - M.ease((p - 0.75) / 0.2)
        umbrella(d, W, GROUND, 1.4, k)
        ground(d)
        M.stroke(d, [(W - 820 + 1640 * u, 1500 - 560 * math.sin(math.pi * u)) for u in np.linspace(0, 1, 40)],
                 1, 4, (200, 150, 60, 140))
        return K.finish(sheet(), over)
    return f


def s_three(span):
    def make(t):
        cw, ch = K.CW, 1400
        im = M.card(cw, ch, seed=43)
        d = ImageDraw.Draw(im)
        for i in range(3):
            k = (t - 0.2 - i * 0.35) / 0.3
            if k <= 0:
                continue
            x = 40 + cw - 340 - i * 680
            d.rectangle((x - 280, 40 + 140, x + 280, 40 + 860), fill=(230, 218, 190, 255), outline=INK, width=10)
            d.polygon([(x - 280, 40 + 140), (x, 40 + 440), (x + 280, 40 + 140)], fill=(214, 200, 168, 255),
                      outline=INK, width=10)
            K.write(im, x, 40 + 640, arabic_amount(i + 1), 320, min(1, k), INK, font="number")
        if t > span * 0.55:
            x = 40 + cw - 340 - 2 * 680
            M.stroke(d, M.ring_path(x, 40 + 500, 380, 440, seed=12), (t - span * 0.55) / 0.4, 18)
            K.write(im, 40 + cw / 2, 40 + 1170, "تحبه بعز الصيف", 170, (t - span * 0.55 - 0.3) / 0.4)
        return im
    return _card(make)


def _card(make, y=2060):
    def f(t):
        over, _ = K.canvas()
        c = make(t)
        over.alpha_composite(c, (int(W - c.width / 2), int(y - c.height / 2)))
        return K.finish(sheet(), over)
    return f


def s_motor(span):
    def make(t):
        cw, ch = K.CW, 2200
        im = M.card(cw, ch, seed=45)
        d = ImageDraw.Draw(im)
        cx = 40 + cw / 2 - 300
        k = 0.5 + 0.5 * math.sin(t * 1.6 - 1.2)
        umbrella(d, cx, 40 + 2120, 1.4, k)
        y0 = 40 + 1200
        d.rectangle((cx - 210, y0, cx + 210, y0 + 600), fill=(250, 246, 236, 255), outline=RED, width=10)
        gear(d, cx - 50, y0 + 190, 120, t * 3)
        gear(d, cx + 85, y0 + 390, 90, -t * 4, teeth=8, colour=(190, 160, 90))
        d.line((cx, y0 - 420, cx, y0), fill=RED, width=10)              # the arm the motor pushes up
        K.write(im, cx + 820, y0 + 300, "وحدة تشغيل", 150, (t - 0.4) / 0.4)
        M.stroke(d, [(cx + 420, y0 + 300), (cx + 240, y0 + 300)], (t - 0.6) / 0.3, 12)
        return im
    return _card(make, y=1900)


@lru_cache(maxsize=1)
def _dots(side=1400, n=900):
    """Scattered dots under one umbrella's shade, in random order so they fill in evenly (no rows)."""
    rng = np.random.default_rng(9)
    g = int(math.ceil(math.sqrt(n)))
    cell = (side - 60) / g
    pts = [(30 + (i % g + rng.uniform(0.15, 0.85)) * cell, 30 + (i // g + rng.uniform(0.15, 0.85)) * cell)
           for i in range(g * g)]
    rng.shuffle(pts)
    return pts[:n]


def s_worshippers(span):
    def f(t):
        over, d = K.canvas()
        x0, y0, side = W - 700, 900, 1400                  # top view: one umbrella's square of shade
        shade = Image.new("RGBA", over.size, (0, 0, 0, 0))
        ImageDraw.Draw(shade).rectangle((x0, y0, x0 + side, y0 + side), fill=(120, 110, 90, 70))
        over.alpha_composite(shade)
        d.rectangle((x0, y0, x0 + side, y0 + side), outline=INK, width=8)
        d.line((x0, y0, x0 + side, y0 + side), fill=INK, width=4)
        d.line((x0 + side, y0, x0, y0 + side), fill=INK, width=4)
        d.ellipse((W - 40, y0 + side / 2 - 40, W + 40, y0 + side / 2 + 40), fill=(232, 186, 80, 255), outline=INK,
                  width=4)
        k = M.ease((t - 0.2) / (span * 0.7))
        n = int(900 * k)
        for x, y in _dots()[:n]:                             # one dot for each worshipper, seen from far
            d.ellipse((x0 + x - 15, y0 + y - 15, x0 + x + 15, y0 + y + 15), fill=(250, 250, 250, 255), outline=INK,
                      width=3)
        K.count(over, W, 2560, n, 300)
        K.write(over, W, 2840, "مصلي تحت مظلة وحدة", 140, 1.0 if n else 0, INK)
        return K.finish(sheet(), over)
    return f


def s_fans(span):
    def f(t):
        over, d = K.canvas()
        umbrella(d, W, GROUND, 1.5, 1.0)
        ground(d)
        rng = np.random.default_rng(5)
        for side in (-1, 1):                                 # misting fans on the column, spraying out
            fx, fy = W + side * 70, GROUND - 1050
            d.ellipse((fx - 50, fy - 50, fx + 50, fy + 50), fill=(210, 214, 222, 255), outline=INK, width=5)
            for i in range(90):
                p = ((t * 0.9 + i / 90) % 1)
                ang = rng.uniform(-0.5, 0.5)
                dist = 80 + 650 * p
                x = fx + side * dist * math.cos(ang)
                y = fy + dist * math.sin(ang) * 0.6 + 120 * p * p
                r = 14 * (1 - p) + 4
                d.ellipse((x - r, y - r, x + r, y + r), fill=BLUE + (int(220 * (1 - p)),))
        K.count(over, W, 1000, int(436 * M.ease((t - 0.2) / (span * 0.6))), 320)
        K.write(over, W, 1300, "مروحة رذاذ", 160, 1.0 if t > 0.3 else 0, INK)
        return K.finish(sheet(), over)
    return f


def s_scale(span):
    def make(t):
        cw, ch = K.CW, 2000
        im = M.card(cw, ch, seed=47)
        d = ImageDraw.Draw(im)
        cx, py = 40 + cw / 2, 40 + 1500
        n = min(20, int(20 * M.ease((t - 0.2) / (span * 0.6))))
        tilt = 0.16 * (1 - n / 20)                           # a balance: one umbrella against 20 cars
        d.polygon([(cx - 80, py + 280), (cx + 80, py + 280), (cx, py)], fill=(140, 120, 100, 255), outline=INK, width=6)
        L = 900
        lx, ly = cx - L * math.cos(tilt), py + L * math.sin(tilt)
        rx, ry = cx + L * math.cos(tilt), py - L * math.sin(tilt)
        d.line((lx, ly, rx, ry), fill=INK, width=16)
        umbrella(d, lx + 160, ly - 8, 0.85, 1.0)
        for i in range(n):
            r_, c_ = divmod(i, 4)
            car(d, rx - 250 + c_ * 165, ry - 12 - r_ * 82, 1.25, [(200, 70, 60), (60, 120, 190), (80, 160, 90)][i % 3])
        K.count(im, 40 + cw - 330, 40 + 220, n, 240)
        K.write(im, 40 + cw - 330, 40 + 460, "سيارة", 140, 1.0 if n else 0, INK)
        K.write(im, 40 + 480, 40 + 260, "نحو ٤٠ طن", 170, (t - 0.3) / 0.4, INK, font="number")
        return im
    return _card(make)


def s_night(span):
    def f(t):
        over, d = K.canvas()
        rng = np.random.default_rng(4)
        for _ in range(60):
            x, y = rng.uniform(0, W * 2), rng.uniform(650, 1700)
            r = rng.uniform(2, 5)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(240, 232, 200, 200))
        for i in range(3):
            umbrella(d, W + (i - 1) * 780, GROUND, 0.75, 1.0, night=True, lit=True)
        ground(d, night=True)
        K.write(over, W, 900, "ما شاء الله", 250, (t - 0.3) / 0.6, GOLD)
        k = M.ease((t - 0.6) / (span * 0.6))
        K.write(over, W, 1350, f"+{arabic_amount(int(228 * k))} ألف", 240, 1.0 if k > 0.02 else 0, GOLD, font="number")
        K.write(over, W, 1620, "مصلي تحت الظل", 150, 1.0 if k > 0.02 else 0, GOLD)
        return K.finish(sheet(True), over)
    return f


MAKERS = [s_hook, s_row, s_not_tent, s_day, s_three, s_motor, s_worshippers, s_fans, s_scale, s_night]


def build(spans, headers):
    return [M.Shot(sp, MAKERS[i](sp), *headers[i], fade_in=i > 0) for i, sp in enumerate(spans)]


def main() -> None:
    audio, out = sys.argv[1], sys.argv[2]
    entry = next(e for e in json.loads((ROOT / "data" / "requests.json").read_text()) if e["topic"] == TOPIC)
    headers = entry["headers"]
    if audio == "-":
        spans, audio_path = [3.2] * len(headers), None
    else:
        from shorts import pixel as P
        audio_path = Path(audio)
        spans = P.spans_for(entry, audio_path)
    M.render(build(spans, headers), Path(out), audio_path)


if __name__ == "__main__":
    main()
