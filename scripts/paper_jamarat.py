"""Jamarat Short in the paper-and-marker look: a pile of pebbles and the trucks it would fill, the
70 / 49 count, a cut-away of the five-floor bridge with pilgrims as tiny dots seen from far, the
mist, then the belts under the floor, the vault and the trucks below. No faces, no Kaaba.

    python scripts/paper_jamarat.py narration.m4a out.mp4
    python scripts/paper_jamarat.py - out.mp4          (no voice, 3.2 s a line)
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

TOPIC = "jamarat pebbles"
W, SS = M.W, M.SS
RED, INK = M.RED, M.INK
CONCRETE = (222, 214, 198)
CONCRETE_D = (196, 186, 166)
PEBBLE = [(150, 146, 140), (120, 116, 110), (170, 164, 154), (100, 98, 94)]
WALL = (170, 170, 176)
MIST = (110, 170, 220)
TRUCK = (230, 170, 50)


@lru_cache(maxsize=2)
def sheet(night: bool = False) -> Image.Image:
    return M.paper(W, M.H, M.NIGHT if night else M.PAPER, seed=91 if night else 90, grain=0.7 if night else 1.0)


@lru_cache(maxsize=4)
def _pile_pts(n, seed=1):
    rng = np.random.default_rng(seed)
    pts = []
    for i in range(n):
        u = rng.uniform(-1, 1)
        h = (1 - abs(u)) ** 0.8
        pts.append((u, rng.uniform(0, h), rng.integers(0, 4), rng.uniform(0.7, 1.3)))
    pts.sort(key=lambda p: p[1])
    return pts


def pile(d, cx, base, half, height, k, n=900, size=16):
    """A heap of pebbles that grows from the bottom up as k goes 0..1."""
    for u, v, c, s in _pile_pts(n)[: int(n * k)]:
        x, y = cx + u * half, base - v * height
        r = size * s
        d.ellipse((x - r, y - r * 0.7, x + r, y + r * 0.7), fill=PEBBLE[c] + (255,), outline=INK, width=2)


def pebble(d, cx, cy, r):
    d.ellipse((cx - r, cy - r * 0.75, cx + r, cy + r * 0.75), fill=PEBBLE[0] + (255,), outline=INK, width=max(3, int(r / 12)))
    d.arc((cx - r * 0.6, cy - r * 0.5, cx + r * 0.2, cy + r * 0.1), 200, 300, fill=(230, 228, 224), width=max(3, int(r / 10)))


def truck(d, x, y, s=1.0, load=1.0, col=TRUCK):
    """A dump truck facing left, wheels on y."""
    L, h = 300 * s, 120 * s
    d.rectangle((x, y - h * 0.85, x + L * 0.28, y - h * 0.2), fill=col + (255,), outline=INK, width=max(2, int(4 * s)))
    d.rectangle((x + L * 0.04, y - h * 0.75, x + L * 0.2, y - h * 0.48), fill=(200, 222, 238, 255), outline=INK, width=2)
    d.polygon([(x + L * 0.3, y - h * 0.2), (x + L, y - h * 0.2), (x + L, y - h), (x + L * 0.36, y - h)],
              fill=col + (255,), outline=INK, width=max(2, int(4 * s)))
    if load > 0:
        d.chord((x + L * 0.36, y - h - 40 * s * load, x + L, y - h + 30 * s * load), 180, 360, fill=PEBBLE[1] + (255,),
                outline=INK, width=2)
    for wx in (x + L * 0.15, x + L * 0.62, x + L * 0.85):
        r = h * 0.2
        d.ellipse((wx - r, y - h * 0.2 - r, wx + r, y - h * 0.2 + r), fill=INK)


def bridge(d, x0, x1, ground, floors, fh, reveal=5.0, walls=True, night=False):
    """Cut-away of the bridge: slabs, columns, and the three pillar walls on each floor."""
    line = M.GOLD if night else INK
    slab = (40, 46, 74) if night else CONCRETE
    n = int(reveal)
    for f in range(min(floors, n + 1)):
        frac = 1.0 if f < n else reveal - n
        if frac <= 0:
            continue
        y = ground - (f + 1) * fh
        xr = x0 + (x1 - x0) * frac
        d.rectangle((x0, y, xr, y + 30), fill=slab + (255,), outline=line, width=5)
        for c in range(9):
            cx = x0 + 40 + c * (x1 - x0 - 80) / 8
            if cx < xr:
                d.rectangle((cx - 14, y + 30, cx + 14, y + fh), fill=((70, 80, 120) if night else CONCRETE_D) + (255,),
                            outline=line, width=3)
        if walls and frac >= 1:
            for j, wx in enumerate((0.25, 0.5, 0.75)):
                cx = x0 + (x1 - x0) * wx
                d.rounded_rectangle((cx - 70, y - fh * 0.55, cx + 70, y), 16, fill=WALL + (255,), outline=line, width=4)


def dots(d, x0, x1, y, t, n=60, speed=180, seed=0, colour=(250, 250, 250)):
    rng = np.random.default_rng(seed)
    base = rng.uniform(0, x1 - x0, n)
    jit = rng.uniform(-14, 14, n)
    for i in range(n):
        x = x0 + (base[i] + t * speed) % (x1 - x0)
        d.ellipse((x - 11, y + jit[i] - 11, x + 11, y + jit[i] + 11), fill=colour + (255,), outline=INK, width=2)


GROUND = 2950


# ------------------------------------------------------------------ shots ------------------
def s_hook(span):
    def f(t):
        over, d = K.canvas()
        k = M.ease((t - 0.2) / (span * 0.6))
        pile(d, W, GROUND, 900, 1300, k)
        d.line((120, GROUND, 2040, GROUND), fill=INK, width=8)
        K.write(over, W, 1000, f"+{arabic_amount(int(80 * k))} مليون", 240, 1.0 if k > 0 else 0, font="number")
        K.write(over, W, 1260, "حصاة", 140, 1.0 if k > 0 else 0, INK)
        K.write(over, W + 820, 1350, "؟", 380, (t - span * 0.75) / 0.3)
        return K.finish(sheet(), over)
    return f


def s_months(span):
    def make(t):
        cw, ch = K.CW, 1500
        im = M.card(cw, ch, seed=93)
        d = ImageDraw.Draw(im)
        k = M.ease((t - 0.2) / (span * 0.7))
        n = int(31 * k)                                           # 83.6 million seconds = about 31 months
        for i in range(36):
            r_, c_ = divmod(i, 12)
            x = 40 + cw - 120 - c_ * 155
            y = 40 + 260 + r_ * 300
            d.rectangle((x - 60, y, x + 60, y + 200), fill=(250, 248, 240, 255), outline=INK, width=5)
            d.rectangle((x - 60, y, x + 60, y + 50), fill=(RED if i < n else (200, 200, 200)), outline=INK, width=5)
            if i < n:
                d.line((x - 40, y + 80, x + 40, y + 180), fill=RED, width=8)
                d.line((x + 40, y + 80, x - 40, y + 180), fill=RED, width=8)
        K.write(im, 40 + cw / 2, 40 + 140, "كل ثانية حصاة.. بدون نوم", 110, 1.0, INK)
        K.write(im, 40 + cw / 2, 40 + 1300, "+ سنتين ونص", 190, (t - span * 0.55) / 0.4, font="number")
        return im
    return _card(make)


def _card(make, y=2050):
    def f(t):
        over, _ = K.canvas()
        c = make(t)
        over.alpha_composite(c, (int(W - c.width / 2), int(y - c.height / 2)))
        return K.finish(sheet(), over)
    return f


def s_count(span):
    def f(t):
        over, d = K.canvas()
        k = M.ease((t - 0.1) / (span * 0.5))
        n = int(70 * k)
        for i in range(n):                                        # 7 a row: 10 rows
            r_, c_ = divmod(i, 7)
            dim = t > span * 0.62 and i >= 49                     # the last day, for those who hasten
            x, y = 1880 - c_ * 230, 900 + r_ * 200
            if dim:
                d.ellipse((x - 50, y - 36, x + 50, y + 36), outline=(160, 160, 160), width=4)
            else:
                pebble(d, x, y, 50)
        if t > span * 0.62:
            K.write(over, 300, 1500, "٤٩", 280, (t - span * 0.62) / 0.3, font="number")
            K.write(over, 300, 1760, "لو تعجّل", 120, (t - span * 0.7) / 0.3, INK)
        K.write(over, 300, 1000, f"{arabic_amount(n)}", 280, 1.0 if n else 0, INK, font="number")
        return K.finish(sheet(), over)
    return f


def s_not(span):
    def f(t):
        over, d = K.canvas()
        d.rounded_rectangle((W - 160, 1200, W + 160, GROUND), 30, fill=WALL + (255,), outline=INK, width=8)
        d.ellipse((W - 520, GROUND - 110, W + 520, GROUND + 110), fill=(208, 200, 186, 255), outline=INK, width=6)
        pile(d, W, GROUND - 20, 420, 160, 1.0, n=260, size=14)
        d.line((120, GROUND, 2040, GROUND), fill=INK, width=8)
        q = (t - span * 0.45) / 0.3
        if q > 0:
            K.write(over, W, 3300, "لا!", 320, q)
        return K.finish(sheet(), over)
    return f


def s_bridge(span):
    def f(t):
        over, d = K.canvas()
        fh = 330
        rv = 5 * M.ease(t / (span * 0.75))
        bridge(d, 150, 2010, GROUND, 5, fh, rv)
        d.line((120, GROUND, 2040, GROUND), fill=INK, width=8)
        q = M.ease((t - span * 0.55) / 0.5)
        if q > 0:
            x = 2060
            M.stroke(d, [(x, GROUND), (x, GROUND - fh)], 1.0, 12)
            K.write(over, 1880, GROUND - fh / 2, "١٢ م", 120, q, font="number")
            M.stroke(d, [(150, 1060), (2010, 1060)], q, 12)
            K.write(over, W, 900, "٩٥٠ متر", 220, (q - 0.4) / 0.5, font="number")
        return K.finish(sheet(), over)
    return f


def s_flow(span):
    def f(t):
        over, d = K.canvas()
        bridge(d, 150, 2010, 2500, 1, 900, 1.0)
        dots(d, 150, 2010, 2500 - 900 - 90, t, n=70, speed=320, seed=1)
        dots(d, 150, 2010, 2500 - 900 - 160, t, n=70, speed=280, seed=2)
        k = M.ease((t - 0.2) / (span * 0.6))
        K.write(over, W, 820, f"{arabic_amount(int(300 * k))} ألف حاج", 200, 1.0 if k > 0 else 0, font="number")
        K.write(over, W, 1060, "كل ساعة", 130, 1.0 if k > 0 else 0, INK)
        K.write(over, W, 2900, "+٨٠ كل ثانية", 210, (t - span * 0.55) / 0.4, font="number")
        return K.finish(sheet(), over)
    return f


def s_mist(span):
    def f(t):
        over, d = K.canvas()
        bridge(d, 150, 2010, 2700, 1, 1100, 1.0, walls=False)
        rng = np.random.default_rng(4)
        for nz in range(5):                                       # nozzles under the slab
            nx, ny = 330 + nz * 370, 2700 - 1100 + 60
            d.rectangle((nx - 16, ny - 30, nx + 16, ny), fill=(170, 176, 186, 255), outline=INK, width=3)
            for i in range(26):
                p = (t * 0.9 + i / 26) % 1
                a = rng.uniform(-0.9, 0.9) + math.pi / 2
                L = 40 + 600 * p
                x, y = nx + L * math.cos(a), ny + L * math.sin(a)
                r = 12 * (1 - p) + 3
                d.ellipse((x - r, y - r, x + r, y + r), fill=MIST + (int(220 * (1 - p)),))
        k = M.ease((t - 0.3) / (span * 0.6))                      # a thermometer falling to 29
        tx, ty0, ty1 = 1900, 760, 1450
        d.rounded_rectangle((tx - 40, ty0, tx + 40, ty1), 40, fill=(250, 250, 250, 255), outline=INK, width=6)
        d.ellipse((tx - 75, ty1 - 40, tx + 75, ty1 + 110), fill=RED, outline=INK, width=6)
        level = ty0 + 60 + (ty1 - ty0 - 60) * (0.15 + 0.4 * k)
        d.rectangle((tx - 18, level, tx + 18, ty1 + 10), fill=RED)
        K.write(over, 1050, 1050, f"{arabic_amount(int(45 - 16 * k))}°", 260, 1.0 if t > 0.2 else 0, font="number")
        return K.finish(sheet(), over)
    return f


def s_question(span):
    def f(t):
        over, d = K.canvas()
        pebble(d, W, 2200, 300)
        K.write(over, W, 1150, "؟", 520, (t - 0.1) / 0.3)
        return K.finish(sheet(), over)
    return f


def _cutaway(d, t, belts=True, vault=False, trucks=False, k=1.0):
    floor_y = 1450
    d.rectangle((120, floor_y, 2040, floor_y + 60), fill=CONCRETE + (255,), outline=INK, width=6)
    for j, cx in enumerate((520, 1080, 1640)):                    # three basins under the walls
        d.rounded_rectangle((cx - 60, floor_y - 360, cx + 60, floor_y), 16, fill=WALL + (255,), outline=INK, width=4)
        d.polygon([(cx - 200, floor_y + 60), (cx + 200, floor_y + 60), (cx + 70, floor_y + 360), (cx - 70, floor_y + 360)],
                  fill=(236, 232, 222, 255), outline=INK, width=6)
        for i in range(10):                                       # pebbles dropping into the basin
            p = (t * 1.1 + i / 10) % 1
            x = cx + 120 * math.sin(i * 1.7) * (1 - p)
            y = floor_y + 70 + 280 * p
            d.ellipse((x - 12, y - 9, x + 12, y + 9), fill=PEBBLE[i % 4] + (255,), outline=INK, width=2)
    if belts:
        by = floor_y + 470
        d.rounded_rectangle((180, by, 1980, by + 70), 35, fill=(80, 80, 86, 255), outline=INK, width=6)
        for i in range(14):
            x = 230 + ((i * 130 - t * 260) % 1700)
            d.ellipse((x - 18, by + 12, x + 18, by + 58), fill=(140, 140, 146, 255), outline=INK, width=3)
            d.ellipse((x - 14, by - 22, x + 14, by), fill=PEBBLE[i % 4] + (255,), outline=INK, width=2)
    if vault:
        vy = floor_y + 640
        d.rectangle((260, vy, 1180, vy + 520), fill=(208, 200, 186, 255), outline=INK, width=8)
        pile(d, 720, vy + 510, 420, 330 * k, 1.0, n=320, size=14)
    if trucks:
        truck(d, 1300, GROUND + 260, 2.0, load=k)


def s_belts(span):
    def f(t):
        over, d = K.canvas()
        _cutaway(d, t)
        K.write(over, W, 820, "٣ سيور تحت الجسر", 170, (t - 0.3) / 0.4)
        M.stroke(d, [(2070, 1510), (2070, 1510 + 470)], (t - 0.6) / 0.4, 12)
        K.write(over, 1900, 2250, "١٥ م", 130, (t - 0.9) / 0.4, font="number")
        return K.finish(sheet(), over)
    return f


def s_vault(span):
    def f(t):
        over, d = K.canvas()
        k = M.ease((t - 0.2) / (span * 0.6))
        _cutaway(d, t, belts=True, vault=True, trucks=t > span * 0.45, k=k)
        K.write(over, 720, 820, "خزنة", 170, (t - 0.2) / 0.4)
        K.write(over, 1650, 820, "شاحنات", 150, (t - span * 0.5) / 0.4, INK)
        return K.finish(sheet(), over)
    return f


def s_away(span):
    def f(t):
        over, d = K.canvas()
        d.line((120, 2400, 2040, 2400), fill=INK, width=8)
        for i in range(12):
            x = 160 + i * 170
            d.line((x, 2440, x + 80, 2440), fill=INK, width=6)
        k = M.ease((t - 0.2) / (span * 0.7))
        truck(d, 1500 - 1300 * k, 2400, 1.6)
        d.polygon([(260, 2100), (380, 1960), (500, 2100)], fill=(200, 200, 204, 255), outline=INK, width=5)
        M.pin(d, 380, 1880, 0, 1.3)
        K.write(over, 380, 1700, "مكان معتمد", 130, (t - 0.4) / 0.4, INK)
        return K.finish(sheet(), over)
    return f


def s_end(span):
    def f(t):
        over, d = K.canvas()
        bridge(d, 150, 2010, GROUND, 5, 330, 5.0, walls=True, night=True)
        for f_ in range(5):
            y = GROUND - (f_ + 1) * 330 - 40
            dots(d, 150, 2010, y, t, n=26, speed=200 + 30 * f_, seed=10 + f_, colour=(255, 236, 170))
        K.write(over, W, 900, "ما شاء الله", 250, (t - 0.3) / 0.6, M.GOLD, font="number")
        return K.finish(sheet(True), over)
    return f


MAKERS = [s_hook, s_months, s_count, s_not, s_bridge, s_flow, s_mist, s_question, s_belts, s_vault, s_away, s_end]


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
