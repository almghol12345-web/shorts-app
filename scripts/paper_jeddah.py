"""Jeddah Tower Short in the paper-and-marker look: ink sketches of the tower on paper, the
foundations in cross-section, the wind, and a height comparison. One shot per narration line.

    python scripts/paper_jeddah.py narration.m4a out.mp4
    python scripts/paper_jeddah.py - out.mp4            (no voice, 3.2 s a line)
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

import map_riyadh as K  # noqa: E402  (shared paper helpers)
from shorts import paper as M  # noqa: E402
from shorts.cards import arabic_amount  # noqa: E402

TOPIC = "jeddah tower"
W, H, SS = M.W, M.H, M.SS
RED, INK, GOLD = M.RED, M.INK, M.GOLD
BLUE = (40, 110, 200)
GREEN = (30, 130, 70)
JEDDAH = (39.17, 21.54)
GLASS = [(150, 172, 194), (178, 198, 214), (208, 222, 234)]


@lru_cache(maxsize=2)
def sheet(night: bool = False) -> Image.Image:
    return M.paper(W, H, M.NIGHT if night else M.PAPER, seed=31 if night else 30, grain=0.7 if night else 1.0)


# ------------------------------------------------------------------ the tower --------------
def _parts(cx, gy, h, w):
    left = [(cx - w / 2, gy), (cx - w * 0.04, gy), (cx - w * 0.04, gy - 0.75 * h), (cx - w * 0.15, gy - 0.75 * h)]
    right = [(cx + w * 0.04, gy), (cx + w / 2, gy), (cx + w * 0.13, gy - 0.88 * h), (cx + w * 0.04, gy - 0.88 * h)]
    centre = [(cx - w * 0.13, gy), (cx + w * 0.13, gy), (cx + w * 0.05, gy - 0.955 * h), (cx, gy - h),
              (cx - w * 0.05, gy - 0.955 * h)]
    return left, right, centre


@lru_cache(maxsize=96)
def tower(h: int, w: int, built: float = 1.0, reveal: float = 1.0, night: bool = False) -> Image.Image:
    """The tower in elevation (front view), three wings that stop at different heights.
    built < 1: the finished part is glass, the rest a light planned outline.
    reveal < 1: only the part from the ground up to that fraction is drawn (it is being sketched)."""
    pad = 30
    im = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    cx, gy = w / 2 + pad, h + pad
    parts = _parts(cx, gy, h, w)
    line = GOLD if night else INK
    full = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(full)
    for poly, col in zip(parts, (GLASS[0], GLASS[1], GLASS[2])):
        d.polygon(poly, fill=(28, 34, 62, 255) if night else col + (255,))
    mask = full.getchannel("A")
    fl = Image.new("RGBA", im.size, (0, 0, 0, 0))
    fd = ImageDraw.Draw(fl)
    step = max(6, h / 110)
    y = gy - step
    while y > gy - h:
        fd.line((0, y, im.width, y), fill=(GOLD + (90,)) if night else (110, 130, 150, 120), width=2)
        y -= step
    fl.putalpha(Image.fromarray(np.minimum(np.array(fl.getchannel("A")), np.array(mask))))
    full.alpha_composite(fl)
    for poly in parts:
        d.line(poly + poly[:1], fill=line, width=6, joint="curve")
    cut = gy - h * min(built, reveal)
    a = np.array(full)
    a[: max(0, int(cut)), :, 3] = 0
    if built < 1 and reveal >= 1:                           # the planned part: a light outline
        plan = Image.new("RGBA", im.size, (0, 0, 0, 0))
        pd = ImageDraw.Draw(plan)
        for poly in parts:
            pts = poly + poly[:1]
            for i in range(len(pts) - 1):
                (x0, y0), (x1, y1) = pts[i], pts[i + 1]
                n = max(1, int(math.dist(pts[i], pts[i + 1]) / 26))
                for k in range(0, n, 2):
                    pd.line((x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n,
                             x0 + (x1 - x0) * (k + 1) / n, y0 + (y1 - y0) * (k + 1) / n),
                            fill=(130, 120, 110, 200), width=4)
        pa = np.array(plan)
        pa[int(cut):, :, 3] = 0
        im.alpha_composite(Image.fromarray(pa))
    im.alpha_composite(Image.fromarray(a))
    return im


def put_tower(over, cx, gy, h, w, **kw):
    t = tower(int(h), int(w), **kw)
    over.alpha_composite(t, (int(cx - t.width / 2), int(gy - t.height + 30)))


def dimension(d, x, y_top, y_bot, k=1.0, colour=RED):
    """An architect's height line with end ticks, drawn bottom up."""
    yt = y_bot - (y_bot - y_top) * M.ease(k)
    if k <= 0:
        return
    M.stroke(d, [(x, y_bot), (x, yt)], 1, 8, colour + (240,))
    for yy in (y_bot, yt):
        d.line((x - 30, yy, x + 30, yy), fill=colour, width=8)


