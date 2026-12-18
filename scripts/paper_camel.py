"""Camel Short in the paper-and-marker look, with the fuller detail the owner asked for (18 Dec):
a desert backdrop that breathes (sun, drifting clouds, birds, dunes, palms), a camel that walks, the
hump opened to show fat, blood cells swelling, the nose catching breath, a thermometer swinging,
and the festival at Al-Sayahid.

    python scripts/paper_camel.py narration.m4a out.mp4
    python scripts/paper_camel.py - out.mp4          (no voice, 3.2 s a line)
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

TOPIC = "camel water"
W, SS = M.W, M.SS
RED, INK = M.RED, M.INK
WATER = (86, 150, 214)
WATER_D = (60, 118, 186)
GROUND = 2700


@lru_cache(maxsize=2)
def sheet(night: bool = False) -> Image.Image:
    return M.paper(W, M.H, M.NIGHT if night else M.PAPER, seed=111 if night else 110, grain=0.7 if night else 1.0)


def drop(d, x, y, r, colour=WATER):
    d.polygon([(x, y - r * 1.6), (x - r * 0.85, y - r * 0.2), (x + r * 0.85, y - r * 0.2)], fill=colour + (255,))
    d.ellipse((x - r, y - r, x + r, y + r), fill=colour + (255,), outline=INK, width=max(2, int(r / 10)))
    d.line((x - r * 0.85, y - r * 0.25, x, y - r * 1.6, x + r * 0.85, y - r * 0.25), fill=INK, width=max(2, int(r / 10)))
    d.arc((x - r * 0.6, y - r * 0.6, x + r * 0.1, y + r * 0.2), 160, 250, fill=(230, 240, 250), width=max(2, int(r / 6)))


def desert(over, d, t, base=GROUND - 150, palms=True, birds=True):
    """The living backdrop: sun, drifting clouds, birds, dunes, a palm or two."""
    S.sun(d, 1760, 860, 95, t)
    S.cloud(d, 380 + 25 * t, 820, 1.1)
    S.cloud(d, 1150 + 15 * t, 1050, 0.75)
    if birds:
        S.birds(d, 700 + 30 * t, 980, t, n=3, s=0.9)
    S.dunes(d, base)
    if palms:
        S.palm(d, 1950, base + 60, 560, t)
        S.palm(d, 1800, base + 90, 420, t + 1)


def _card(make, y=2000):
    def f(t):
        over, _ = K.canvas()
        c = make(t)
        over.alpha_composite(c, (int(W - c.width / 2), int(y - c.height / 2)))
        return K.finish(sheet(), over)
    return f


# ------------------------------------------------------------------ shots ------------------
def s_hook(span):
    def f(t):
        over, d = K.canvas()
        desert(over, d, t)
        k = M.ease((t - 0.3) / (span * 0.65))
        tx0, tx1, ty0, ty1 = 160, 760, 2380, 2620                  # a stone trough, draining
        d.rectangle((tx0, ty0, tx1, ty1), fill=(170, 160, 150, 255), outline=INK, width=8)
        lvl = ty0 + 30 + (ty1 - ty0 - 50) * k
        d.rectangle((tx0 + 18, lvl, tx1 - 18, ty1 - 18), fill=WATER + (255,))
        for i in range(4):
            x = tx0 + 60 + i * 150
            d.arc((x - 40, lvl - 10, x + 40, lvl + 14), 200, 340, fill=(230, 240, 250), width=4)
        S.camel(over, 1180, GROUND, 980, t)
        K.write(over, 640, 1350, f"+{arabic_amount(int(100 * k))} لتر", 210, 1.0 if k > 0 else 0, font="number")
        K.write(over, 1600, 1450, "؟", 360, (t - span * 0.78) / 0.3)
        return K.finish(sheet(), over)
    return f


def bottle(d, x, y, s=1.0):
    w, h = 34 * s, 92 * s
    d.rounded_rectangle((x - w / 2, y - h, x + w / 2, y), int(8 * s), fill=(214, 236, 250, 255), outline=INK, width=3)
    d.rectangle((x - w / 2 + 3, y - h * 0.62, x + w / 2 - 3, y - 4), fill=WATER + (255,))
    d.rectangle((x - 9 * s, y - h - 14 * s, x + 9 * s, y - h), fill=(40, 100, 200, 255), outline=INK, width=2)


def s_bottles(span):
    def f(t):
        over, d = K.canvas()
        k = M.ease((t - 0.2) / (span * 0.7))
        n = int(200 * k)
        for i in range(n):                                        # 10 rows of 20
            r_, c_ = divmod(i, 20)
            bottle(d, 130 + c_ * 100, 860 + r_ * 150 + 130, 1.3)
        S.camel(over, 1600, 3080, 600, t, walk=False)
        K.count(over, 560, 2700, n, 260)
        K.write(over, 560, 2950, "علبة", 150, 1.0 if n else 0, INK)
        return K.finish(sheet(), over)
    return f


def s_myth(span):
    def f(t):
        over, d = K.canvas()
        desert(over, d, t, birds=False)
        S.camel(over, 1080, GROUND, 1150, t)
        bx, by = 1120, 1020                                       # a thought bubble of water drops over the hump
        d.ellipse((bx - 330, by - 200, bx + 330, by + 200), fill=(252, 250, 244, 255), outline=INK, width=6)
        for r_ in (32, 22):
            d.ellipse((bx - 60 - r_ * 3, by + 260 + r_ * 2 - r_, bx - 60 - r_ * 3 + r_ * 2, by + 260 + r_ * 2 + r_),
                      fill=(252, 250, 244, 255), outline=INK, width=4)
        for i in range(3):
            drop(d, bx - 160 + i * 160, by + 40, 54)
        q = (t - span * 0.55) / 0.3
        if q > 0:
            for o in (-1, 1):
                L = 300 * min(1, q)
                M.stroke(d, M.wobble([(bx - L, by - L * o * 0.55), (bx + L, by + L * o * 0.55)], 4 + o, 4), 1, 24)
            K.write(over, W, 3150, "لا!", 300, (q - 0.4) / 0.4)
        return K.finish(sheet(), over)
    return f


def s_fat(span):
    def f(t):
        over, d = K.canvas()
        S.dunes(d, GROUND - 150)
        k = M.ease((t - 0.2) / 0.7)
        S.camel(over, 1080, GROUND + 40, 1400, t, hump_cut=k)
        K.write(over, 1000, 860, "دهن", 200, (t - 0.5) / 0.4, (190, 140, 30))
        q = M.ease((t - span * 0.4) / (span * 0.4))
        K.write(over, 1650, 860, f"{arabic_amount(int(35 * q))} كيلو", 180, 1.0 if q > 0 else 0, font="number")
        return K.finish(sheet(), over)
    return f


def s_question(span):
    def f(t):
        over, d = K.canvas()
        S.dunes(d, GROUND - 120)
        x = 2300 - ((t * 260) % 2700)
        S.camel(over, x, GROUND + 80, 520, t, walk=True)
        drop(d, W, 1800, 170)
        K.write(over, W, 1050, "؟", 460, (t - 0.1) / 0.3)
        return K.finish(sheet(), over)
    return f


def s_blood(span):
    def make(t):
        cw, ch = K.CW, 1700
        im = M.card(cw, ch, seed=113)
        d = ImageDraw.Draw(im)
        cx, cy, R = 40 + cw / 2, 40 + 800, 640
        d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(252, 236, 232, 255), outline=INK, width=14)
        k = 0.5 + 0.5 * math.sin(t * 2.4)                          # the cells fill with water and ease back
        rng = np.random.default_rng(5)
        for i in range(14):
            a = rng.uniform(0, 2 * math.pi)
            rr = rng.uniform(0, R - 170)
            x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
            w = 120 * (1 + 0.45 * k)
            h = 68 * (1 + 0.6 * k)
            d.ellipse((x - w / 2, y - h / 2, x + w / 2, y + h / 2), fill=(200, 60, 60, 255), outline=(120, 30, 30), width=5)
            d.ellipse((x - w / 4, y - h / 5, x + w / 4, y + h / 5), fill=(230, 110, 110, 255))
            if k > 0.5:
                drop(d, x + w / 2 + 10, y - h / 2 - 10, 16)
        a = math.radians(45)
        d.line((cx + R * math.cos(a), cy + R * math.sin(a), cx + (R + 380) * math.cos(a), cy + (R + 380) * math.sin(a)),
               fill=(110, 80, 50), width=60)
        K.write(im, cx, 40 + 1590, "تنتفخ.. وما تنفجر", 140, (t - 0.6) / 0.4)
        return im
    return _card(make, y=1950)


def s_nose(span):
    def f(t):
        over, d = K.canvas()
        X, B, Sc = 2550, 3650, 2300
        S.camel(over, X, B, Sc, t)                                 # a close-up: the head fills the frame
        nx, ny = X - 0.655 * Sc, B - 1.16 * Sc
        for i in range(5):                                        # breath going out...
            p = (t * 0.7 + i / 5) % 1
            x = nx - 80 - 520 * p
            y = ny + 40 - 60 * math.sin(p * 3)
            r = 30 + 50 * p
            d.arc((x - r, y - r, x + r, y + r), 30, 300, fill=(150, 150, 160, int(220 * (1 - p))), width=8)
        for i in range(6):                                        # ...and the water coming back in
            p = (t * 0.9 + i / 6) % 1
            x = nx - 600 + 520 * p
            y = ny + 160 + 40 * math.sin(p * 4 + i)
            drop(d, x, y, 30)
        M.stroke(d, [(nx - 560, ny + 420), (nx - 120, ny + 260)], (t - 0.4) / 0.5, 12)
        K.write(over, 560, ny + 560, "الزفير", 180, (t - 0.3) / 0.4, INK)
        return K.finish(sheet(), over)
    return f


def s_temp(span):
    def f(t):
        over, d = K.canvas()
        k = 0.5 + 0.5 * math.sin(t * 1.6 - 1.5)                    # day and night, back and forth
        if k > 0.5:
            S.sun(d, 1700, 900, 95 * (k - 0.5) * 2 + 1, t)
        else:
            m = (0.5 - k) * 2
            d.ellipse((1620, 820, 1780, 980), fill=(240, 236, 210, int(255 * m)), outline=INK)
            d.ellipse((1660, 800, 1820, 960), fill=M.PAPER + (int(255 * m),))
        S.dunes(d, GROUND - 150)
        S.camel(over, 760, GROUND, 900, t)
        tx, ty0, ty1 = 1700, 1250, 2350                          # the thermometer swings 34..41
        d.rounded_rectangle((tx - 50, ty0, tx + 50, ty1), 50, fill=(252, 252, 252, 255), outline=INK, width=7)
        d.ellipse((tx - 95, ty1 - 50, tx + 95, ty1 + 140), fill=RED, outline=INK, width=7)
        level = ty1 - 60 - (ty1 - ty0 - 120) * (0.2 + 0.7 * k)
        d.rectangle((tx - 24, level, tx + 24, ty1 + 20), fill=RED)
        K.write(over, 1700, 1050, f"{arabic_amount(int(round(34 + 7 * k)))}°", 220, 1.0, font="number")
        return K.finish(sheet(), over)
    return f


def s_quarter(span):
    def f(t):
        over, d = K.canvas()
        desert(over, d, t, birds=False, palms=False)
        S.camel(over, 1450, GROUND, 860, t)
        cx, cy, r = 600, 1650, 380                                 # a big drop, a quarter of it gone
        k = M.ease((t - 0.3) / (span * 0.5))
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=WATER + (255,), outline=INK, width=8)
        d.pieslice((cx - r, cy - r, cx + r, cy + r), -90, -90 + 90 * k, fill=(250, 248, 240, 255), outline=INK, width=6)
        K.write(over, cx, 1050, "ربع وزنه", 170, (t - 0.4) / 0.4)
        K.write(over, cx, cy + r + 170, "٢٥٪", 200, (k - 0.6) / 0.4, font="number")
        return K.finish(sheet(), over)
    return f


def s_festival(span):
    def f(t):
        over, d = K.canvas()
        S.dunes(d, GROUND - 260, layers=((90, S.SAND),))
        for i in range(3):                                         # tents
            x = 300 + i * 520
            d.polygon([(x - 200, 2200), (x, 1990), (x + 200, 2200)], fill=(246, 240, 226, 255), outline=INK, width=6)
            d.line((x, 1990, x, 1900), fill=INK, width=5)
            S.flag(d, x, 1900, 140, t + i, [(40, 140, 80), (200, 60, 50), (40, 90, 170)][i])
        rng = np.random.default_rng(2)
        for i in range(70):                                        # people watching, far away
            x, y = rng.uniform(120, 2040), rng.uniform(2260, 2330)
            d.ellipse((x - 10, y - 10, x + 10, y + 10), fill=(250, 250, 250, 255), outline=INK, width=2)
        for i in range(3):                                         # camels walking past
            x = 2300 - ((t * 220 + i * 760) % 2900)
            S.camel(over, x, GROUND + 120, 560, t + i, walk=True, colour=[(196, 148, 92), (230, 214, 186), (120, 84, 56)][i])
        K.write(over, W, 900, "٤٠ يوم", 220, (t - 0.3) / 0.4, font="number")
        k = M.ease((t - 0.6) / (span * 0.5))
        K.write(over, W, 1250, f"+{arabic_amount(int(70 * k))} شوط", 190, 1.0 if k > 0 else 0, font="number")
        return K.finish(sheet(), over)
    return f


def s_end(span):
    def f(t):
        over, d = K.canvas()
        rng = np.random.default_rng(9)
        for _ in range(110):
            x, y = rng.uniform(0, W * 2), rng.uniform(620, 1900)
            r = rng.uniform(2, 6)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(240, 232, 200, int(150 + 100 * math.sin(t * 2 + x))))
        d.ellipse((1560, 760, 1800, 1000), fill=(244, 236, 200, 255))
        d.ellipse((1620, 730, 1860, 970), fill=M.NIGHT + (255,))
        S.dunes(d, GROUND - 120, layers=((140, (52, 56, 86)), (100, (40, 44, 70))))
        x = 2300 - ((t * 200) % 2700)
        S.camel(over, x, GROUND + 60, 720, t, walk=True, colour=(70, 64, 80), night=True)
        K.write(over, W, 1250, "سبحان الله", 250, (t - 0.3) / 0.6, M.GOLD, font="number")
        return K.finish(sheet(True), over)
    return f


MAKERS = [s_hook, s_bottles, s_myth, s_fat, s_question, s_blood, s_nose, s_temp, s_quarter, s_festival, s_end]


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
