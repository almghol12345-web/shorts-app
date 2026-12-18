"""Riyadh Season Short in the paper-map look: a real map of Riyadh (OpenStreetMap), push pins,
red marker, taped cards and handwritten notes. One shot per narration line.

    python scripts/map_riyadh.py narration.m4a out.mp4
    python scripts/map_riyadh.py - out.mp4          (no voice: 3.2 s a line, for checking)
"""
import json
import math
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from shorts import paper as M  # noqa: E402
from shorts.cards import arabic_amount  # noqa: E402

TOPIC = "riyadh season per second"
W, H, SS = M.W, M.H, M.SS
RED, INK = M.RED, M.INK

BLVD = (46.6025, 24.7725)            # Boulevard City and Boulevard World sit side by side (OSM)
ZOO = (46.7369, 24.6737)             # Riyadh Zoo, Al Malaz (OSM)
KINGDOM = (46.6744, 24.7114)         # Kingdom Centre (OSM)
AIRPORT = (46.7110, 24.9586)         # King Khalid International Airport (OSM)
RIYADH = (46.70, 24.70)
HOME = M.Cam(46.66, 24.70, 0.30)


# ------------------------------------------------------------------ maps -------------------
def _road_labels():
    want = ["طريق الملك فهد", "طريق الملك عبدالله", "طريق مكة المكرمة", "طريق الملك خالد", "طريق خريص"]
    out = []
    for name in want:
        ways = [w for w in M.roads() if w["n"] == name and len(w["p"]) > 3]
        if not ways:
            continue
        best = max(ways, key=lambda w: sum(math.dist(w["p"][i], w["p"][i + 1]) for i in range(len(w["p"]) - 1)))
        i = len(best["p"]) // 2
        (x0, y0), (x1, y1) = best["p"][i - 1], best["p"][i + 1]
        ang = math.degrees(math.atan2(M.my(y1) - M.my(y0), x1 - x0))
        if ang > 90:
            ang -= 180
        if ang < -90:
            ang += 180
        lon, lat = best["p"][i]
        out.append((name, lon, lat, ang, 40))
    return out


@lru_cache(maxsize=2)
def city(night: bool = False) -> M.Raster:
    r = M.city_raster(night=night, labels=_road_labels())
    d = ImageDraw.Draw(r.img)
    col = (214, 210, 240) if night else INK
    for (lon, lat), name in ((KINGDOM, "برج المملكة"), (AIRPORT, "المطار")):
        x, y = r.px(lon, lat)
        d.rectangle((x - 9, y - 9, x + 9, y + 9), fill=col)
        M.text(d, (x - 24, y), name, M.caption_font(44), col, anchor="rm", stroke=5,
               stroke_fill=M.NIGHT if night else M.PAPER)
    return r


@lru_cache(maxsize=1)
def region() -> M.Raster:
    r = M.region_raster()
    d = ImageDraw.Draw(r.img)
    x, y = r.px(44.6, 23.2)
    M.text(d, (x, y), "السعودية", M.caption_font(60), (110, 84, 60))
    return r


@lru_cache(maxsize=8)
def dimmed(lon: float, lat: float, span: float, night: bool = False) -> Image.Image:
    v = city(night).view(M.Cam(lon, lat, span))
    return Image.blend(v, Image.new("RGB", v.size, M.NIGHT if night else M.PAPER), 0.55)


def canvas() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def finish(base: Image.Image, over: Image.Image) -> Image.Image:
    """Paper + drawn layer, with the hand-made feel (boil, wash, shadow, desk props): shorts/soul.py."""
    from shorts import soul
    return soul.finish(base, over.reduce(SS))