def crane(d, x, y, s=1.0):
    d.line((x, y, x, y - 260 * s), fill=(220, 160, 40), width=int(10 * s))
    d.line((x - 120 * s, y - 250 * s, x + 260 * s, y - 250 * s), fill=(220, 160, 40), width=int(10 * s))
    for k in range(0, 9):
        xx = x - 120 * s + k * 42 * s
        d.line((xx, y - 250 * s, xx + 21 * s, y - 232 * s), fill=(180, 120, 30), width=3)
    d.line((x + 200 * s, y - 250 * s, x + 200 * s, y - 120 * s), fill=INK, width=4)
    d.rectangle((x + 186 * s, y - 120 * s, x + 214 * s, y - 100 * s), fill=INK)


# ------------------------------------------------------------------ other sketches ---------
def kingdom_centre(d, cx, gy, h, night=False):
    """Generic outline of a Riyadh tower with an arch opening near the top (302 m)."""
    w = h * 0.32
    line = GOLD if night else INK
    fill = (28, 34, 62, 255) if night else (214, 206, 190, 255)
    body = [(cx - w / 2, gy), (cx + w / 2, gy), (cx + w * 0.3, gy - h), (cx - w * 0.3, gy - h)]
    d.polygon(body, fill=fill, outline=line, width=5)
    d.ellipse((cx - w * 0.26, gy - h * 1.05, cx + w * 0.26, gy - h * 0.62), fill=(0, 0, 0, 0))
    d.arc((cx - w * 0.26, gy - h * 1.05, cx + w * 0.26, gy - h * 0.62), 0, 180, fill=line, width=5)
    d.line((cx - w * 0.22, gy - h * 0.92, cx + w * 0.22, gy - h * 0.92), fill=line, width=5)


def khalifa(d, cx, gy, h, night=False):
    """Generic stepped spire (828 m)."""
    line = GOLD if night else INK
    fill = (28, 34, 62, 255) if night else (196, 206, 214, 255)
    steps = 8
    for i in range(steps):
        bw = h * 0.16 * (1 - i / steps * 0.85)
        y0 = gy - h * 0.7 * i / steps
        y1 = gy - h * 0.7 * (i + 1) / steps
        d.rectangle((cx - bw / 2, y1, cx + bw / 2, y0), fill=fill, outline=line, width=4)
    d.polygon([(cx - h * 0.012, gy - h * 0.7), (cx + h * 0.012, gy - h * 0.7), (cx, gy - h)], fill=line)


