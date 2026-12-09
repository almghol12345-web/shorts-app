"""Zamzam flow Short in the paper-and-marker look: a cut-away of the well, a rooftop tank filling,
the real width against a car, the depth, two pumps taking turns, the pipe to the Kudai project,
5-litre bottles on a belt, the light that keeps it clean. No drawing of the Kaaba, no people.

    python scripts/paper_zamzam.py narration.m4a out.mp4
    python scripts/paper_zamzam.py - out.mp4          (no voice, 3.2 s a line)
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

TOPIC = "zamzam flow"
W, SS = M.W, M.SS
RED, INK, GOLD = M.RED, M.INK, M.GOLD
WATER = (86, 150, 214)
WATER_DARK = (60, 118, 186)
STONE = (214, 200, 172)
ROCK = (190, 170, 140)
METAL = (176, 182, 192)


@lru_cache(maxsize=2)
def sheet(night: bool = False) -> Image.Image:
    return M.paper(W, M.H, M.NIGHT if night else M.PAPER, seed=51 if night else 50, grain=0.7 if night else 1.0)


def _card(make, y=2000):
    def f(t):
        over, _ = K.canvas()
        c = make(t)
        over.alpha_composite(c, (int(W - c.width / 2), int(y - c.height / 2)))
        return K.finish(sheet(), over)
    return f


def well(d, cx, top, depth, half, reveal=1.0, water=0.13, built=0.43, springs=0.0, t=0.0):
    """Cut-away of the shaft: stone blocks in the built part, rock below, water from near the top.
    reveal grows the shaft downward; springs (0..1) brings in thin blue seeps low in the rock."""
    bot = top + depth * reveal
    d.rectangle((cx - half - 140, top, cx + half + 140, bot), fill=ROCK + (255,))
    for i in range(int(depth * reveal / 60)):                     # rock hatching
        y = top + 30 + i * 60
        for side in (-1, 1):
            x = cx + side * (half + 70)
            d.line((x - 40, y, x + 40, y + 30), fill=(160, 140, 112, 255), width=4)
    bb = top + depth * built
    for j in range(int(min(bb, bot) - top) // 70):                # stone blocks lining the built part
        y = top + j * 70
        for side in (-1, 1):
            x0 = cx + side * half
            x1 = x0 + side * 120
            d.rectangle((min(x0, x1), y + 4, max(x0, x1), y + 66), fill=STONE + (255,), outline=INK, width=3)
    wy = top + depth * water
    if bot > wy:
        d.rectangle((cx - half, wy, cx + half, bot), fill=WATER + (255,))
        for i in range(4):                                          # little ripples on the surface
            x = cx - half + 30 + i * (2 * half - 60) / 3
            d.arc((x - 30, wy - 14 + 4 * math.sin(t * 3 + i), x + 30, wy + 14), 200, 340, fill=(230, 240, 250), width=4)
    d.line((cx - half, top, cx - half, bot), fill=INK, width=8)
    d.line((cx + half, top, cx + half, bot), fill=INK, width=8)
    if springs > 0:
        rng = np.random.default_rng(3)
        for i in range(10):
            side = -1 if i % 2 else 1
            y = top + depth * rng.uniform(0.44, 0.62)
            L = 160 * min(1, springs * 1.4 - i * 0.04)
            if L <= 0:
                continue
            x0 = cx + side * (half + 20 + L)
            pts = [(x0 - side * L * u, y + 10 * math.sin(u * 9 + t * 4)) for u in np.linspace(0, 1, 12)]
            d.line(pts, fill=WATER_DARK + (255,), width=7, joint="curve")


def drops(d, cx, cy, t, n=26, spread=260, rise=900, size=16):
    rng = np.random.default_rng(8)
    for i in range(n):
        p = (t * 0.8 + i / n) % 1
        x = cx + rng.uniform(-1, 1) * spread * (0.3 + p)
        y = cy - rise * p + 260 * p * p
        r = size * (1 - 0.5 * p)
        d.ellipse((x - r, y - r * 1.3, x + r, y + r), fill=WATER + (int(255 * (1 - p * 0.7)),))


def car_side(d, x, y, L):
    """A plain side view of a car, L pixels long, wheels on y."""
    h = L * 0.28
    d.rounded_rectangle((x, y - h * 0.62, x + L, y - h * 0.12), int(h * 0.15), fill=(200, 70, 60, 255),
                        outline=INK, width=6)
    d.polygon([(x + L * 0.22, y - h * 0.62), (x + L * 0.34, y - h), (x + L * 0.72, y - h), (x + L * 0.84, y - h * 0.62)],
              fill=(200, 220, 236, 255), outline=INK, width=6)
    d.line((x + L * 0.53, y - h, x + L * 0.53, y - h * 0.62), fill=INK, width=6)
    for wx in (x + L * 0.2, x + L * 0.8):
        r = h * 0.2
        d.ellipse((wx - r, y - h * 0.12 - r, wx + r, y - h * 0.12 + r), fill=INK)


def bottle(d, x, y, s=1.0):
    """A 5-litre jug: blue water, a handle and a cap."""
    w, h = 120 * s, 190 * s
    d.rounded_rectangle((x - w / 2, y - h, x + w / 2, y), int(18 * s), fill=(236, 244, 250, 255), outline=INK, width=4)
    d.rounded_rectangle((x - w / 2 + 6, y - h * 0.72, x + w / 2 - 6, y - 6), int(12 * s), fill=WATER + (255,))
    d.rectangle((x - 20 * s, y - h - 26 * s, x + 20 * s, y - h), fill=(60, 120, 190, 255), outline=INK, width=3)
    d.arc((x, y - h - 10 * s, x + w / 2 + 20 * s, y - h * 0.6), 270, 90, fill=INK, width=int(6 * s))


def pump(d, cx, cy, on, t):
    d.rounded_rectangle((cx - 230, cy - 150, cx + 120, cy + 150), 30, fill=(METAL if on else (200, 200, 204)) + (255,),
                        outline=INK, width=7)
    for i in range(5):
        x = cx - 190 + i * 60
        d.line((x, cy - 110, x, cy + 110), fill=(140, 146, 158, 255), width=6)
    d.ellipse((cx + 90, cy - 130, cx + 350, cy + 130), fill=(236, 236, 240, 255), outline=INK, width=7)
    a = t * 9 if on else 0.4
    for k in range(3):                                                # three fan blades
        ang = a + k * 2 * math.pi / 3
        d.line((cx + 220, cy, cx + 220 + 100 * math.cos(ang), cy + 100 * math.sin(ang)), fill=RED if on else INK, width=14)
    d.rectangle((cx - 200, cy + 150, cx + 320, cy + 190), fill=INK)


# ------------------------------------------------------------------ shots ------------------
def s_hook(span):
    def f(t):
        over, d = K.canvas()
        top = 1950
        d.line((150, top, W * 2 - 150, top), fill=INK, width=8)
        well(d, W, top, 1000, 170, t=t)
        drops(d, W, top + 60, t)
        v = 18.5 * M.ease((t - 0.3) / (span * 0.6))
        K.write(over, W, 960, arabic_amount(v, 1), 300, 1.0 if t > 0.3 else 0, font="number")
        K.write(over, W, 1240, "لتر كل ثانية", 150, (t - 0.6) / 0.4, INK)
        K.write(over, W + 820, 960, "؟", 380, (t - span * 0.75) / 0.4)
        return K.finish(sheet(), over)
    return f


def s_tank(span):
    def f(t):
        over, d = K.canvas()
        q = M.ease(t / (span * 0.8))
        roof = 2600
        d.polygon([(200, roof), (W * 2 - 200, roof), (W * 2 - 200, roof + 500), (200, roof + 500)],
                  fill=(226, 214, 190, 255), outline=INK, width=8)       # the top of a house
        for i in range(4):
            d.rectangle((420 + i * 360, roof + 120, 600 + i * 360, roof + 330), fill=(200, 220, 236, 255), outline=INK,
                        width=5)
        x0, x1, y0, y1 = W - 380, W + 380, 1450, roof                    # a rooftop tank, cut open
        d.rounded_rectangle((x0, y0, x1, y1), 60, fill=(244, 244, 246, 255), outline=INK, width=9)
        wl = y1 - 20 - (y1 - y0 - 60) * q
        d.rounded_rectangle((x0 + 14, wl, x1 - 14, y1 - 14), 40, fill=WATER + (255,))
        d.ellipse((x0 + 100, y0 - 70, x1 - 100, y0 + 70), fill=(228, 228, 232, 255), outline=INK, width=8)
        d.line((x1 + 120, 1250, x1 + 120, y0 + 60, x1 - 20, y0 + 60), fill=INK, width=16)
        if q < 1:
            drops(d, x1 - 60, y0 + 140, t * 3, n=10, spread=30, rise=-300, size=12)
        K.write(over, W, 760, "١٠٠٠ لتر", 230, (t - 0.2) / 0.4, font="number")
        K.write(over, W, 1080, "أقل من ١٠٠ ثانية", 190, (t - span * 0.6) / 0.4, RED)
        return K.finish(sheet(), over)
    return f


def s_narrow(span):
    def f(t):
        over, d = K.canvas()
        px = 200                                                       # pixels per metre
        q = M.ease((t - span * 0.42) / 0.8)
        r = 800 * (1 - q) + 1.25 * px * q                             # a huge well shrinks to the real one
        cx, cy = W - 380 * q, 1650
        d.ellipse((cx - r, cy - r * 0.45, cx + r, cy + r * 0.45), fill=WATER + (255,), outline=INK, width=10)
        d.ellipse((cx - r * 0.86, cy - r * 0.36, cx + r * 0.86, cy + r * 0.36), outline=(230, 240, 250), width=5)
        if t > span * 0.3 and q < 0.6:
            K.write(over, W, 1050, "ضخم؟", 200, (t - span * 0.3) / 0.3)
        if q > 0.3:
            y = cy + r * 0.45 + 90
            M.stroke(d, [(cx - r, y), (cx + r, y)], (q - 0.3) / 0.5, 10)
            K.write(over, cx, y + 160, "١٫٥ إلى ٢٫٥ م", 130, (q - 0.5) / 0.4, font="number")
            if q > 0.65:
                car_side(d, W + 60, cy + 200, 4.5 * px * min(1, (q - 0.65) / 0.3))
            K.write(over, W + 60 + 2.25 * px, cy + 340, "طول سيارة", 110, (q - 0.85) / 0.15, INK)
            K.write(over, W, 1050, "بس لا!", 220, (q - 0.4) / 0.3)
        return K.finish(sheet(), over)
    return f


def s_depth(span):
    def f(t):
        over, d = K.canvas()
        top, depth = 820, 2000
        d.line((150, top, W * 2 - 150, top), fill=INK, width=8)
        rv = M.ease(t / (span * 0.5))
        well(d, W + 200, top, depth, 130, rv, springs=(t - span * 0.55) / 0.8, t=t)
        for m in (0, 10, 20, 30):
            y = top + depth * m / 30
            if m / 30 <= rv + 0.01:
                d.line((520, y, 640, y), fill=INK, width=6)
                K.write(over, 400, y, f"{arabic_amount(m)} م", 100, 1.0, INK, font="number")
        d.line((580, top, 580, top + depth * rv), fill=INK, width=5)
        K.write(over, W + 200, top + depth + 150, "٣٠ متر", 170, (t - span * 0.4) / 0.4, font="number")
        if t > span * 0.55:
            y = top + depth * 0.53
            K.write(over, W + 200 + 560, y - 160, "عيون موية", 130, (t - span * 0.6) / 0.4, WATER_DARK)
        return K.finish(sheet(), over)
    return f


def s_where(span):
    def f(t):
        over, d = K.canvas()
        cx, cy = 600, 2500
        d.ellipse((cx - 220, cy - 90, cx + 220, cy + 90), fill=WATER + (255,), outline=INK, width=8)
        k = (t - 0.2) / (span * 0.6)
        if k > 0:
            pts = [(cx + 200 + 1300 * u, cy - 900 * math.sin(math.pi * u * 0.8)) for u in np.linspace(0, 1, 40)]
            M.stroke(d, M.wobble(pts, 4, 4), k, 14, INK + (200,))
        K.write(over, W + 500, 1350, "؟", 520, (t - span * 0.5) / 0.3)
        return K.finish(sheet(), over)
    return f


def s_pumps(span):
    def f(t):
        over, d = K.canvas()
        first = (t % 2.4) < 1.2                                       # they take turns
        pump(d, 640, 1650, first, t)
        pump(d, 640, 2450, not first, t)
        K.write(over, 1680, 1650, "تشتغل" if first else "ترتاح", 160, 1.0, RED if first else INK)
        K.write(over, 1680, 2450, "ترتاح" if first else "تشتغل", 160, 1.0, INK if first else RED)
        cx, cy, r = W, 950, 230                                       # a clock going round
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(250, 246, 236, 255), outline=INK, width=8)
        for i in range(12):
            a = i * math.pi / 6
            d.line((cx + r * 0.82 * math.cos(a), cy + r * 0.82 * math.sin(a), cx + r * 0.95 * math.cos(a),
                    cy + r * 0.95 * math.sin(a)), fill=INK, width=6)
        a = -math.pi / 2 + t * 2.2
        d.line((cx, cy, cx + r * 0.75 * math.cos(a), cy + r * 0.75 * math.sin(a)), fill=RED, width=12)
        K.write(over, W, 2950, "٢٤ ساعة", 190, (t - 0.4) / 0.4, font="number")
        return K.finish(sheet(), over)
    return f


def s_pipe(span):
    def f(t):
        over, d = K.canvas()
        wx, wy = 1800, 1250
        d.ellipse((wx - 170, wy - 70, wx + 170, wy + 70), fill=WATER + (255,), outline=INK, width=8)
        K.write(over, wx, wy - 220, "البير", 120, 1.0, INK)
        tx0, tx1, ty0, ty1 = 220, 1100, 2000, 2800                    # the big tank at Kudai
        k = M.ease((t - 0.2) / (span * 0.45))
        path = [(wx, wy + 70), (wx, 1700), (1350, 1700), (1350, 2250), (tx1, 2250)]
        M.stroke(d, path, k, 30, INK + (255,))
        M.stroke(d, path, k, 18, WATER + (255,))
        if k >= 1:
            L = [0]
            for a, b in zip(path, path[1:]):
                L.append(L[-1] + math.dist(a, b))
            for i in range(14):                                       # water moving along the pipe
                s = ((t * 600 + i * L[-1] / 14) % L[-1])
                j = max(n for n in range(len(L) - 1) if L[n] <= s)
                u = (s - L[j]) / (L[j + 1] - L[j])
                x = path[j][0] + (path[j + 1][0] - path[j][0]) * u
                y = path[j][1] + (path[j + 1][1] - path[j][1]) * u
                d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=(230, 240, 250, 255))
        q = M.ease((t - span * 0.45) / (span * 0.5))
        d.rectangle((tx0, ty0, tx1, ty1), fill=(236, 236, 240, 255), outline=INK, width=10)
        d.rectangle((tx0 + 12, ty1 - 12 - (ty1 - ty0 - 24) * q, tx1 - 12, ty1 - 12), fill=WATER + (255,))
        K.write(over, (tx0 + tx1) / 2, ty0 - 150, "كدي", 150, (t - 0.6) / 0.4)
        K.write(over, (tx0 + tx1) / 2, 1100, "١٠ ملايين لتر", 170, (t - span * 0.55) / 0.4, font="number")
        return K.finish(sheet(), over)
    return f


def s_bottles(span):
    def f(t):
        over, d = K.canvas()
        by = 2350
        d.rounded_rectangle((120, by, W * 2 - 120, by + 90), 45, fill=(90, 90, 96, 255), outline=INK, width=6)
        for i in range(12):
            x = 200 + i * 160
            d.ellipse((x - 30, by + 15, x + 30, by + 75), fill=(150, 150, 156, 255), outline=INK, width=3)
        for i in range(8):                                            # bottles riding the belt
            x = (W * 2 + 200) - ((t * 260 + i * 300) % (W * 2 + 400))
            bottle(d, x, by, 1.3)
        k = M.ease((t - 0.3) / (span * 0.6))
        K.count(over, W, 1150, int(200000 * k), 260)
        K.write(over, W, 1430, "عبوة باليوم", 150, 1.0 if k > 0 else 0, INK)
        K.write(over, W, 1850, "٥ لتر", 170, (t - 0.5) / 0.4, font="number")
        return K.finish(sheet(), over)
    return f


def s_light(span):
    def f(t):
        over, d = K.canvas()
        y0, y1 = 1900, 2150
        glow = Image.new("RGBA", over.size, (0, 0, 0, 0))
        g = ImageDraw.Draw(glow)
        a = int(110 + 50 * math.sin(t * 5))
        g.rectangle((W - 360, y0 - 260, W + 360, y1 + 260), fill=(150, 90, 220, a))
        over.alpha_composite(glow)
        d.rectangle((150, y0, W * 2 - 150, y1), fill=WATER + (255,), outline=INK, width=10)
        for i in range(16):
            x = 150 + ((t * 500 + i * 120) % (W * 2 - 300))
            d.ellipse((x - 9, (y0 + y1) / 2 - 9, x + 9, (y0 + y1) / 2 + 9), fill=(230, 240, 250, 255))
        d.rounded_rectangle((W - 330, y0 - 240, W + 330, y0 - 120), 50, fill=(196, 160, 240, 255), outline=INK, width=7)
        d.rounded_rectangle((W - 330, y1 + 120, W + 330, y1 + 240), 50, fill=(196, 160, 240, 255), outline=INK, width=7)
        K.write(over, W, 1250, "أشعة", 220, (t - 0.3) / 0.4)
        K.write(over, W, 2750, "تحفظه صافي", 170, (t - span * 0.4) / 0.4, INK)
        return K.finish(sheet(), over)
    return f


def s_end(span):
    def f(t):
        over, d = K.canvas()
        cx, cy = W, 2250
        rng = np.random.default_rng(6)
        k = M.ease((t - 0.3) / (span * 0.7))
        for i in range(int(700 * k)):                                  # from one small well out to millions
            a = rng.uniform(0, 2 * math.pi)
            r = 200 + rng.uniform(0, 1) ** 0.6 * 1050
            x, y = cx + r * math.cos(a), cy + r * math.sin(a) * 0.55
            d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=GOLD + (220,))
        d.ellipse((cx - 150, cy - 60, cx + 150, cy + 60), fill=WATER + (255,), outline=GOLD, width=8)
        K.write(over, W, 980, "سبحان الله", 250, (t - 0.3) / 0.6, GOLD)
        K.write(over, W, 1330, "من آلاف السنين", 160, (t - span * 0.4) / 0.5, GOLD)
        return K.finish(sheet(True), over)
    return f


MAKERS = [s_hook, s_tank, s_narrow, s_depth, s_where, s_pumps, s_pipe, s_bottles, s_light, s_end]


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
