"""Makkah Clock Short in the paper-and-marker look: an ink sketch of the clock tower and its face
(tick marks only, no writing or emblem), the face against a 14-floor building and Big Ben, the long
hand against two buses, the mosaic up close, the height, the prayer-time lights and their 30 km
reach, the gold crescent against a 7-floor building. The Kaaba and the Grand Mosque are not drawn.

    python scripts/paper_clock.py narration.m4a out.mp4
    python scripts/paper_clock.py - out.mp4          (no voice, 3.2 s a line)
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

TOPIC = "makkah clock"
W, SS = M.W, M.SS
RED, INK = M.RED, M.INK
STONE = (226, 216, 196)
STONE_D = (200, 188, 164)
FACE = (250, 246, 232)
GREEN = (40, 150, 90)
GOLDC = (222, 178, 64)
GOLD_D = (160, 120, 36)
NIGHT_STONE = (40, 46, 74)


@lru_cache(maxsize=2)
def sheet(night: bool = False) -> Image.Image:
    return M.paper(W, M.H, M.NIGHT if night else M.PAPER, seed=81 if night else 80, grain=0.7 if night else 1.0)


def _card(make, y=2000):
    def f(t):
        over, _ = K.canvas()
        c = make(t)
        over.alpha_composite(c, (int(W - c.width / 2), int(y - c.height / 2)))
        return K.finish(sheet(), over)
    return f


def clock_face(d, cx, cy, r, t=0.0, night=False, width=6):
    """A plain clock dial: ticks and two hands, no numerals, no writing."""
    line = M.GOLD if night else INK
    d.rectangle((cx - r * 1.12, cy - r * 1.12, cx + r * 1.12, cy + r * 1.12), fill=(GREEN if not night else (30, 110, 70)) + (255,),
                outline=line, width=width)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=((255, 250, 230) if night else FACE) + (255,), outline=line, width=width)
    for i in range(60):
        a = i * math.pi / 30
        r0 = r * (0.80 if i % 5 == 0 else 0.88)
        d.line((cx + r0 * math.cos(a), cy + r0 * math.sin(a), cx + r * 0.95 * math.cos(a), cy + r * 0.95 * math.sin(a)),
               fill=INK, width=max(2, int(width * (1.2 if i % 5 == 0 else 0.5))))
    am = -math.pi / 2 + t * 0.35                               # the long hand moves slowly
    ah = -math.pi / 2 + 2.2 + t * 0.03
    d.line((cx, cy, cx + r * 0.80 * math.cos(am), cy + r * 0.80 * math.sin(am)), fill=INK, width=max(3, int(width * 1.3)))
    d.line((cx, cy, cx + r * 0.55 * math.cos(ah), cy + r * 0.55 * math.sin(ah)), fill=INK, width=max(4, int(width * 1.8)))
    d.ellipse((cx - r * 0.06, cy - r * 0.06, cx + r * 0.06, cy + r * 0.06), fill=INK)


def crescent(d, cx, cy, r, colour=GOLDC, line=INK):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=colour + (255,), outline=line, width=max(3, int(r / 14)))
    d.ellipse((cx - r * 0.55, cy - r * 1.1, cx + r * 1.25, cy + r * 0.6), fill=(0, 0, 0, 0))


def tower(d, cx, base, H, t=0.0, night=False, lit=0.0):
    """The clock tower in ink, H pixels for 601 m. Returns (face centre y, face half size, spire top y)."""
    m = H / 601
    line = M.GOLD if night else INK
    fill = NIGHT_STONE if night else STONE
    pod_w, pod_h = 330 * m, 110 * m                              # the podium
    d.rectangle((cx - pod_w / 2, base - pod_h, cx + pod_w / 2, base), fill=fill + (255,), outline=line, width=6)
    sw = 90 * m                                                  # the main shaft, with setbacks
    steps = [(base - pod_h, base - 300 * m, sw), (base - 300 * m, base - 390 * m, sw * 0.9)]
    for y0, y1, w in steps:
        d.rectangle((cx - w / 2, y1, cx + w / 2, y0), fill=fill + (255,), outline=line, width=6)
        for k in range(int((y0 - y1) / (12 * m))):              # rows of windows
            y = y1 + 6 * m + k * 12 * m
            d.line((cx - w / 2 + 6, y, cx + w / 2 - 6, y), fill=(STONE_D if not night else (70, 80, 120)) + (255,),
                   width=2)
    cy = base - 390 * m - 33 * m                                 # the clock section, 43 m faces
    half = 21.5 * m
    d.rectangle((cx - half * 1.25, cy - half * 1.6, cx + half * 1.25, cy + half * 1.35), fill=fill + (255,), outline=line,
                width=6)
    clock_face(d, cx, cy, half, t, night, width=max(2, int(4 * m)))
    top = cy - half * 1.6
    d.polygon([(cx - half * 1.25, top), (cx, top - 60 * m), (cx + half * 1.25, top)], fill=fill + (255,), outline=line,
              width=6)
    d.rectangle((cx - 5 * m, top - 170 * m, cx + 5 * m, top - 60 * m), fill=(GOLD_D if not night else M.GOLD) + (255,),
                outline=line, width=3)
    cr = 11.5 * m
    crescent(d, cx, top - 170 * m - cr, cr)
    if lit > 0:                                                  # prayer-time lights at the top
        rng = np.random.default_rng(int(t * 6))
        for i in range(40):
            a = rng.uniform(0, 2 * math.pi)
            L = (60 + rng.uniform(0, 160)) * m * lit
            col = GREEN if i % 2 else (255, 255, 255)
            x0, y0 = cx, top - 30 * m
            d.line((x0, y0, x0 + L * math.cos(a), y0 + L * math.sin(a)), fill=col + (int(220 * lit),), width=5)
    return cy, half, top - 170 * m - 2 * cr


def building(d, x0, base, w, floors, fh, fill=(226, 214, 190), night=False):
    d.rectangle((x0, base - floors * fh, x0 + w, base), fill=fill + (255,), outline=M.GOLD if night else INK, width=7)
    for f in range(floors):
        y = base - (f + 1) * fh
        d.line((x0, y, x0 + w, y), fill=INK, width=3)
        for j in range(2):
            wx = x0 + w * 0.15 + j * w * 0.45
            d.rectangle((wx, y + fh * 0.25, wx + w * 0.25, y + fh * 0.7), fill=(200, 220, 236, 255), outline=INK, width=2)


def bus(d, x, y, L, col=(60, 120, 190)):
    h = L * 0.27
    d.rounded_rectangle((x, y - h, x + L, y - h * 0.12), int(h * 0.12), fill=col + (255,), outline=INK, width=6)
    for i in range(6):
        wx = x + L * 0.06 + i * L * 0.15
        d.rectangle((wx, y - h * 0.85, wx + L * 0.11, y - h * 0.5), fill=(210, 230, 244, 255), outline=INK, width=3)
    for wx in (x + L * 0.17, x + L * 0.83):
        r = h * 0.16
        d.ellipse((wx - r, y - h * 0.12 - r, wx + r, y - h * 0.12 + r), fill=INK)


def big_ben(d, cx, base, H):
    """A plain sketch of Big Ben's tower, H pixels tall."""
    w = H * 0.13
    d.rectangle((cx - w / 2, base - H * 0.75, cx + w / 2, base), fill=(214, 196, 150, 255), outline=INK, width=5)
    cy = base - H * 0.68
    d.ellipse((cx - w * 0.38, cy - w * 0.38, cx + w * 0.38, cy + w * 0.38), fill=FACE + (255,), outline=INK, width=4)
    d.polygon([(cx - w / 2, base - H * 0.75), (cx, base - H), (cx + w / 2, base - H * 0.75)], fill=(120, 120, 130, 255),
              outline=INK, width=5)