@lru_cache(maxsize=64)
def _written(s: str, size: int, colour: tuple, font: str = "hand") -> Image.Image:
    f = M.hand_font(size) if font == "hand" else M.number_font(size)
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    w = int(probe.textlength(s, font=f, direction="rtl")) + size
    im = Image.new("RGBA", (w, int(size * 1.9)), (0, 0, 0, 0))
    M.text(ImageDraw.Draw(im), (w / 2, im.height / 2), s, f, colour, stroke=max(3, size // 14),
           stroke_fill=(M.NIGHT if colour == M.GOLD else M.PAPER) + (255,))
    return im


def write(over: Image.Image, x: float, y: float, s: str, size: int, k: float = 1.0, colour=RED,
          font: str = "hand") -> None:
    """Handwritten words appearing right to left, like a hand writing Arabic (2x coords)."""
    if k <= 0:
        return
    im = _written(s, size, colour, font)
    if k < 1:
        im = im.copy()
        a = np.array(im.getchannel("A"))
        a[:, : int(im.width * (1 - k))] = 0
        im.putalpha(Image.fromarray(a))
    over.alpha_composite(im, (int(x - im.width / 2), int(y - im.height / 2)))


def count(over, x, y, value: int, size: int = 300, colour=RED):
    write(over, x, y, arabic_amount(value), size, 1.0, colour, font="number")


# ------------------------------------------------------------------ moving dots ------------
@lru_cache(maxsize=1)
def highways():
    out = []
    for w in M.roads():
        if w["k"] not in ("motorway", "trunk"):
            continue
        p = np.array([[lon, M.my(lat)] for lon, lat in w["p"]])
        seg = np.sqrt((np.diff(p, axis=0) ** 2).sum(1))
        L = float(seg.sum())
        if L > 0.012:
            out.append((p, np.concatenate([[0], np.cumsum(seg)]), L))
    return out


def traffic(d, cam: M.Cam, t: float, colour=(255, 255, 240, 255), r: float = 7.0, gap: float = 0.009):
    s = W * SS / cam.span
    cx, cy = cam.lon, M.my(cam.lat)
    for j, (p, cum, L) in enumerate(highways()):
        n = max(1, int(L / gap))
        for i in range(n):
            u = (t * 0.018 + i * L / n + j * 0.0037) % L
            if j % 2:
                u = L - u
            x = np.interp(u, cum, p[:, 0])
            y = np.interp(u, cum, p[:, 1])
            px, py = W * SS / 2 + (x - cx) * s, H * SS / 2 - (y - cy) * s
            if -10 < px < W * SS + 10 and -10 < py < H * SS + 10:
                d.ellipse((px - r, py - r, px + r, py + r), fill=colour)


RNG = np.random.default_rng(7)
ORIGINS = [(46.50 + RNG.uniform(0, 0.36), 24.55 + RNG.uniform(0, 0.33)) for _ in range(90)]


def flows(d, cam: M.Cam, t: float, n: int = 90, period: float = 1.8):
    """Visitors streaming from all over the city to the pins."""
    for i in range(n):
        dest = BLVD if i % 10 < 7 else ZOO
        o = ORIGINS[i % len(ORIGINS)]
        x0, y0 = cam.xy(*o, SS)
        x1, y1 = cam.xy(*dest, SS)
        mx, my_ = (x0 + x1) / 2 - (y1 - y0) * 0.25, (y0 + y1) / 2 + (x1 - x0) * 0.25
        for back in range(4):
            p = ((t - back * 0.05) / period + i / n) % 1
            x = (1 - p) ** 2 * x0 + 2 * (1 - p) * p * mx + p * p * x1
            y = (1 - p) ** 2 * y0 + 2 * (1 - p) * p * my_ + p * p * y1
            a = int(230 * min(1, p * 6) * min(1, (1 - p) * 8) * (1 - back * 0.25))
            r = 14 - back * 2.8
            d.ellipse((x - r, y - r, x + r, y + r), fill=RED + (a,))


def pins(d, cam: M.Cam, t: float = 9.0, start: float = -9.0):
    for k, place in enumerate((BLVD, ZOO)):
        x, y = cam.xy(*place, SS)
        M.pin(d, x, y, (t - start - k * 0.3) / 0.35, s=1.5)


def pin_names(over, cam: M.Cam, k: float = 1.0):
    x, y = cam.xy(*BLVD, SS)
    write(over, x - 300, y - 60, "البوليفارد", 110, k)
    x, y = cam.xy(*ZOO, SS)
    write(over, x - 20, y + 110, "حديقة الحيوان", 100, k)


# ------------------------------------------------------------------ shots ------------------
def s_hook(span):
    a, b = M.Cam(45.2, 23.4, 24.0), M.Cam(46.70, 24.70, 5.0)
    c0, c1 = M.Cam(46.68, 24.71, 0.40), HOME

    def f(t):
        over, d = canvas()
        if t < 2.9:
            cam = M.lerp_cam(a, b, M.ease(t / 2.4))
            base = region().view(cam)
            x, y = cam.xy(*RIYADH, SS)
            d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=INK + (255,))
            M.stroke(d, M.ring_path(x, y, 120, 105, seed=3), (t - 0.8) / 0.7, 14)
            write(over, x - 330, y + 10, "الرياض", 140, (t - 1.2) / 0.4)
            if t > 2.4:                                     # the circle opens onto the city map
                q = M.ease((t - 2.4) / 0.5)
                cam2 = M.lerp_cam(c0, c1, M.ease((t - 2.4) / 2.6))
                inner = city().view(cam2)
                mask = Image.new("L", (W, H), 0)
                rr = 60 + q * 2300
                ImageDraw.Draw(mask).ellipse((x / SS - rr, y / SS - rr, x / SS + rr, y / SS + rr), fill=255)
                base = Image.composite(inner, base, mask)
            return finish(base, over)
        cam = M.lerp_cam(c0, c1, M.ease((t - 2.4) / 2.6))
        base = city().view(cam)
        pins(d, cam, t, 3.0)
        pin_names(over, cam, (t - 3.5) / 0.5)
        k = M.ease((t - 3.2) / 2.4)
        count(over, W, 2880, int(round(1_200_000 * k / 1000)) * 1000, 360)
        write(over, W, 3200, "زائر", 160, (k - 0.9) / 0.1)
        return finish(base, over)
    return f


