"""Empty Quarter Short in the paper-and-marker look: the Saudi map with the desert hatched by hand,
a walk across it day by day, the dunes beside a tower, oil at Shaybah, and the old lakes.

    python scripts/paper_desert.py narration.m4a out.mp4
    python scripts/paper_desert.py - out.mp4             (no voice, 3.2 s a line)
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

TOPIC = "empty quarter"
W, H, SS = M.W, M.H, M.SS
RED, INK, GOLD = M.RED, M.INK, M.GOLD
SAND = (226, 170, 96)
BLUE = (60, 130, 200)
CAM = M.Cam(50.2, 20.4, 13.5)
SAUDI = M.Cam(45.5, 23.5, 21.0)
SHAYBAH = (53.95, 22.51)
# A hand-drawn outline of the Rub' al Khali (about 44.5-56.5 E, 16.5-23 N): illustrative, not surveyed.
DESERT = [(44.6, 18.3), (45.3, 19.6), (46.6, 20.6), (47.6, 21.6), (48.6, 22.6), (49.6, 23.0), (50.8, 23.1),
          (52.2, 23.2), (53.6, 23.0), (54.8, 22.6), (55.6, 22.0), (56.0, 21.2), (55.8, 20.2), (55.1, 19.3),
          (53.9, 18.7), (52.6, 18.2), (51.2, 17.6), (49.6, 17.2), (48.2, 17.0), (46.8, 17.1), (45.6, 17.5),
          (44.9, 17.9)]
WALK = [(45.2, 18.6), (47.0, 19.2), (48.8, 19.6), (50.6, 20.0), (52.4, 20.5), (54.2, 21.0), (55.6, 21.3)]


@lru_cache(maxsize=1)
def dim_region() -> Image.Image:
    v = K.region().view(CAM)
    return Image.blend(v, Image.new("RGB", v.size, M.PAPER), 0.55)


def card_shot(make, y=2060):
    def f(t):
        over, _ = K.canvas()
        c = make(t)
        over.alpha_composite(c, (int(W - c.width / 2), int(y - c.height / 2)))
        return K.finish(dim_region(), over)
    return f


def desert(over, d, cam, k=1.0, night=False):
    """Sand wash and marker hatching inside the outline, then the outline itself."""
    pts = [cam.xy(lon, lat, SS) for lon, lat in DESERT]
    layer = Image.new("RGBA", over.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.polygon(pts, fill=(GOLD + (60,)) if night else (SAND + (120,)))
    xs = [p[0] for p in pts]
    x0, x1 = min(xs), max(xs)
    for i, x in enumerate(np.arange(x0 - 1200, x1, 46)):
        if (x - x0 + 1200) / (x1 - x0 + 1200) > k:
            break
        ld.line((x, max(p[1] for p in pts), x + 900, min(p[1] for p in pts)), fill=(196, 120, 50, 170), width=5)
    mask = Image.new("L", over.size, 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    layer.putalpha(Image.fromarray(np.minimum(np.array(layer.getchannel("A")), np.array(mask))))
    over.alpha_composite(layer)
    M.stroke(d, M.wobble(pts + pts[:1], 6, 4), k, 12, (GOLD + (255,)) if night else (176, 90, 30, 255))


def walk_path(d, cam, k, colour=RED + (240,)):
    pts = [cam.xy(lon, lat, SS) for lon, lat in WALK]
    dense = []
    for i in range(len(pts) - 1):
        for u in np.linspace(0, 1, 12, endpoint=False):
            dense.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u))
    dense.append(pts[-1])
    n = int(len(dense) * min(1.0, k))
    for i in range(0, max(0, n - 1), 2):                   # dashed, like a route drawn on a map
        d.line((dense[i], dense[i + 1]), fill=colour, width=12)
    return dense


def walker(d, x, y, s=1.0, step=0.0):
    """A little hiker with a stick, sketched in ink."""
    sw = math.sin(step) * 18 * s
    d.ellipse((x - 22 * s, y - 150 * s, x + 22 * s, y - 106 * s), fill=(250, 246, 236, 255), outline=INK, width=6)
    d.line((x, y - 106 * s, x, y - 40 * s), fill=INK, width=int(8 * s))
    d.line((x, y - 40 * s, x - 20 * s + sw, y), fill=INK, width=int(8 * s))
    d.line((x, y - 40 * s, x + 20 * s - sw, y), fill=INK, width=int(8 * s))
    d.line((x, y - 90 * s, x + 34 * s, y - 60 * s), fill=INK, width=int(7 * s))
    d.line((x + 34 * s, y - 120 * s, x + 40 * s, y), fill=(140, 90, 40), width=int(6 * s))
    d.rectangle((x - 34 * s, y - 104 * s, x - 6 * s, y - 60 * s), fill=(200, 60, 50, 255), outline=INK, width=4)


def tent(d, x, y, s=1.0):
    d.polygon([(x - 26 * s, y), (x, y - 34 * s), (x + 26 * s, y)], fill=(250, 240, 220, 255), outline=INK)
    d.line((x, y - 34 * s, x, y), fill=INK, width=3)


def dune(d, x0, x1, base, h, k=1.0):
    pts = [(x0 + (x1 - x0) * u, base - h * math.sin(math.pi * u) ** 1.4 * (1 + 0.12 * math.sin(u * 9)))
           for u in np.linspace(0, 1, 60)]
    d.polygon(pts + [(x1, base), (x0, base)], fill=(232, 178, 104, 255))
    crest = pts[25:]
    d.polygon(crest + [(crest[-1][0], base), (crest[0][0], base)], fill=(210, 150, 80, 255))
    M.stroke(d, M.wobble(pts, 2, 2), k, 9, INK + (255,))


def building(d, cx, base, h, floors_drawn, w=160):
    d.rectangle((cx - w / 2, base - h, cx + w / 2, base), fill=(214, 220, 228, 255), outline=INK, width=6)
    for i in range(1, floors_drawn):
        y = base - h * i / floors_drawn
        d.line((cx - w / 2, y, cx + w / 2, y), fill=(120, 130, 146), width=2)


def hexagon_france(d, cx, cy, area_scale, colour=(80, 110, 190)):
    r = 300 * math.sqrt(area_scale)
    pts = [(cx + r * math.cos(math.pi / 6 + k * math.pi / 3) * (1 + 0.08 * math.sin(k * 2.3)),
            cy + r * math.sin(math.pi / 6 + k * math.pi / 3) * (1 + 0.08 * math.cos(k * 1.7))) for k in range(6)]
    d.polygon(pts, fill=(200, 210, 236, 255))
    M.stroke(d, M.wobble(pts + pts[:1], 4, 3), 1, 10, colour + (255,))


def derrick(d, x, base, s=1.0):
    d.polygon([(x - 110 * s, base), (x, base - 420 * s), (x + 110 * s, base)], outline=INK, width=int(8 * s))
    for k in range(1, 6):
        y = base - 420 * s * k / 6
        half = 110 * s * (1 - k / 6)
        d.line((x - half, y, x + half, y), fill=INK, width=int(5 * s))
    d.rectangle((x - 30 * s, base - 440 * s, x + 30 * s, base - 410 * s), fill=INK)


def hippo(d, x, y, s=1.0):
    d.ellipse((x - 150 * s, y - 80 * s, x + 110 * s, y + 60 * s), fill=(150, 140, 150, 255), outline=INK, width=6)
    d.ellipse((x + 70 * s, y - 70 * s, x + 200 * s, y + 30 * s), fill=(150, 140, 150, 255), outline=INK, width=6)
    d.ellipse((x + 120 * s, y - 60 * s, x + 136 * s, y - 44 * s), fill=INK)
    for lx in (-100, -30, 40):
        d.rectangle((x + lx * s, y + 40 * s, x + (lx + 34) * s, y + 100 * s), fill=(150, 140, 150, 255),
                    outline=INK, width=5)


# ------------------------------------------------------------------ shots ------------------
def s_hook(span):
    def f(t):
        cam = M.lerp_cam(SAUDI, CAM, M.ease(t / 1.6))
        over, d = K.canvas()
        desert(over, d, cam, k=min(1.0, (t - 0.3) / 1.2))
        if t > 1.6:
            dense = walk_path(d, CAM, (t - 1.6) / 1.4)
            x, y = dense[0]
            walker(d, x, y - 10, 1.4, t * 6)
            K.write(over, W, 2900, "كم يوم؟", 260, (t - 2.4) / 0.5)
        return K.finish(K.region().view(cam), over)
    return f


def s_biggest(span):
    def make(t):
        cw, ch = K.CW, 1700
        im = M.card(cw, ch, seed=61)
        d = ImageDraw.Draw(im)
        blob = [(40 + 1400 + (lon - 50.3) * 90, 40 + 650 - (lat - 20.2) * 110) for lon, lat in DESERT]
        d.polygon(blob, fill=(240, 204, 150, 255))
        M.stroke(d, M.wobble(blob + blob[:1], 6, 3), (t - 0.1) / 0.6, 10, (176, 90, 30, 255))
        K.write(im, 40 + 1400, 40 + 1150, "الربع الخالي", 120, (t - 0.5) / 0.4, (176, 90, 30))
        if t > span * 0.4:
            hexagon_france(d, 40 + 480, 40 + 650, 0.85)    # France (about 551 thousand km2) beside 650 thousand
            K.write(im, 40 + 480, 40 + 1150, "فرنسا", 120, (t - span * 0.4) / 0.4, (80, 110, 190))
        if t > span * 0.65:
            K.write(im, 40 + cw / 2, 40 + 1450, "أكبر!", 200, (t - span * 0.65) / 0.3)
        return im
    return card_shot(make)


def s_not_flat(span):
    def make(t):
        cw, ch = K.CW, 1500
        im = M.card(cw, ch, seed=63)
        d = ImageDraw.Draw(im)
        base = 40 + 1000
        if t < span * 0.45:
            M.stroke(d, [(40 + 150, base), (40 + cw - 150, base)], t / 0.5, 12, INK + (255,))
            k = M.ease((t - 0.6) / 0.3)
            if k > 0:
                for o in (-1, 1):
                    L = 300 * k
                    M.stroke(d, [(40 + cw / 2 - L, base - 60 - L * o * 0.6), (40 + cw / 2 + L, base - 60 + L * o * 0.6)],
                             1, 24)
        else:
            q = M.ease((t - span * 0.45) / 0.6)
            for i, (a, b, h) in enumerate(((150, 900, 420), (700, 1500, 640), (1300, 1950, 380))):
                dune(d, 40 + a, 40 + b, base, h * q)
            K.write(im, 40 + cw / 2, 40 + 1300, "لا!", 230, (t - span * 0.45 - 0.2) / 0.3)
        return im
    return card_shot(make)


def s_dunes(span):
    def make(t):
        cw, ch = K.CW, 1800
        im = M.card(cw, ch, seed=65)
        d = ImageDraw.Draw(im)
        base, hpx = 40 + 1500, 1150
        k = M.ease(t / (span * 0.6))
        dune(d, 40 + 80, 40 + 1300, base, hpx * k)
        floors = int(83 * k)
        building(d, 40 + 1620, base, hpx * k, max(1, floors))
        if k >= 1:
            x = 40 + 1830
            d.line((x, base, x, base - hpx), fill=RED, width=8)
            for yy in (base, base - hpx):
                d.line((x - 30, yy, x + 30, yy), fill=RED, width=8)
        K.write(im, 40 + 700, 40 + 230, "٢٥٠ متر", 150, (t - span * 0.6) / 0.4)
        K.count(im, 40 + 1720, 40 + 1690, floors, 150)
        K.write(im, 40 + 1440, 40 + 1700, "دور", 110, 1.0 if floors else 0, INK)
        return im
    return card_shot(make, y=2000)


def s_length(span):
    def f(t):
        over, d = K.canvas()
        desert(over, d, CAM)
        dense = walk_path(d, CAM, t / (span * 0.8))
        n = int(len(dense) * min(1.0, t / (span * 0.8)))
        x, y = dense[max(0, n - 1)]
        walker(d, x, y - 10, 1.4, t * 8)
        K.count(over, W, 2850, int(1000 * min(1.0, t / (span * 0.8))), 300)
        K.write(over, W, 3130, "كيلو", 120, 1.0 if t > 0.1 else 0)
        K.write(over, W, 3330, "٤٠ كيلو كل يوم", 110, (t - span * 0.5) / 0.4, INK)
        return K.finish(K.region().view(CAM), over)
    return f


def s_days(span):
    def f(t):
        over, d = K.canvas()
        desert(over, d, CAM)
        dense = walk_path(d, CAM, 1.0)
        days = int(25 * M.ease(t / (span * 0.8)))
        for i in range(days):                               # a tent for every night
            p = dense[int((i + 1) / 25 * (len(dense) - 1))]
            tent(d, p[0], p[1] - 24, 1.2)
        K.count(over, W, 2850, days, 320)
        K.write(over, W, 3150, "يوم", 130, 1.0 if days else 0)
        K.write(over, W, 3360, "ولا مدينة!", 120, (t - span * 0.7) / 0.4, INK)
        return K.finish(K.region().view(CAM), over)
    return f


def s_under(span):
    def make(t):
        cw, ch = K.CW, 1750
        im = M.card(cw, ch, seed=67)
        d = ImageDraw.Draw(im)
        top = 40 + 520
        dune(d, 40 + 100, 40 + cw - 100, top, 300)
        layers = [(214, 170, 110), (190, 150, 100), (160, 126, 90), (120, 96, 76)]
        for i, col in enumerate(layers):
            d.rectangle((40 + 100, top + i * 280, 40 + cw - 100, top + (i + 1) * 280), fill=col + (255,),
                        outline=INK, width=4)
        for i in range(2):
            k = (t - 0.5 - i * 0.4) / 0.3
            if k > 0:
                x = 40 + cw - 600 - i * 800
                d.rectangle((x - 170, top + 420, x + 170, top + 800), fill=(250, 240, 220, 255), outline=INK, width=8)
                K.write(im, x, top + 610, arabic_amount(i + 1), 200, min(1, k), INK, font="number")
        if t > span * 0.6:
            K.write(im, 40 + cw / 2, top + 1050, "الثاني أغرب", 130, (t - span * 0.6) / 0.4)
        return im
    return card_shot(make)


def s_oil(span):
    def f(t):
        over, d = K.canvas()
        desert(over, d, CAM)
        x, y = CAM.xy(*SHAYBAH, SS)
        M.pin(d, x, y, t / 0.35, s=1.8, colour=(30, 30, 30))
        K.write(over, x - 200, y + 160, "شيبة", 130, (t - 0.4) / 0.4)
        if t > 0.8:
            derrick(d, W - 300, 3200, 1.6 * M.ease((t - 0.8) / 0.5) + 0.01)
            K.write(over, W + 400, 3000, "بترول!", 200, (t - 1.2) / 0.4)
        return K.finish(K.region().view(CAM), over)
    return f


def s_lakes(span):
    def make(t):
        cw, ch = K.CW, 1750
        im = M.card(cw, ch, seed=69)
        d = ImageDraw.Draw(im)
        base = 40 + 1200
        q = M.ease((t - 0.3) / (span * 0.5))
        dune(d, 40 + 100, 40 + 900, base, 400 * (1 - q))
        dune(d, 40 + 1100, 40 + cw - 100, base, 300 * (1 - q))
        if q > 0:
            lake = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(lake).ellipse((40 + 200, base - 220 * q, 40 + cw - 200, base + 200 * q),
                                         fill=BLUE + (int(200 * q),), outline=INK + (int(255 * q),), width=8)
            im.alpha_composite(lake)
            for i in range(14):                             # reeds round the shore
                x = 40 + 230 + i * 120
                if i % 3:
                    d.line((x, base - 140 * q, x + 18, base - 300 * q), fill=(60, 140, 70), width=8)
            if q > 0.7:
                hippo(d, 40 + 1300, base - 60, 1.6)
        K.write(im, 40 + cw / 2, 40 + 280, "قبل آلاف السنين", 120, (t - span * 0.5) / 0.4, INK)
        return im
    return card_shot(make)


def s_close(span, end=False):
    def f(t):
        over, d = K.canvas()
        if end:
            cam = CAM
            desert(over, d, cam)
            dense = walk_path(d, cam, 0.15)
            walker(d, dense[0][0], dense[0][1] - 10, 1.4, t * 6)
            K.write(over, W, 2900, "؟", 420, (t - 0.5) / 0.4)
            return K.finish(K.region().view(cam), over)
        cam = M.lerp_cam(CAM, M.Cam(50.0, 20.6, 15.0), M.ease(t / span))
        desert(over, d, cam, night=True)
        rng = np.random.default_rng(3)
        for _ in range(70):
            x, y = rng.uniform(0, W * 2), rng.uniform(500, 3700)
            r = rng.uniform(2, 5)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(240, 232, 200, 200))
        K.write(over, W, 2900, "سبحان الله", 240, (t - 0.3) / 0.6, GOLD)
        night = Image.blend(K.region().view(cam), Image.new("RGB", (W, H), M.NIGHT), 0.82)
        return K.finish(night, over)
    return f


MAKERS = [s_hook, s_biggest, s_not_flat, s_dunes, s_length, s_days, s_under, s_oil, s_lakes,
          s_close, lambda sp: s_close(sp, end=True)]


def build(spans, headers):
    return [M.Shot(sp, MAKERS[i](sp), *headers[i], fade_in=i > 0) for i, sp in enumerate(spans)]


def main() -> None:
    audio, out = sys.argv[1], sys.argv[2]
    entry = next(e for e in json.loads((ROOT / "data" / "requests.json").read_text()) if e["topic"] == TOPIC)
    headers = entry["headers"] + ([entry["question_header"]] if entry.get("question_header") else [])
    if audio == "-":
        spans, audio_path = [3.2] * len(headers), None
    else:
        from shorts import pixel as P
        audio_path = Path(audio)
        spans = P.spans_for(entry, audio_path)
    M.render(build(spans, headers), Path(out), audio_path)


if __name__ == "__main__":
    main()