def three_wing(d, cx, cy, r, colour, width=8, fill=None):
    """Plan view of the tower: three rounded wings at 120 degrees."""
    for k in range(3):
        a = -math.pi / 2 + k * 2 * math.pi / 3
        pts = []
        for u in np.linspace(-1, 1, 24):
            side = r * 0.36 * math.sqrt(max(0.0, 1 - u * u))
            along = r * (0.5 + 0.5 * u)
            pts.append((along, side))
        for u in np.linspace(1, -1, 24):
            side = -r * 0.36 * math.sqrt(max(0.0, 1 - u * u))
            along = r * (0.5 + 0.5 * u)
            pts.append((along, side))
        rot = [(cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)) for x, y in pts]
        if fill:
            d.polygon(rot, fill=fill)
        d.line(rot + rot[:1], fill=colour, width=width, joint="curve")


def swirl(d, x, y, r, k, colour=BLUE + (230,), seed=0, turns=1.6):
    pts = []
    for i in range(50):
        u = i / 49
        a = seed + turns * 2 * math.pi * u
        pts.append((x + r * u * math.cos(a), y + r * u * math.sin(a)))
    M.stroke(d, pts, k, 9, colour)


def wind(d, y, x0, x1, k, seed=0, colour=BLUE + (230,)):
    pts = [(x0 + (x1 - x0) * u, y + 18 * math.sin(u * 7 + seed)) for u in np.linspace(0, 1, 30)]
    M.stroke(d, pts, k, 10, colour)
    if k >= 1:
        xe, ye = pts[-1]
        d.line((xe, ye, xe - 40, ye - 26), fill=colour, width=10)
        d.line((xe, ye, xe - 40, ye + 26), fill=colour, width=10)


# ------------------------------------------------------------------ shots ------------------
GY = 3560          # ground line on the 2x canvas for full-height drawings
TH = 2860          # the tower's full drawn height (about 2.84 px a metre)
TW = 300


def s_hook(span):
    a, b = M.Cam(45.0, 23.6, 22.0), M.Cam(39.9, 21.9, 7.0)

    def f(t):
        over, d = K.canvas()
        if t < 2.2:
            cam = M.lerp_cam(a, b, M.ease(t / 1.8))
            x, y = cam.xy(*JEDDAH, SS)
            M.pin(d, x, y, (t - 0.3) / 0.35, s=1.8)
            K.write(over, x + 240, y - 80, "جدة", 130, (t - 0.7) / 0.4)
            base = K.region().view(cam)
            if t > 1.8:
                q = M.ease((t - 1.8) / 0.4)
                mask = Image.new("L", (W, H), 0)
                rr = 40 + q * 2300
                ImageDraw.Draw(mask).ellipse((x / SS - rr, y / SS - rr, x / SS + rr, y / SS + rr), fill=255)
                base = Image.composite(sheet(), base, mask)
            return K.finish(base, over)
        k = M.ease((t - 2.2) / 2.0)
        put_tower(over, W, GY, TH, TW, reveal=max(0.01, k))
        dimension(d, W + 420, GY - TH, GY, (t - 3.6) / 0.8)
        if t > 4.4:
            K.write(over, W + 720, 1900, "أكثر من كيلو", 105, (t - 4.4) / 0.5)
        K.write(over, W - 560, 1700, "؟", 600, (t - span + 1.1) / 0.4)
        d.line((200, GY, W * 2 - 200, GY), fill=INK, width=6)
        return K.finish(sheet(), over)
    return f


def s_progress(span):
    def f(t):
        over, d = K.canvas()
        q = 100 + 21 * M.ease(t / (span * 0.7))
        built = q / 210 * 0.98 + 0.02                       # drawn share; the real total is over 160 storeys
        put_tower(over, W - 250, GY, TH, TW, built=round(built, 3))
        cut = GY - TH * built
        crane(d, W - 250, cut + 10, 1.3)
        d.line((200, GY, W * 2 - 200, GY), fill=INK, width=6)
        K.count(over, W + 520, 1500, int(q), 300)
        K.write(over, W + 520, 1780, "دور", 140, 1.0, INK)
        for i in range(7):                                  # about one storey a week
            x = W + 190 + i * 100
            k = (t - 0.6 - i * 0.18) / 0.15
            d.rectangle((x - 40, 2200, x + 40, 2280), outline=INK, width=5)
            if k > 0:
                M.stroke(d, [(x - 28, 2213), (x + 28, 2267)], k, 9)
        K.write(over, W + 500, 2420, "أسبوع", 130, (t - 1.9) / 0.4)
        return K.finish(sheet(), over)
    return f