CW = 2040          # card width on the 2x canvas: nearly the whole screen


def _season_card(t, span, show_ten: bool):
    cw, ch = CW, 1250
    im = M.card(cw, ch, seed=4)
    d = ImageDraw.Draw(im)
    ox, oy = 40, 40
    x0, x1, y0 = ox + 90, ox + cw - 90, oy + 500
    days = 70
    step = (x1 - x0) / days
    d.rectangle((x0, y0, x1, y0 + 140), fill=(226, 218, 196), outline=INK, width=6)
    for i in range(days + 1):
        x = x1 - i * step                                   # right to left, like the calendar
        h = 46 if i % 7 else 84
        d.line((x, y0 + 140 - h, x, y0 + 140), fill=INK, width=4)
    M.text(d, (ox + cw / 2, oy + 300), "الموسم", M.caption_font(120), INK)
    if not show_ten:
        k = M.ease((t - span * 0.35) / 0.5)
        zig = [(x1 + 30 - (x1 - x0 + 60) * u, y0 + 70 + (50 if int(u * 14) % 2 else -50))
               for u in np.linspace(0, 1, 15)]
        M.stroke(d, M.wobble(zig, 5, 4), k, 22)
        if k >= 1:
            write(im, ox + cw / 2, oy + 950, "لا!", 300, (t - span * 0.35 - 0.5) / 0.3)
    else:
        a, b = 30, 40                                       # 20 to 29 November: days 31 to 40 of the season
        xa, xb = x1 - a * step, x1 - b * step
        k = M.ease((t - 0.2) / 0.8)
        hl = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(hl).rectangle((xa - (xa - xb) * k, y0 - 14, xa, y0 + 154), fill=(250, 214, 60, 160))
        im.alpha_composite(hl)
        br = [(xa, y0 + 175), (xa, y0 + 220), (xb, y0 + 220), (xb, y0 + 175)]
        M.stroke(d, M.wobble(br, 2, 2), (t - 0.9) / 0.5, 16)
        write(im, (xa + xb) / 2, y0 + 380, "١٠ أيام", 200, (t - 1.2) / 0.5)
        write(im, (xa + xb) / 2, y0 + 590, "إجازة الخريف", 130, (t - 1.7) / 0.5, INK)
    return im


def card_shot(make, cam=HOME, y=2060):
    def f(t):
        base = dimmed(cam.lon, cam.lat, cam.span)
        over, _ = canvas()
        c = make(t)
        over.alpha_composite(c, (int(W - c.width / 2), int(y - c.height / 2)))
        return finish(base, over)
    return f


def s_season(span):
    return card_shot(lambda t: _season_card(t, span, False))