GROUND = 2950


# ------------------------------------------------------------------ shots ------------------
def s_hook(span):
    def f(t):
        over, d = K.canvas()
        k = M.ease((t - span * 0.35) / (span * 0.45))
        if k < 0.6:                                              # far away: a small tower
            q = 1 - k / 0.6
            tower(d, W, GROUND, 1900 * (0.45 + 0.55 * (1 - q)), t)
            d.line((150, GROUND, 2010, GROUND), fill=INK, width=6)
        else:                                                    # then right next to the face
            q = (k - 0.6) / 0.4
            r = 500 + 300 * q
            clock_face(d, W, 1850, r, t, width=12)
        K.write(over, W, 3250 if k < 0.6 else 3150, "؟", 340, (t - span * 0.8) / 0.3)
        return K.finish(sheet(), over)
    return f


def s_face(span):
    def f(t):
        over, d = K.canvas()
        top, base = 1050, GROUND
        side = base - top                                         # 43 m
        x0 = 1000
        clock_face(d, x0 + side / 2, top + side / 2, side / 2 / 1.12, t, width=10)
        k = M.ease(t / (span * 0.6))
        fh = side / 14                                            # 14 floors at ~3 m
        building(d, 250, base, 520, int(14 * k), fh)
        d.line((150, base, 2010, base), fill=INK, width=8)
        q = M.ease((t - 0.3) / 0.6)
        if q > 0:
            M.stroke(d, [(x0 - 60, base), (x0 - 60, base - side * q)], 1.0, 14)
            K.write(over, W, 800, "٤٣ متر", 230, (q - 0.4) / 0.4, font="number")
        K.write(over, 510, top - 80, f"{arabic_amount(int(14 * k))} دور", 120, 1.0 if k > 0.05 else 0, INK)
        return K.finish(sheet(), over)
    return f


