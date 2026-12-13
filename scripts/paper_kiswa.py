"""Kaaba Kiswa Short in the paper-and-marker look. The Kaaba itself is never drawn: only a flat panel
of black silk with a gold band, the strips it is woven from, the gold-plated thread, the belt, the
white band put on in the Hajj season, and a calendar. Embroidery is abstract gold pattern, never
written words.

    python scripts/paper_kiswa.py narration.m4a out.mp4
    python scripts/paper_kiswa.py - out.mp4          (no voice, 3.2 s a line)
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

TOPIC = "kaaba kiswa"
W, SS = M.W, M.SS
RED, INK = M.RED, M.INK
SILK = (24, 24, 28)
SILK_LIGHT = (46, 46, 54)
GOLDT = (214, 172, 60)
GOLD_DARK = (160, 120, 36)
WHITE = (246, 244, 238)


@lru_cache(maxsize=2)
def sheet(night: bool = False) -> Image.Image:
    return M.paper(W, M.H, M.NIGHT if night else M.PAPER, seed=71 if night else 70, grain=0.7 if night else 1.0)


def _card(make, y=2000):
    def f(t):
        over, _ = K.canvas()
        c = make(t)
        over.alpha_composite(c, (int(W - c.width / 2), int(y - c.height / 2)))
        return K.finish(sheet(), over)
    return f


def pattern(d, x0, y0, x1, y1, step=70, colour=GOLDT, width=5):
    """Abstract gold embroidery: a row of linked arches and diamonds (no letters)."""
    if x1 - x0 < 4:
        return
    h = y1 - y0
    d.rectangle((x0, y0, x1, y1), outline=colour, width=width)
    n = max(1, int((x1 - x0) // step))
    sx = (x1 - x0) / n
    for i in range(n):
        cx = x0 + sx * (i + 0.5)
        d.arc((cx - sx * 0.45, y0 + h * 0.18, cx + sx * 0.45, y1 + h * 0.5), 200, 340, fill=colour, width=width)
        d.polygon([(cx, y0 + h * 0.22), (cx + sx * 0.16, y0 + h * 0.5), (cx, y0 + h * 0.78),
                   (cx - sx * 0.16, y0 + h * 0.5)], outline=colour, width=max(2, width - 2))


def panel(d, x0, y0, x1, y1, lift=0.0, band=True, folds=True):
    """A flat black silk panel; band sits in the upper third; lift (px) raises the lower hem."""
    yb = y1 - lift
    d.rectangle((x0, y0, x1, yb), fill=SILK + (255,), outline=INK, width=8)
    if folds:
        for i in range(1, 6):                                   # soft folds in the silk
            x = x0 + i * (x1 - x0) / 6
            d.line((x, y0 + 10, x + 6, yb - 10), fill=SILK_LIGHT + (255,), width=10)
    if band:
        h = (y1 - y0)
        by0 = y0 + h * 0.28
        pattern(d, x0 + 20, by0, x1 - 20, by0 + h * 0.07, step=max(50, int((x1 - x0) / 9)))
    if lift > 0:                                                 # the rolled-up hem
        d.rounded_rectangle((x0 - 10, yb - 40, x1 + 10, yb + 20), 30, fill=SILK_LIGHT + (255,), outline=INK, width=6)


def izar(d, x0, y, x1, h):
    d.rectangle((x0, y, x1, y + h), fill=WHITE + (255,), outline=INK, width=7)
    for i in range(1, 8):
        x = x0 + i * (x1 - x0) / 8
        d.line((x, y + 8, x, y + h - 8), fill=(220, 216, 206, 255), width=4)


def spool(d, cx, cy, s=1.0, glow=False):
    w, h = 220 * s, 300 * s
    if glow:
        for r in range(6, 0, -1):
            a = 26 * (7 - r)
            d.ellipse((cx - w * 0.5 - r * 30, cy - h * 0.5 - r * 30, cx + w * 0.5 + r * 30, cy + h * 0.5 + r * 30),
                      fill=(240, 200, 90, a // 3))
    d.rectangle((cx - w / 2, cy - h / 2, cx + w / 2, cy - h / 2 + 40 * s), fill=(150, 110, 70, 255), outline=INK, width=5)
    d.rectangle((cx - w / 2, cy + h / 2 - 40 * s, cx + w / 2, cy + h / 2), fill=(150, 110, 70, 255), outline=INK, width=5)
    d.rectangle((cx - w * 0.38, cy - h / 2 + 40 * s, cx + w * 0.38, cy + h / 2 - 40 * s), fill=GOLDT + (255,),
                outline=INK, width=5)
    for i in range(9):
        y = cy - h / 2 + 50 * s + i * (h - 100 * s) / 8
        d.line((cx - w * 0.38, y, cx + w * 0.38, y + 8 * s), fill=GOLD_DARK + (255,), width=4)


def building(d, x0, base, w, floors, fh):
    d.rectangle((x0, base - floors * fh, x0 + w, base), fill=(226, 214, 190, 255), outline=INK, width=8)
    for f in range(floors):
        y = base - (f + 1) * fh
        d.line((x0, y, x0 + w, y), fill=INK, width=4)
        for j in range(2):
            wx = x0 + 50 + j * (w - 100) / 1.6
            d.rectangle((wx, y + fh * 0.25, wx + w * 0.22, y + fh * 0.7), fill=(200, 220, 236, 255), outline=INK, width=4)


# ------------------------------------------------------------------ shots ------------------
X0, X1, Y0, Y1 = W - 520, W + 520, 900, 2850           # the main silk panel


def s_hook(span):
    def f(t):
        over, d = K.canvas()
        q = M.ease((t - 0.5) / (span * 0.5))
        lift = 520 * q
        if q > 0:
            izar(d, X0, Y1 - lift, X1, lift * 2 / 3)
        panel(d, X0, Y0, X1, Y1, lift)
        if q > 0.1:
            xa = X1 + 160
            M.stroke(d, [(xa, Y1), (xa, Y1 - lift)], 1.0, 14)
            d.polygon([(xa - 30, Y1 - lift + 40), (xa + 30, Y1 - lift + 40), (xa, Y1 - lift)], fill=RED)
            K.write(over, xa + 180, Y1 - lift / 2, "٣ م", 190, (q - 0.3) / 0.3, font="number")
        K.write(over, W, 3200, "؟", 330, (t - span * 0.75) / 0.3)
        return K.finish(sheet(), over)
    return f


def s_height(span):
    def f(t):
        over, d = K.canvas()
        base, top = 2950, 950
        k = M.ease(t / (span * 0.5))
        panel(d, 1180, top, 1900, base)
        fh = (base - top) / 4                                    # 14 m: about a 4-storey building
        floors = min(4, int(5 * k))
        building(d, 300, base, 560, floors, fh)
        d.line((150, base, 2010, base), fill=INK, width=8)
        q = M.ease((t - span * 0.4) / 0.6)
        if q > 0:
            xa = 1060
            M.stroke(d, [(xa, base), (xa, base - (base - top) * q)], 1.0, 14)
            K.write(over, 1540, 760, "١٤ متر", 230, (q - 0.4) / 0.5, font="number")
        return K.finish(sheet(), over)
    return f


def s_strips(span):
    def f(t):
        over, d = K.canvas()
        k = M.ease((t - 0.2) / (span * 0.7))
        n = int(47 * k)
        x0, x1 = 230, 1930
        sw = (x1 - x0) / 47
        for i in range(n):                                        # strips woven one by one, right to left
            x = x1 - (i + 1) * sw
            d.rectangle((x, 1000, x + sw - 3, 2600), fill=(SILK if i % 2 else SILK_LIGHT) + (255,))
        if n:
            d.rectangle((x1 - n * sw, 1000, x1, 2600), outline=INK, width=6)
        K.count(over, W, 2850, n, 280)
        K.write(over, W, 3100, "قطعة حرير", 140, 1.0 if n else 0, INK)
        if n > 2:                                                 # one strip's width
            xs = x1 - sw
            d.line((xs, 960, xs + sw, 960), fill=RED, width=8)
            K.write(over, x1 - 60, 820, "٩٨ سم", 130, (t - 0.8) / 0.4, font="number")
        return K.finish(sheet(), over)
    return f


def s_magnify(span):
    def f(t):
        over, d = K.canvas()
        panel(d, X0, Y0, X1, Y1, band=False)
        q = M.ease((t - span * 0.35) / 0.6)
        if q > 0:
            cx, cy, r = W + 40, 1800, 330 * q + 1
            lens = Image.new("RGBA", over.size, (0, 0, 0, 0))
            ld = ImageDraw.Draw(lens)
            ld.ellipse((cx - r, cy - r, cx + r, cy + r), fill=SILK + (255,))
            for row in range(5):                                  # the gold thread work seen up close
                y = cy - r + 60 + row * 120
                pattern(ld, cx - r - 200, y, cx + r + 200, y + 80, step=110, width=9)
            mask = Image.new("L", over.size, 0)
            ImageDraw.Draw(mask).ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
            over.paste(lens, (0, 0), mask)
            d = ImageDraw.Draw(over)
            d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=INK, width=16)
            a = math.radians(45)
            d.line((cx + r * math.cos(a), cy + r * math.sin(a), cx + (r + 380) * math.cos(a),
                    cy + (r + 380) * math.sin(a)), fill=(110, 80, 50), width=44)
            K.write(over, W + 700, 1250, "لا!", 280, (q - 0.5) / 0.4)
        return K.finish(sheet(), over)
    return f


def s_thread(span):
    def f(t):
        over, d = K.canvas()
        cx, py = W, 2350
        d.polygon([(cx - 90, py + 420), (cx + 90, py + 420), (cx, py)], fill=(140, 120, 100, 255), outline=INK, width=6)
        k = M.ease((t - 0.2) / (span * 0.6))
        tilt = 0.12 * (1 - k)
        L = 760
        lx, ly = cx - L * math.cos(tilt), py + L * math.sin(tilt)
        rx, ry = cx + L * math.cos(tilt), py - L * math.sin(tilt)
        d.line((lx, ly, rx, ry), fill=INK, width=16)
        for (x, y) in ((lx, ly), (rx, ry)):
            d.arc((x - 220, y - 60, x + 220, y + 120), 0, 180, fill=INK, width=10)
        spool(d, lx, ly - 200, 1.0)
        for i in range(int(6 * k) + 1):                           # weights on the other pan
            d.rectangle((rx - 150 + (i % 3) * 100, ry - 70 - (i // 3) * 90, rx - 70 + (i % 3) * 100, ry - 5 - (i // 3) * 90),
                        fill=(120, 124, 132, 255), outline=INK, width=4)
        K.write(over, W, 1050, f"+{arabic_amount(int(100 * k))}", 300, 1.0 if t > 0.2 else 0, font="number")
        K.write(over, W, 1350, "كيلو", 160, (t - 0.4) / 0.4, INK)
        K.write(over, W, 3020, "فضة مطلية بالذهب", 170, (t - span * 0.5) / 0.4, GOLD_DARK)
        return K.finish(sheet(), over)
    return f


def s_belt(span):
    def f(t):
        over, d = K.canvas()
        k = M.ease((t - 0.2) / (span * 0.5))
        y0, y1 = 1500, 1720
        xr = 2010
        xl = xr - 1860 * k
        if k > 0:
            d.rectangle((xl, y0, xr, y1), fill=SILK + (255,), outline=INK, width=6)
            if xr - xl > 60:
                pattern(d, xl + 10, y0 + 30, xr - 10, y1 - 30, step=90)
            d.ellipse((xl - 70, y0 - 20, xl + 70, y1 + 20), fill=SILK_LIGHT + (255,), outline=INK, width=6)
        K.write(over, W, 1150, f"{arabic_amount(int(47 * k))} متر", 240, 1.0 if k > 0 else 0, font="number")
        q = M.ease((t - span * 0.55) / (span * 0.35))
        if q > 0:                                                  # the 16 pieces it is made of
            n = int(16 * q)
            for i in range(1, n + 1):
                x = 2010 - i * 1860 / 16                           # ticks beside the cloth, never across it
                d.line((x, y0 - 70, x, y0 - 15), fill=RED, width=8)
                d.line((x, y1 + 15, x, y1 + 70), fill=RED, width=8)
            K.count(over, W, 2250, n, 280)
            K.write(over, W, 2520, "قطعة", 150, 1.0 if n else 0, INK)
        return K.finish(sheet(), over)
    return f


def s_question(span):
    def f(t):
        over, d = K.canvas()
        panel(d, 760, 1300, 1400, 2600, 160 * (0.5 + 0.5 * math.sin(t * 2)))
        K.write(over, W, 900, "؟", 500, (t - 0.1) / 0.3)
        return K.finish(sheet(), over)
    return f


def shield(d, cx, cy, s=1.0):
    pts = [(cx, cy - 170 * s), (cx + 140 * s, cy - 110 * s), (cx + 120 * s, cy + 60 * s), (cx, cy + 180 * s),
           (cx - 120 * s, cy + 60 * s), (cx - 140 * s, cy - 110 * s)]
    d.polygon(pts, fill=(236, 244, 236, 255), outline=(40, 130, 70), width=int(12 * s))
    d.line((cx - 60 * s, cy, cx - 10 * s, cy + 60 * s, cx + 70 * s, cy - 60 * s), fill=(40, 130, 70), width=int(16 * s))


def s_crowd(span):
    def f(t):
        over, d = K.canvas()
        panel(d, X0, 700, X1, 2350)
        rng = np.random.default_rng(4)
        for i in range(260):                                       # a dense crowd, seen from far
            y = 2470 + (i // 26) * 55 + rng.uniform(-10, 10)
            x = (rng.uniform(0, W * 2) + t * 160 * (1 + (i // 26) % 3 * 0.2)) % (W * 2)
            d.ellipse((x - 14, y - 14, x + 14, y + 14), fill=(250, 250, 250, 255), outline=INK, width=3)
        q = M.ease((t - span * 0.4) / 0.5)
        if q > 0:                                                  # the cloth is protected
            shield(d, X1 + 260, 1500, 1.2 * q + 0.01)
            K.write(over, W, 3200, "حماية الحرير", 170, (q - 0.4) / 0.4, (40, 130, 70))
        return K.finish(sheet(), over)
    return f


def s_izar(span):
    def f(t):
        over, d = K.canvas()
        lift = 520
        q = M.ease((t - 0.2) / (span * 0.5))
        izar(d, X0, Y1 - lift, X1, lift * 2 / 3 * q)
        panel(d, X0, Y0, X1, Y1, lift)
        if q > 0.6:
            xa = X0 - 160
            M.stroke(d, [(xa, Y1 - lift), (xa, Y1 - lift / 3)], 1.0, 14)
            K.write(over, xa - 170, Y1 - lift * 2 / 3, "٢ م", 170, (q - 0.6) / 0.3, font="number")
        K.write(over, W, 3300, "إزار أبيض", 180, (t - span * 0.45) / 0.4)
        return K.finish(sheet(), over)
    return f


def s_calendar(span):
    def make(t):
        c = M.card(K.CW, 1900, seed=75)
        cd = ImageDraw.Draw(c)
        cx = 40 + K.CW / 2
        x0, x1, y0, y1 = cx - 520, cx + 520, 40 + 140, 40 + 1000
        flip = min(1.0, t / (span * 0.4))
        cd.rectangle((x0, y0, x1, y1), fill=(250, 248, 240, 255), outline=INK, width=8)
        cd.rectangle((x0, y0, x1, y0 + 200), fill=RED, outline=INK, width=8)
        for i in range(6):
            cd.ellipse((x0 + 90 + i * 170, y0 - 40, x0 + 130 + i * 170, y0 + 10), fill=INK)
        K.write(c, cx, y0 + 530, "١ محرم", 260, flip, font="number")
        q = M.ease((t - span * 0.45) / 0.6)
        if q > 0:                                                  # the new cloth, folded and tied
            fy = 40 + 1250
            for k in range(3):
                cd.rounded_rectangle((cx - 480 + k * 20, fy + k * 110 - 30 * (1 - q), cx + 480 - k * 20,
                                      fy + k * 110 + 100 - 30 * (1 - q)), 30, fill=SILK + (255,), outline=INK, width=6)
            pattern(cd, cx - 440, fy + 20, cx + 440, fy + 80, step=110)
        return c
    return _card(make)


def s_end(span):
    def f(t):
        over, d = K.canvas()
        rng = np.random.default_rng(7)
        for _ in range(70):
            x, y = rng.uniform(0, W * 2), rng.uniform(620, 1500)
            r = rng.uniform(2, 5)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(240, 232, 200, 200))
        spool(d, 560, 2300, 1.4, glow=True)
        k = M.ease((t - 0.3) / (span * 0.7))
        if k > 0:                                                  # the gold thread drawing the pattern
            pts = [(700 + 1250 * u, 2300 - 260 * math.sin(u * 7)) for u in np.linspace(0, k, max(2, int(60 * k)))]
            d.line(pts, fill=GOLDT + (255,), width=10, joint="curve")
            pattern(d, 700, 2700, 700 + 1250 * k + 1, 2820, step=100)
        K.write(over, W, 1000, "سبحان الله", 240, (t - 0.3) / 0.6, M.GOLD, font="number")
        K.write(over, W, 1350, "بأيادٍ سعودية", 160, (t - span * 0.35) / 0.5, M.GOLD)
        return K.finish(sheet(True), over)
    return f


MAKERS = [s_hook, s_height, s_strips, s_magnify, s_thread, s_belt, s_question, s_crowd, s_izar, s_calendar, s_end]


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