def s_ten(span):
    return card_shot(lambda t: _season_card(t, span, True))


def s_day(span):
    a, b = HOME, M.Cam(46.65, 24.71, 0.27)

    def f(t):
        cam = M.lerp_cam(a, b, M.ease(t / span))
        over, d = canvas()
        flows(d, cam, t)
        pins(d, cam)
        pin_names(over, cam)
        k = M.ease((t - 0.2) / (span * 0.7))
        count(over, W, 2950, int(round(120_000 * k / 100)) * 100, 340)
        write(over, W, 3260, "زائر كل يوم", 140, (k - 0.85) / 0.15)
        return finish(city().view(cam), over)
    return f


SUN = [(i, (math.sqrt(i + 0.5) / math.sqrt(120)) * 1.0, i * 2.39996) for i in range(120)]


def s_city(span):
    cam = M.Cam(46.65, 24.71, 0.27)
    src = (46.565, 24.62)

    def f(t):
        over, d = canvas()
        pins(d, cam)
        x0, y0 = cam.xy(*src, SS)
        x1, y1 = cam.xy(*BLVD, SS)
        q = M.ease((t - span * 0.35) / (span * 0.5))
        x = x0 + (x1 - x0) * q
        y = y0 + (y1 - y0) * q - math.sin(q * math.pi) * 300
        R = 270 * (1 - 0.85 * q)
        for i, rr, a in SUN:                                # 120 dots, one per thousand visitors
            px, py = x + R * rr * math.cos(a), y + R * rr * math.sin(a)
            dr = max(3.0, 14 * (1 - 0.7 * q))
            d.ellipse((px - dr, py - dr, px + dr, py + dr), fill=RED + (235,))
        if q < 0.05:
            M.stroke(d, M.ring_path(x0, y0, 320, 310, seed=8), t / 0.6, 14, INK + (220,))
            write(over, x0 + 60, y0 - 410, "مدينة صغيرة", 140, (t - 0.3) / 0.5, INK)
        write(over, W, 3330, "كل نقطة: ألف زائر", 120, (t - 0.5) / 0.5, INK)
        return finish(city().view(cam), over)
    return f


def _clock(d, cx, cy, r, minute_frac: float, seed=1):
    M.stroke(d, M.ring_path(cx, cy, r, r, seed=seed, turns=1.05), 1, 18, INK + (255,))
    for k in range(12):
        a = 2 * math.pi * k / 12
        d.line((cx + (r - 60) * math.sin(a), cy - (r - 60) * math.cos(a),
                cx + (r - 24) * math.sin(a), cy - (r - 24) * math.cos(a)), fill=INK, width=10)
    a = 2 * math.pi * minute_frac
    M.stroke(d, [(cx, cy), (cx + (r - 80) * math.sin(a), cy - (r - 80) * math.cos(a))], 1, 16, INK + (255,))
    b = 2 * math.pi * (5 + minute_frac) / 12
    M.stroke(d, [(cx, cy), (cx + (r - 180) * math.sin(b), cy - (r - 180) * math.cos(b))], 1, 24, RED + (255,))
    d.ellipse((cx - 20, cy - 20, cx + 20, cy + 20), fill=INK)


def s_hour(span):
    def make(t):
        cw, ch = CW, 1700
        im = M.card(cw, ch, seed=9)
        d = ImageDraw.Draw(im)
        _clock(d, 40 + cw / 2, 40 + 560, 420, min(1.0, t / (span * 0.85)))
        k = M.ease((t - 0.2) / (span * 0.7))
        count(im, 40 + cw / 2, 40 + 1250, int(round(5000 * k / 10)) * 10, 320)
        write(im, 40 + cw / 2, 40 + 1520, "زائر كل ساعة", 120, (k - 0.85) / 0.15, INK)
        return im
    return card_shot(make)


def s_question(span):
    a, b = M.Cam(46.65, 24.71, 0.27), M.Cam(BLVD[0] + 0.01, BLVD[1] - 0.012, 0.12)

    def f(t):
        cam = M.lerp_cam(a, b, M.ease(t / (span * 0.8)))
        over, d = canvas()
        pins(d, cam)
        x, y = cam.xy(*BLVD, SS)
        M.stroke(d, M.ring_path(x + 10, y - 60, 170, 190, seed=12), (t - 0.3) / 0.5, 16)
        write(over, x + 520, y - 40, "؟", 560, (t - 0.6) / 0.4)
        return finish(city().view(cam), over)
    return f