def s_bigben(span):
    def f(t):
        over, d = K.canvas()
        R = 640
        clock_face(d, W + 300, 1850, R / 1.12, t, width=10)
        k = M.ease((t - 0.3) / 0.6)
        if k > 0:
            r = R / 6                                             # Big Ben's dial: a sixth of the width
            d.ellipse((330 - r, 1850 - r, 330 + r, 1850 + r), fill=FACE + (255,), outline=INK, width=6)
            for i in range(12):
                a = i * math.pi / 6
                d.line((330 + r * 0.75 * math.cos(a), 1850 + r * 0.75 * math.sin(a), 330 + r * 0.92 * math.cos(a),
                        1850 + r * 0.92 * math.sin(a)), fill=INK, width=4)
            K.write(over, 330, 2180, "بيغ بن", 120, (k - 0.3) / 0.4, INK)
            K.write(over, W + 300, 900, "× ٦", 260, (t - span * 0.5) / 0.4, font="number")
        return K.finish(sheet(), over)
    return f


def s_not(span):
    def f(t):
        over, d = K.canvas()
        clock_face(d, W, 1900, 420, t * 3, width=10)
        q = (t - span * 0.5) / 0.3
        if q > 0:
            K.write(over, W, 3050, "لا!", 320, (q - 0.2) / 0.4)
        return K.finish(sheet(), over)
    return f


def s_hand(span):
    def f(t):
        over, d = K.canvas()
        px = 1760 / 24                                            # two 12 m buses fill the width
        y = 2700
        k = M.ease((t - 0.2) / (span * 0.45))
        bus(d, 200, y, 12 * px * min(1, k * 2), (60, 120, 190))
        if k > 0.5:
            bus(d, 200 + 12 * px, y, 12 * px * min(1, (k - 0.5) * 2), (200, 80, 60))
        q = M.ease((t - span * 0.4) / 0.6)
        if q > 0:                                                 # the long hand, 22 m, laid above them
            L = 22 * px * q
            yh = 2050
            d.polygon([(200, yh - 30), (200 + L, yh - 8), (200 + L + 40, yh), (200 + L, yh + 8), (200, yh + 30)],
                      fill=INK)
            d.ellipse((200 - 50, yh - 50, 200 + 50, yh + 50), fill=INK)
            K.write(over, W, 1500, "٢٢ متر", 240, (q - 0.5) / 0.4, font="number")
        return K.finish(sheet(), over)
    return f


def s_mosaic(span):
    def f(t):
        over, d = K.canvas()
        clock_face(d, W, 1900, 520, t, width=10)
        q = M.ease((t - 0.3) / 0.6)
        if q > 0:
            cx, cy, r = W + 260, 2250, 360 * q + 1
            lens = Image.new("RGBA", over.size, (0, 0, 0, 0))
            ld = ImageDraw.Draw(lens)
            rng = np.random.default_rng(3)
            cell = 36
            for gy in range(int(cy - r), int(cy + r), cell):
                for gx in range(int(cx - r), int(cx + r), cell):
                    col = [GREEN, GOLDC, (240, 236, 220), (30, 110, 70), GOLD_D][rng.integers(0, 5)]
                    ld.rectangle((gx + 2, gy + 2, gx + cell - 3, gy + cell - 3), fill=col + (255,))
            mask = Image.new("L", over.size, 0)
            ImageDraw.Draw(mask).ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
            over.paste(lens, (0, 0), mask)
            d = ImageDraw.Draw(over)
            d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=INK, width=16)
            a = math.radians(45)
            d.line((cx + r * math.cos(a), cy + r * math.sin(a), cx + (r + 300) * math.cos(a), cy + (r + 300) * math.sin(a)),
                   fill=(110, 80, 50), width=44)
        k = M.ease((t - 0.4) / (span * 0.6))
        K.write(over, W, 900, f"+{arabic_amount(int(90 * k))} مليون", 220, 1.0 if k > 0 else 0, font="number")
        K.write(over, W, 1170, "قطعة فسيفساء", 140, 1.0 if k > 0 else 0, INK)
        return K.finish(sheet(), over)
    return f