def _beam(d, x, y, s):
    d.rectangle((x - 200 * s, y - 120 * s, x + 200 * s, y - 90 * s), fill=(130, 136, 150), outline=INK, width=5)
    d.rectangle((x - 22 * s, y - 90 * s, x + 22 * s, y + 90 * s), fill=(150, 156, 170), outline=INK, width=5)
    d.rectangle((x - 200 * s, y + 90 * s, x + 200 * s, y + 120 * s), fill=(130, 136, 150), outline=INK, width=5)


def _bag(d, x, y, s):
    d.rounded_rectangle((x - 150 * s, y - 190 * s, x + 150 * s, y + 190 * s), 40 * s, fill=(206, 196, 170),
                        outline=INK, width=6)
    d.line((x - 150 * s, y - 120 * s, x + 150 * s, y - 120 * s), fill=INK, width=4)
    M.text(d, (x, y + 20 * s), "إسمنت", M.caption_font(int(70 * s)), INK)


def s_not_steel(span):
    def f(t):
        over, d = K.canvas()
        _beam(d, W + 380, 1900, 1.6)
        _bag(d, W - 380, 1900, 1.6)
        k = M.ease((t - span * 0.45) / 0.35)
        if k > 0:
            for o in (-1, 1):
                L = 640 * k
                M.stroke(d, M.wobble([(W - L, 1900 - L * o * 0.75), (W + L, 1900 + L * o * 0.75)], 3 + o, 4), 1, 28)
            K.write(over, W, 2950, "لا!", 320, (t - span * 0.45 - 0.35) / 0.3)
        return K.finish(sheet(), over)
    return f


GROUND = 1250      # ground line in the cross-section shots (2x canvas)
DEPTH = 2300       # 105 m drawn as 2300 px: about 21.9 px a metre, 3 m a storey = 66 px


def _section(d, over, off):
    """Ground cross-section: sky above, hatched earth below, the tower's foot on the ground."""
    g = GROUND + off
    earth = Image.new("RGBA", over.size, (0, 0, 0, 0))
    ed = ImageDraw.Draw(earth)
    ed.rectangle((0, g, over.width, over.height), fill=(196, 168, 128, 150))
    for x in range(-over.height, over.width, 60):
        ed.line((x, g, x + over.height, g + over.height), fill=(150, 120, 86, 120), width=3)
    over.alpha_composite(earth)
    d.line((0, g, over.width, g), fill=INK, width=8)
    put_tower(over, W, g, 3400, 1200, built=1.0)


def s_underground(span):
    def f(t):
        over, d = K.canvas()
        off = 1700 * (1 - M.ease(t / (span * 0.8)))
        _section(d, over, off)
        if t > span * 0.6:
            pts = [(W + 650, GROUND + off - 260), (W + 650, GROUND + off + 420)]
            M.stroke(d, M.wobble(pts, 2, 3), (t - span * 0.6) / 0.4, 16)
            d.polygon([(W + 610, GROUND + off + 400), (W + 690, GROUND + off + 400), (W + 650, GROUND + off + 470)],
                      fill=RED)
        return K.finish(sheet(), over)
    return f


def _piles(d, k, n=21):
    x0, x1 = W - 560, W + 560
    for i in range(n):
        x = x0 + (x1 - x0) * i / (n - 1)
        depth = DEPTH * M.ease((k - i * 0.02) / 0.6)
        if depth > 0:
            d.rectangle((x - 14, GROUND, x + 14, GROUND + depth), fill=(150, 150, 158), outline=INK, width=3)