GAP = 0.72           # seconds between two visitors: 1.2 million in 10 days is 1.39 a second
WINDOW = 5.0


def _stopwatch(d, cx, cy, r, frac):
    d.rectangle((cx - 50, cy - r - 110, cx + 50, cy - r - 50), fill=INK)
    d.rectangle((cx - 20, cy - r - 55, cx + 20, cy - r + 5), fill=INK)
    M.stroke(d, M.ring_path(cx, cy, r, r, seed=21, turns=1.04), 1, 18, INK + (255,))
    a = 2 * math.pi * frac
    M.stroke(d, [(cx, cy), (cx + (r - 50) * math.sin(a), cy - (r - 50) * math.cos(a))], 1, 18, RED + (255,))
    d.ellipse((cx - 18, cy - 18, cx + 18, cy + 18), fill=INK)


def s_second(span):
    def make(t):
        cw, ch = CW, 1500
        im = M.card(cw, ch, seed=14)
        d = ImageDraw.Draw(im)
        v = WINDOW * min(1.0, t / (span * 0.85))
        _stopwatch(d, 40 + 1590, 40 + 560, 290, v % 1.0 if v < WINDOW else 0)
        sec = int(v + 1e-6)
        label = "ثانيتين" if sec == 2 else f"{arabic_amount(sec)} {'ثواني' if 3 <= sec <= 10 else 'ثانية'}"
        M.text(d, (40 + 1590, 40 + 1030), label, M.caption_font(110), INK)
        n = int(v / GAP + 1e-6)
        part = (v / GAP) % 1 if v < WINDOW else 0
        M.tally(d, 40 + 1100, 40 + 230, n + (1 if part > 0.05 else 0), part if part > 0.05 else 1.0, size=250,
                per_row=2, width=22)
        count(im, 40 + 780, 40 + 1140, n, 300)
        word = "زائر" if n < 2 or n > 10 else ("زائرين" if n == 2 else "زوار")
        write(im, 40 + 400, 40 + 1170, word, 130, 1.0, INK)
        return im
    return card_shot(make)


def s_phone(span):
    def make(t):
        cw, ch = CW, 1650
        im = M.card(cw, ch, seed=17)
        d = ImageDraw.Draw(im)
        k = min(1.0, t / (span * 0.85))
        px0, py0, px1, py1 = 40 + 1420, 40 + 150, 40 + 1930, 40 + 1250          # a sketched phone
        M.stroke(d, M.wobble([(px0, py0 + 70), (px0, py1 - 70), (px0 + 70, py1), (px1 - 70, py1), (px1, py1 - 70),
                              (px1, py0 + 70), (px1 - 70, py0), (px0 + 70, py0), (px0, py0 + 70)], 3, 3), 1, 14,
                 INK + (255,))
        d.rectangle((px0 + 45, py0 + 120, px1 - 45, py1 - 160), fill=(40, 36, 52))
        bar_y = py1 - 210
        d.rectangle((px0 + 70, bar_y, px1 - 70, bar_y + 16), fill=(150, 146, 160))
        d.rectangle((px1 - 70 - (px1 - px0 - 140) * k, bar_y, px1 - 70, bar_y + 16), fill=RED)
        secs = int(30 * k)
        M.text(d, ((px0 + px1) / 2, py0 + 400), arabic_amount(secs), M.number_font(220), (240, 236, 250))
        M.text(d, ((px0 + px1) / 2, py0 + 600), "ثانية", M.caption_font(80), (200, 196, 214))
        n = int(41 * k)
        M.tally(d, 40 + 1260, 40 + 150, n, 1.0, size=220, per_row=4, width=18)
        count(im, 40 + 650, 40 + 1420, n, 280)
        write(im, 40 + 300, 40 + 1450, "زائر", 130, 1.0 if n > 0 else 0, INK)
        return im
    return card_shot(make)


def _dial_xy(cx, cy, r, hour):
    a = 2 * math.pi * hour / 24
    return cx + r * math.sin(a), cy - r * math.cos(a)