def s_why(span):
    def f(t):
        over, d = K.canvas()
        H = 2300
        cy, half, _ = tower(d, 1250, GROUND, H, t)
        d.line((150, GROUND, 2010, GROUND), fill=INK, width=6)
        k = M.ease((t - 0.2) / (span * 0.5))
        if k > 0:
            x = 560
            M.stroke(d, [(x, GROUND), (x, GROUND - (GROUND - cy) * k)], 1.0, 14)
            K.write(over, x, cy - 160, "٤٠٠ م", 200, (k - 0.6) / 0.4, font="number")
        K.write(over, 1800, 1100, "؟", 380, (t - span * 0.6) / 0.3)
        return K.finish(sheet(), over)
    return f


def s_lights(span):
    def f(t):
        over, d = K.canvas()
        flash = 0.5 + 0.5 * math.sin(t * 6)
        tower(d, W, GROUND + 900, 3200, t, lit=max(0.05, flash) if t > 0.4 else 0)
        k = M.ease((t - 0.3) / (span * 0.6))
        K.count(over, W, 2700, int(21000 * k), 240)
        K.write(over, W, 2960, "لمبة أخضر وأبيض", 140, 1.0 if k > 0 else 0, INK)
        return K.finish(sheet(), over)
    return f


def s_rings(span):
    def f(t):
        over, d = K.canvas()
        cx, cy = W, 1950
        k = M.ease((t - 0.2) / (span * 0.6))
        for i, frac in enumerate((0.33, 0.66, 1.0)):              # rings out to 30 km, seen from above
            r = 900 * frac * k
            if r > 4:
                d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=GREEN + (200,), width=10 - i * 2)
        d.ellipse((cx - 40, cy - 40, cx + 40, cy + 40), fill=GREEN + (255,), outline=INK, width=6)
        if k > 0.9:                                               # a car at the edge still sees it
            x = cx + 900 * math.cos(-0.6)
            y = cy + 900 * math.sin(-0.6)
            d.rounded_rectangle((x - 70, y - 30, x + 70, y + 30), 14, fill=(200, 70, 60, 255), outline=INK, width=5)
            M.stroke(d, [(x - 60, y), (cx + 60, cy - 20)], (t - span * 0.7) / 0.3, 8, INK + (160,))
        K.write(over, W, 3150, "٣٠ كيلو", 240, (k - 0.6) / 0.4, font="number")
        return K.finish(sheet(), over)
    return f


def s_crescent(span):
    def f(t):
        over, d = K.canvas()
        side = 1400                                               # 23 m
        k = M.ease((t - 0.2) / 0.7)
        crescent(d, 1350, GROUND - side / 2, side / 2 * k + 2)
        fh = side / 7.6
        floors = int(7 * M.ease((t - 0.4) / (span * 0.5)))
        building(d, 220, GROUND, 420, floors, fh)
        d.line((150, GROUND, 2010, GROUND), fill=INK, width=8)
        K.write(over, 1350, 1100, "٢٣ متر", 230, (t - span * 0.4) / 0.4, font="number")
        K.write(over, 430, GROUND - floors * fh - 90, f"{arabic_amount(floors)} أدوار", 110, 1.0 if floors else 0, INK)
        return K.finish(sheet(), over)
    return f


def s_end(span):
    def f(t):
        over, d = K.canvas()
        flash = 0.5 + 0.5 * math.sin(t * 4)
        tower(d, W, GROUND, 2100, t, night=True, lit=flash)
        K.write(over, W, 3300, "ما شاء الله", 230, (t - 0.3) / 0.6, M.GOLD, font="number")
        return K.finish(sheet(True), over)
    return f


MAKERS = [s_hook, s_face, s_bigben, s_not, s_hand, s_mosaic, s_why, s_lights, s_rings, s_crescent, s_end]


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