def s_piles(span):
    def f(t):
        over, d = K.canvas()
        _section(d, over, 0)
        k = t / (span * 0.75)
        _piles(d, k)
        dimension(d, W + 760, GROUND, GROUND + DEPTH, k)
        if k >= 1:
            K.write(over, W + 700, GROUND + DEPTH + 110, "أطولها ١٠٥ متر", 125, (t - span * 0.75) / 0.4)
        K.count(over, W - 760, GROUND + 1100, int(270 * min(1, M.ease(k))), 240)
        K.write(over, W - 760, GROUND + 1340, "عمود", 110, 1.0 if k > 0.1 else 0, INK)
        return K.finish(sheet(), over)
    return f


def s_buried(span):
    def f(t):
        over, d = K.canvas()
        _section(d, over, 0)
        _piles(d, 9.0)
        floors = int(35 * M.ease(t / (span * 0.75)))
        bx0, bx1 = W - 920, W - 640                         # a 35-storey block, upside down in the ground
        for i in range(floors):
            y0 = GROUND + i * DEPTH / 35
            d.rectangle((bx0, y0, bx1, y0 + DEPTH / 35), fill=(236, 226, 204, 255), outline=INK, width=3)
            for wx in range(bx0 + 22, bx1 - 20, 46):
                d.rectangle((wx, y0 + 18, wx + 22, y0 + 44), fill=(120, 160, 200))
        K.count(over, W - 780, GROUND - 300, floors, 200)
        K.write(over, W - 780, GROUND - 110, "دور", 100, 1.0 if floors else 0, INK)
        return K.finish(sheet(), over)
    return f


def s_wind_q(span):
    def f(t):
        over, d = K.canvas()
        put_tower(over, W + 200, GY + 2100, TH * 1.9, TW * 1.9, built=1.0)
        for i in range(4):
            wind(d, 900 + i * 260, 160, W + 20 - i * 30, (t - i * 0.15) / 0.6, seed=i)
        K.write(over, W - 500, 2400, "؟", 560, (t - 0.6) / 0.4, BLUE)
        return K.finish(sheet(), over)
    return f


def s_plan(span):
    def f(t):
        over, d = K.canvas()
        cx, cy = W, 2050
        for i, s in enumerate((1.0, 0.78, 0.56, 0.36, 0.18)):
            k = (t - 0.2 - i * span * 0.15) / 0.4
            if k <= 0:
                continue
            fill = GLASS[i % 3] + (255,) if i == 0 else None
            col = INK if i == 0 else RED
            three_wing(d, cx, cy, 900 * s, col + (int(255 * min(1, k)),), width=10 if i == 0 else 8, fill=fill)
        return K.finish(sheet(), over)
    return f


def s_vortex(span):
    def f(t):
        over, d = K.canvas()
        lx, rx, gy, h = W - 560, W + 560, 3500, 2200
        d.rectangle((lx - 150, gy - h, lx + 150, gy), fill=(208, 206, 200, 255), outline=INK, width=6)
        put_tower(over, rx, gy, h * 1.05, 330, built=1.0)
        d.line((120, gy, W * 2 - 120, gy), fill=INK, width=6)
        k = (t - 0.2) / (span * 0.5)
        for i in range(6):                                  # neat alternating swirls behind the box: it sways
            y = gy - h + 200 + i * 330
            side = 1 if i % 2 else -1
            swirl(d, lx + 260, y, 120, k - i * 0.1, RED + (230,), seed=side * 1.5)
        if k > 1:
            sway = 14 * math.sin(t * 12)
            for o in (-1, 1):
                d.arc((lx - 330 + sway, gy - h - 140, lx - 210 + sway, gy - h + 20), 120, 240, fill=RED, width=8)
                d.arc((lx + 210 + sway, gy - h - 140, lx + 330 + sway, gy - h + 20), -60, 60, fill=RED, width=8)
        for i in range(14):                                 # small broken eddies behind the tower: calm
            y = gy - h * 1.05 + 260 + i * 140
            swirl(d, rx + 220 + (i % 3) * 40, y, 40, k - i * 0.05, BLUE + (200,), seed=i * 1.7, turns=0.9)
        K.write(over, lx, gy + 170, "مبنى عادي", 100, (t - 0.3) / 0.5, INK)
        K.write(over, rx, gy + 170, "برج جدة", 100, (t - 0.5) / 0.5, INK)
        if k > 1:
            K.write(over, lx, 900, "يهتز", 140, (t - span * 0.55) / 0.4)
            K.write(over, rx, 900, "ثابت", 140, (t - span * 0.65) / 0.4, GREEN)
        return K.finish(sheet(), over)
    return f