def s_hours(span):
    def make(t):
        cw, ch = CW, 2040
        im = M.card(cw, ch, seed=19)
        d = ImageDraw.Draw(im)
        cx, cy, r = 40 + cw / 2, 40 + ch / 2, 760
        k = M.ease((t - 0.4) / 1.4)
        if k > 0:                                           # 4 pm to 1 am, shaded with the marker
            sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
            h1 = 16 + 9 * k
            pts = [(cx, cy)] + [_dial_xy(cx, cy, r - 24, h) for h in np.linspace(16, h1, 40)]
            ImageDraw.Draw(sh).polygon(pts, fill=RED + (120,))
            im.alpha_composite(sh)
        kh = M.ease((t - 1.8) / 1.0)
        for h in np.linspace(1.3, 15.7, 34):                # the rest hatched grey
            if (h - 1.3) / 14.4 <= kh:
                xa, ya = _dial_xy(cx, cy, r - 36, h)
                xb, yb = _dial_xy(cx, cy, 200, h + 0.6)
                d.line((xa, ya, xb, yb), fill=(150, 144, 136), width=8)
        M.stroke(d, M.ring_path(cx, cy, r, r, seed=31, turns=1.03), 1, 20, INK + (255,))
        for h in range(24):
            xa, ya = _dial_xy(cx, cy, r - 12, h)
            xb, yb = _dial_xy(cx, cy, r - (80 if h % 6 == 0 else 45), h)
            d.line((xa, ya, xb, yb), fill=INK, width=10 if h % 6 == 0 else 5)
        for h, s_ in ((0, "١٢ الليل"), (6, "٦ الصبح"), (12, "١٢ الظهر"), (18, "٦ المغرب")):
            x, y = _dial_xy(cx, cy, r - 190, h)
            M.text(d, (x, y), s_, M.caption_font(78), INK, stroke=6, stroke_fill=(246, 240, 226))
        if k >= 1:
            x, y = _dial_xy(cx, cy, r * 0.6, 20.5)
            write(im, x + 30, y, "مفتوح", 170, (t - 1.9) / 0.4)
        if kh >= 1:
            x, y = _dial_xy(cx, cy, r * 0.52, 8.5)
            write(im, x, y + 40, "أغلبه مسكّر", 120, (t - 2.9) / 0.4, (110, 104, 98))
        return im
    return card_shot(make)


def s_night(span, end=False):
    a = M.Cam(46.66, 24.71, 0.26) if not end else M.Cam(46.67, 24.72, 0.30)
    b = M.Cam(46.67, 24.72, 0.30) if not end else M.Cam(46.68, 24.73, 0.38)

    def f(t):
        cam = M.lerp_cam(a, b, M.ease(t / span))
        over, d = canvas()
        traffic(d, cam, t + (5 if end else 0))
        for k, place in enumerate((BLVD, ZOO)):
            x, y = cam.xy(*place, SS)
            M.pin(d, x, y, 1.0, s=1.4, colour=(236, 60, 70))
        if not end:
            write(over, W, 2900, "ما شاء الله", 260, (t - 0.4) / 0.6, M.GOLD)
        return finish(city(True).view(cam), over)
    return f


def build(spans: list[float], headers: list) -> list[M.Shot]:
    makers = [s_hook, s_season, s_ten, s_day, s_city, s_hour, s_question, s_second, s_phone, s_hours,
              s_night, lambda sp: s_night(sp, end=True)]
    shots = []
    for i, sp in enumerate(spans):
        h1, h2 = headers[i]
        shots.append(M.Shot(sp, makers[i](sp), h1, h2, fade_in=i > 0))
    return shots


def main() -> None:
    audio, out = sys.argv[1], sys.argv[2]
    entry = next(e for e in json.loads((ROOT / "data" / "requests.json").read_text()) if e["topic"] == TOPIC)
    headers = entry["headers"] + ([entry["question_header"]] if entry.get("question_header") else [])
    if audio == "-":
        spans = [3.2] * len(headers)
        audio_path = None
    else:
        from shorts import pixel as P
        audio_path = Path(audio)
        spans = P.spans_for(entry, audio_path)
    M.render(build(spans, headers), Path(out), audio_path)


if __name__ == "__main__":
    main()
