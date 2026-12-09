"""Edge of the World Short in the paper-and-marker look: the cliff in ink with a shell circled in red,
the height and the drive from Riyadh, the old sea rising over the desert, the peninsula map with its
eastern half under water, layers of mud and shells turning to rock, the sea leaving and floods carving
the cliff, an 80-floor tower for scale, and the cliff at night.

    python scripts/paper_edge.py narration.m4a out.mp4
    python scripts/paper_edge.py - out.mp4          (no voice, 3.2 s a line)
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

TOPIC = "edge of the world"
W, SS = M.W, M.SS
RED, INK, GOLD = M.RED, M.INK, M.GOLD
SAND = (226, 196, 150)
SAND_DARK = (196, 160, 112)
ROCKS = [(214, 184, 140), (198, 164, 120), (226, 200, 160), (186, 152, 110), (208, 176, 132)]
SEA = (90, 150, 200)
EDGE = (45.99, 24.95)                    # Jebel Fihrayn, the Edge of the World
RIYADH = (46.68, 24.71)


@lru_cache(maxsize=2)
def sheet(night: bool = False) -> Image.Image:
    return M.paper(W, M.H, M.NIGHT if night else M.PAPER, seed=61 if night else 60, grain=0.7 if night else 1.0)


def wash(over, poly, colour):
    layer = Image.new("RGBA", over.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).polygon(poly, fill=colour)
    over.alpha_composite(layer)


def cliff_profile(x0=150, x1=2010, top=1500, foot=2700, edge=900):
    """Side view of the escarpment: a flat top on the right that drops in steps to the desert floor."""
    pts = [(x1, top), (edge + 120, top), (edge + 60, top + 60), (edge + 20, top + 330), (edge - 60, top + 420),
           (edge - 90, top + 760), (edge - 200, foot - 160), (edge - 420, foot - 40), (x0, foot)]
    return pts


def draw_cliff(d, pts, x0=150, x1=2010, foot=2700, night=False, layers=True):
    poly = pts + [(x0, foot + 200), (x1, foot + 200)]
    d.polygon(poly, fill=(40, 46, 74, 255) if night else ROCKS[0] + (255,))
    if layers and not night:
        top = pts[0][1]
        for i in range(1, 7):                                    # the bands of rock on the face
            y = top + i * (foot - top) / 7
            d.line((pts[-1][0], y, x1, y), fill=ROCKS[i % 5] + (255,), width=36)
        # cut the bands back to the cliff shape: paint the sky side again
        sky = [(x0 - 10, pts[0][1] - 400)] + pts[1:] + [(x0 - 10, foot)]
        d.polygon(sky, fill=(0, 0, 0, 0))
    d.line(pts, fill=GOLD if night else INK, width=9, joint="curve")
    d.rectangle((x0, foot, x1, foot + 200), fill=(30, 36, 60, 255) if night else SAND + (255,))
    d.line((x0, foot, x1, foot), fill=GOLD if night else INK, width=6)


def shell(d, cx, cy, s=1.0, colour=(240, 228, 206), line=INK):
    """A scallop shell in ink."""
    r = 70 * s
    pts = [(cx + r * math.cos(a), cy - r * 0.9 * math.sin(a)) for a in np.linspace(0.05, math.pi - 0.05, 20)]
    d.polygon([(cx, cy + r * 0.55)] + pts, fill=colour + (255,), outline=line, width=int(5 * s))
    for a in np.linspace(0.35, math.pi - 0.35, 6):
        d.line((cx, cy + r * 0.55, cx + r * 0.95 * math.cos(a), cy - r * 0.85 * math.sin(a)), fill=line,
               width=int(4 * s))
    d.rectangle((cx - r * 0.3, cy + r * 0.45, cx + r * 0.3, cy + r * 0.7), fill=colour + (255,), outline=line,
                width=int(4 * s))


def dunes(d, base, t=0.0):
    for k, (amp, col) in enumerate(((120, SAND), (90, SAND_DARK))):
        pts = [(x, base + k * 120 - amp * (0.5 + 0.5 * math.sin(x / 260 + k * 2))) for x in range(100, 2080, 40)]
        d.polygon(pts + [(2080, base + 700), (100, base + 700)], fill=col + (255,), outline=INK, width=5)


def waves(d, y, t, colour=(230, 240, 250), x0=100, x1=2060):
    for row in range(3):
        yy = y + 60 + row * 140
        pts = [(x, yy + 14 * math.sin(x / 70 + t * 3 + row)) for x in range(x0, x1, 20)]
        d.line(pts, fill=colour, width=5)


def fish(d, x, y, s=1.0, col=(240, 200, 90)):
    d.ellipse((x - 60 * s, y - 28 * s, x + 50 * s, y + 28 * s), fill=col + (255,), outline=INK, width=4)
    d.polygon([(x + 45 * s, y), (x + 95 * s, y - 32 * s), (x + 95 * s, y + 32 * s)], fill=col + (255,), outline=INK,
              width=4)
    d.ellipse((x - 40 * s, y - 8 * s, x - 26 * s, y + 6 * s), fill=INK)


def _card(make, y=2050):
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
        pts = cliff_profile()
        draw_cliff(d, pts)
        shell(d, 1250, 2100, 1.6)
        M.stroke(d, M.ring_path(1250, 2100, 230, 210, seed=3), (t - 0.8) / 0.5, 16)
        K.write(over, W, 950, "أصداف بحر!", 220, (t - 1.2) / 0.5)
        K.write(over, W + 800, 1250, "؟", 380, (t - span * 0.75) / 0.3)
        return K.finish(sheet(), over)
    return f


def _digits(n: int) -> str:
    return str(n).translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))


def s_height(span):
    def f(t):
        over, d = K.canvas()
        sea_y = 3000                                                  # sea level, far below the desert floor
        pts = cliff_profile(top=1250, foot=2250)
        draw_cliff(d, pts, foot=2250)
        d.rectangle((150, 2250, 2010, sea_y), fill=SAND_DARK + (255,))
        for x in range(150, 2010, 60):
            d.line((x, sea_y, x + 30, sea_y), fill=(40, 90, 160), width=8)
        K.write(over, 520, sea_y + 110, "مستوى البحر", 110, 1.0, (40, 90, 160))
        k = M.ease((t - 0.2) / (span * 0.45))
        x = 1650
        if k > 0:
            M.stroke(d, [(x, sea_y), (x, sea_y - (sea_y - 1270) * k)], 1.0, 14)
        K.write(over, x - 300, 900, "أكثر من", 120, 1.0 if k > 0 else 0, INK)
        K.write(over, x - 300, 1080, f"{_digits(int(1100 * k))} م", 200, 1.0 if k > 0 else 0, font="number")
        q = (t - span * 0.5) / 0.4
        if q > 0:                                                     # a taped card: the drive from Riyadh
            cw, ch = 1700, 600
            c = M.card(cw, ch, seed=63)
            cd = ImageDraw.Draw(c)
            ax, bx, yy = 40 + 1450, 40 + 300, 40 + 330
            M.pin(cd, ax, yy, 0, 1.2, INK)
            M.pin(cd, bx, yy, 0, 1.2)
            path = [(ax - 40, yy - 10), (ax - 400, yy - 120), (ax - 800, yy + 60), (bx + 60, yy - 30)]
            M.stroke(cd, M.wobble(path, 5, 5), min(1, q), 12)
            K.write(c, ax, yy + 160, "الرياض", 110, 1.0, INK)
            K.write(c, bx, yy + 160, "حافة العالم", 110, 1.0, INK)
            K.write(c, (ax + bx) / 2, yy - 210, "نحو ١٠٠ كيلو", 130, (q - 0.5) / 0.4, font="number")
            over.alpha_composite(c, (int(W - c.width / 2), 1450))
        return K.finish(sheet(), over)
    return f


def s_desert(span):
    def f(t):
        over, d = K.canvas()
        cx, cy = W + 600, 1100
        d.ellipse((cx - 120, cy - 120, cx + 120, cy + 120), fill=(250, 196, 70, 255), outline=INK, width=6)
        dunes(d, 2300, t)
        k = (t - span * 0.55) / 0.3
        if k > 0:
            for o in (-1, 1):
                L = 640 * min(1, k)
                M.stroke(d, M.wobble([(W - L, 2100 - L * o * 0.6), (W + L, 2100 + L * o * 0.6)], 2 + o, 4), 1, 28)
            K.write(over, W, 1350, "لا!", 320, (k - 0.6) / 0.4)
        return K.finish(sheet(), over)
    return f


def s_sea(span):
    def f(t):
        over, d = K.canvas()
        dunes(d, 2500, t)
        k = M.ease((t - 0.2) / (span * 0.55))
        level = 2900 - 1700 * k                                        # the sea rises over the desert
        wash(over, [(0, level), (W * 2, level), (W * 2, 3840), (0, 3840)], SEA + (200,))
        d = ImageDraw.Draw(over)
        if k > 0.02:
            waves(d, level, t)
            if k > 0.6:
                fish(d, 600 + 120 * math.sin(t), level + 700, 1.4)
                fish(d, 1500 - 100 * math.sin(t * 0.8), level + 1100, 1.1, (230, 120, 90))
                shell(d, 1100, 2700, 1.2)
        v = int(160 * M.ease(t / (span * 0.5)))
        K.write(over, W, 820, f"{arabic_amount(v)} مليون سنة", 190, 1.0 if t > 0.1 else 0, font="number")
        return K.finish(sheet(), over)
    return f


@lru_cache(maxsize=1)
def _peninsula():
    return K.region().view(M.Cam(48.5, 22.5, 28))


def s_map(span):
    cam = M.Cam(48.5, 22.5, 28)

    def f(t):
        over, d = K.canvas()
        k = M.ease((t - 0.2) / (span * 0.6))
        x_line = [cam.xy(43.6 + 0.8 * math.sin(lat * 0.9), lat, SS) for lat in np.linspace(48, -4, 40)]
        right = cam.xy(70, 12, SS)[0]
        poly = x_line + [(right, x_line[-1][1]), (right, x_line[0][1])]
        sweep = right - (right - min(p[0] for p in x_line)) * k        # the water spreads in from the east
        poly = [(max(x, sweep), y) for x, y in poly]
        wash(over, poly, SEA + (150,))
        d = ImageDraw.Draw(over)
        if k > 0.95:
            M.stroke(d, x_line, 1, 10, (60, 110, 170, 230))
        ex, ey = cam.xy(*EDGE, SS)
        M.pin(d, ex, ey, 0, 1.4)
        K.write(over, ex - 330, ey - 60, "حافة العالم", 120, (t - 0.4) / 0.4, INK)
        bx, by = cam.xy(50.5, 21.5, SS)
        K.write(over, bx, by, "بحر", 240, (t - span * 0.5) / 0.4, (30, 70, 140))
        return K.finish(_peninsula(), over)
    return f


def s_how(span):
    def f(t):
        over, d = K.canvas()
        pts = cliff_profile()
        draw_cliff(d, pts)
        K.write(over, W, 1050, "كيف؟", 300, (t - 0.1) / 0.3)
        return K.finish(sheet(), over)
    return f


def _layers(d, n_float, x0, x1, base, h, rock_k=0.0, shells=True):
    n = int(n_float)
    for i in range(n + 1):
        frac = 1.0 if i < n else n_float - n
        if frac <= 0:
            continue
        y1 = base - i * h
        y0 = y1 - h * frac
        mud = (150, 128, 100)
        rock = ROCKS[i % 5]
        col = tuple(int(mud[j] + (rock[j] - mud[j]) * rock_k) for j in range(3))
        d.rectangle((x0, y0, x1, y1), fill=col + (255,), outline=INK, width=4)
        if shells and frac > 0.6:
            rng = np.random.default_rng(i)
            for _ in range(3):
                shell(d, rng.uniform(x0 + 120, x1 - 120), (y0 + y1) / 2, 0.55, line=INK)


def s_layers(span):
    def f(t):
        over, d = K.canvas()
        level = 1150
        wash(over, [(0, level), (W * 2, level), (W * 2, 3000), (0, 3000)], SEA + (140,))
        d = ImageDraw.Draw(over)
        waves(d, level, t)
        rk = M.ease((t - span * 0.6) / 0.6)
        _layers(d, 7 * M.ease(t / (span * 0.6)), 250, 1910, 2850, 190, rk)
        K.write(over, W, 820, "صخر" if rk > 0.5 else "طين وأصداف", 200, 1.0, RED if rk > 0.5 else INK)
        return K.finish(sheet(), over)
    return f


def s_carve(span):
    def f(t):
        over, d = K.canvas()
        q1 = M.ease(t / (span * 0.3))                                 # the sea leaves
        q2 = M.ease((t - span * 0.3) / (span * 0.45))                 # floods carve the left side away
        level = 1150 + 1900 * q1
        if level < 2850:
            wash(over, [(0, level), (W * 2, level), (W * 2, 3000), (0, 3000)], SEA + (140,))
        d = ImageDraw.Draw(over)
        _layers(d, 7, 250, 1910, 2850, 190, 1.0, shells=False)
        top = 2850 - 7 * 190
        edge = 1910 - (1910 - 900) * q2
        cut = [(250, top - 5), (edge, top - 5), (edge - 60, top + 300), (edge - 160, top + 560),
               (edge - 240, top + 900), (edge - 500, 2855), (250, 2855)]
        if q2 > 0:
            d.polygon(cut, fill=(0, 0, 0, 0))
            d.line(cut[1:6], fill=INK, width=9, joint="curve")
            d.rectangle((150, 2850, 2010, 3050), fill=SAND + (255,))
            d.line((150, 2850, 2010, 2850), fill=INK, width=6)
            rng = np.random.default_rng(2)
            for i in range(30):                                       # floods running down
                p = (t * 1.2 + i / 30) % 1
                x = edge - 60 - 400 * p + rng.uniform(-30, 30)
                y = top + 200 + 1300 * p
                d.ellipse((x - 10, y - 10, x + 10, y + 10), fill=SEA + (int(230 * (1 - p)),))
        if q2 > 0.9:
            xa = 1500
            M.stroke(d, [(xa, 2840), (xa, top + 10)], (t - span * 0.78) / 0.3, 14)
            K.write(over, xa, top - 200, "نحو ٣٠٠ م", 190, (t - span * 0.8) / 0.3, font="number")
        return K.finish(sheet(), over)
    return f


def s_tower(span):
    def f(t):
        over, d = K.canvas()
        foot = 3000
        pts = [(2010, 1050), (1300, 1050), (1240, 1200), (1200, 1700), (1100, 2200), (980, 2800), (900, foot)]
        draw_cliff(d, pts, foot=foot)
        k = M.ease((t - 0.2) / (span * 0.6))
        x0, x1 = 300, 660
        floors = int(80 * k)
        fh = (foot - 1050) / 80
        for i in range(floors):                                        # an 80-floor tower, floor by floor
            y1 = foot - i * fh
            d.rectangle((x0, y1 - fh, x1, y1), fill=(208, 220, 232, 255), outline=INK, width=2)
        if floors:
            d.rectangle((x0, foot - floors * fh, x1, foot), outline=INK, width=7)
        K.count(over, 480, 850, floors, 220)
        K.write(over, 480, 1060, "دور", 150, 1.0 if floors else 0, INK)
        return K.finish(sheet(), over)
    return f


def s_end(span):
    def f(t):
        over, d = K.canvas()
        rng = np.random.default_rng(5)
        for _ in range(90):
            x, y = rng.uniform(0, W * 2), rng.uniform(620, 1900)
            r = rng.uniform(2, 6)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(240, 232, 200, int(140 + 100 * math.sin(t * 2 + x))))
        draw_cliff(d, cliff_profile(top=2050, foot=2950), foot=2950, night=True)
        shell(d, 1700, 1960, 1.0, colour=(250, 222, 150), line=(120, 90, 40))
        K.write(over, W, 950, "سبحان الله", 260, (t - 0.3) / 0.6, GOLD)
        return K.finish(sheet(True), over)
    return f


MAKERS = [s_hook, s_height, s_desert, s_sea, s_map, s_how, s_layers, s_carve, s_tower, s_end]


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