PX_M = TH / 1008   # pixels per metre in the comparison shots


def s_compare(span):
    def f(t):
        over, d = K.canvas()
        k = M.ease(t / (span * 0.6))
        kingdom_centre(d, W - 680, GY, 302 * PX_M * max(0.02, k))
        khalifa(d, W - 180, GY, 828 * PX_M * max(0.02, k))
        put_tower(over, W + 520, GY, TH * max(0.02, k), TW, built=1.0)
        d.line((120, GY, W * 2 - 120, GY), fill=INK, width=6)
        if k >= 1:
            yk, yj = GY - 828 * PX_M, GY - TH
            M.stroke(d, [(W - 180, yk), (W + 860, yk)], (t - span * 0.6) / 0.4, 6, RED + (200,))
            dimension(d, W + 860, yj, yk, (t - span * 0.6 - 0.3) / 0.4)
            K.write(over, W - 200, (yj + yk) / 2 - 60, "١٨٠ متر وأكثر", 120, (t - span * 0.6 - 0.6) / 0.4)
        K.write(over, W - 680, GY + 150, "برج المملكة", 80, (t - 0.5) / 0.4, INK)
        K.write(over, W - 180, GY + 150, "برج خليفة", 80, (t - 0.7) / 0.4, INK)
        K.write(over, W + 520, GY + 150, "برج جدة", 80, (t - 0.9) / 0.4, INK)
        return K.finish(sheet(), over)
    return f


def s_stack(span):
    def f(t):
        over, d = K.canvas()
        h = 302 * PX_M
        for i in range(3):                                  # three Kingdom Centres, one on another
            k = M.ease((t - 0.2 - i * span * 0.2) / 0.4)
            if k > 0:
                drop = (1 - k) * 600
                kingdom_centre(d, W - 420, GY - i * h - drop, h)
                K.write(over, W - 820, GY - i * h - h / 2, arabic_amount(i + 1), 170, k, font="number")
        put_tower(over, W + 450, GY, TH, TW, built=1.0)
        d.line((120, GY, W * 2 - 120, GY), fill=INK, width=6)
        if t > span * 0.7:
            M.stroke(d, [(W - 700, GY - 3 * h), (W + 700, GY - 3 * h)], (t - span * 0.7) / 0.3, 8, RED + (220,))
        return K.finish(sheet(), over)
    return f


def s_night(span, end=False):
    def f(t):
        over, d = K.canvas()
        rng = np.random.default_rng(4)
        for _ in range(60):
            x, y = rng.uniform(0, W * 2), rng.uniform(600, 2600)
            r = rng.uniform(2, 5)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(240, 232, 200, 200))
        put_tower(over, W, GY, TH, TW, built=1.0, night=True)
        d.line((120, GY, W * 2 - 120, GY), fill=GOLD, width=6)
        if not end:
            K.write(over, W, 1500, "ما شاء الله", 220, (t - 0.3) / 0.6, GOLD)
            K.write(over, W + 620, 2300, "١ كم", 150, (t - 0.9) / 0.5, GOLD)
        return K.finish(sheet(True), over)
    return f


MAKERS = [s_hook, s_progress, s_not_steel, s_underground, s_piles, s_buried, s_wind_q, s_plan, s_vortex,
          s_compare, s_stack, s_night, lambda sp: s_night(sp, end=True)]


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
