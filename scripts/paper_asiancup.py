"""Asian Cup 2027 Short in the paper-and-marker look: Saudi map for the cities, then sketches and
taped cards (ticket, January calendar, the stadium, a clock, the cup). One shot per narration line.

    python scripts/paper_asiancup.py narration.m4a out.mp4
    python scripts/paper_asiancup.py - out.mp4           (no voice, 3.2 s a line)
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

import map_riyadh as K  # noqa: E402  (shared paper helpers: write, count, canvas, cards, maps)
from shorts import paper as M  # noqa: E402
from shorts.cards import arabic_amount  # noqa: E402

TOPIC = "asian cup 2027"
W, H, SS = M.W, M.H, M.SS
RED, INK = M.RED, M.INK
GREEN = (30, 130, 70)

RIYADH = (46.71, 24.71)
JEDDAH = (39.17, 21.54)
KHOBAR = (50.21, 26.28)
STADIUM = (46.8391, 24.7886)        # King Fahd Sports City Stadium (OpenStreetMap)
SAUDI = M.Cam(45.0, 23.6, 22.0)
NEAR = M.Cam(45.2, 23.9, 16.0)
STAD_CAM = M.Cam(46.77, 24.75, 0.28)


# ------------------------------------------------------------------ sketches ---------------
def ball(d, cx, cy, r, rot=0.0):
    """A sketched football: white with an ink outline and a black pentagon."""
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(250, 248, 242, 255))
    pent = [(cx + r * 0.36 * math.cos(rot + k * 2 * math.pi / 5 - math.pi / 2),
             cy + r * 0.36 * math.sin(rot + k * 2 * math.pi / 5 - math.pi / 2)) for k in range(5)]
    d.polygon(pent, fill=INK + (255,))
    for k in range(5):
        a = rot + k * 2 * math.pi / 5 - math.pi / 2
        x0, y0 = pent[k]
        x1, y1 = cx + r * 0.92 * math.cos(a), cy + r * 0.92 * math.sin(a)
        d.line((x0, y0, x1, y1), fill=INK, width=max(3, int(r * 0.06)))
        b = a + math.pi / 5
        d.chord((cx + r * 0.9 * math.cos(b) - r * 0.28, cy + r * 0.9 * math.sin(b) - r * 0.28,
                 cx + r * 0.9 * math.cos(b) + r * 0.28, cy + r * 0.9 * math.sin(b) + r * 0.28), 0, 360,
                fill=INK + (255,))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(250, 248, 242, 255), width=int(r * 0.14))
    M.stroke(d, M.ring_path(cx, cy, r, r, seed=40, turns=1.02), 1, max(8, r * 0.08), INK + (255,))


def trophy(d, cx, cy, s=1.0):
    """A generic cup (not any real trophy design)."""
    gold, shade = (236, 190, 84, 255), (196, 146, 50, 255)
    d.arc((cx - 230 * s, cy - 250 * s, cx - 60 * s, cy - 40 * s), 90, 270, fill=INK, width=int(22 * s))
    d.arc((cx + 60 * s, cy - 250 * s, cx + 230 * s, cy - 40 * s), 270, 90, fill=INK, width=int(22 * s))
    d.polygon([(cx - 170 * s, cy - 300 * s), (cx + 170 * s, cy - 300 * s), (cx + 120 * s, cy - 60 * s),
               (cx + 30 * s, cy + 10 * s), (cx - 30 * s, cy + 10 * s), (cx - 120 * s, cy - 60 * s)], fill=gold,
              outline=INK, width=int(10 * s))
    d.polygon([(cx + 60 * s, cy - 290 * s), (cx + 160 * s, cy - 290 * s), (cx + 112 * s, cy - 70 * s),
               (cx + 40 * s, cy - 10 * s)], fill=shade)
    d.rectangle((cx - 26 * s, cy + 10 * s, cx + 26 * s, cy + 120 * s), fill=gold, outline=INK, width=int(8 * s))
    d.rectangle((cx - 130 * s, cy + 120 * s, cx + 130 * s, cy + 200 * s), fill=(90, 60, 40, 255), outline=INK,
                width=int(8 * s))
    d.ellipse((cx - 175 * s, cy - 330 * s, cx + 175 * s, cy - 270 * s), fill=(250, 226, 150, 255), outline=INK,
              width=int(10 * s))


def stadium(d, cx, cy, rx, ry, k=1.0):
    """Top view of a bowl stadium: stands, then the pitch."""
    d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(214, 206, 190, 255), outline=INK, width=10)
    for i in range(1, 4):
        q = 1 - i * 0.09
        d.ellipse((cx - rx * q, cy - ry * q, cx + rx * q, cy + ry * q), outline=(150, 140, 126, 255), width=4)
    pw, ph = rx * 0.5, ry * 0.62
    d.rectangle((cx - pw, cy - ph, cx + pw, cy + ph), fill=(96, 160, 90, 255), outline=(250, 250, 240, 255), width=6)
    d.line((cx - pw, cy, cx + pw, cy), fill=(250, 250, 240), width=5)
    d.ellipse((cx - pw * 0.3, cy - pw * 0.3, cx + pw * 0.3, cy + pw * 0.3), outline=(250, 250, 240, 255), width=5)


def region_pins(over, d, cam, t, names=True, start=0.0, size=1.6):
    for k, (place, name, dx) in enumerate(((RIYADH, "الرياض", -250), (JEDDAH, "جدة", 200), (KHOBAR, "الخبر", 210))):
        x, y = cam.xy(*place, SS)
        drop = (t - start - k * 0.35) / 0.35
        M.pin(d, x, y, drop, s=size)
        if names and drop > 1:
            K.write(over, x + dx, y - 70, name, 110, (drop - 1) / 1.2)


# ------------------------------------------------------------------ shots ------------------
def s_hook(span):
    def f(t):
        cam = M.lerp_cam(M.Cam(45.0, 23.4, 24.0), SAUDI, M.ease(t / span))
        over, d = K.canvas()
        q = min(1.0, t / 1.1)                               # the ball drops and bounces on Saudi
        cx, cy = cam.xy(45.0, 23.8, SS)
        hop = abs(math.cos(q * math.pi * 2.5)) * (1 - q) * 900
        d.ellipse((cx - 130, cy + 150, cx + 130, cy + 190), fill=(40, 26, 14, 60))
        ball(d, cx, cy - hop, 150, rot=t * 2)
        K.write(over, W, 2900, "بعد شهر!", 230, (t - 1.4) / 0.6)
        return K.finish(K.region().view(cam), over)
    return f


def s_numbers(span):
    def make(t):
        cw, ch = K.CW, 1500
        im = M.card(cw, ch, seed=50)
        d = ImageDraw.Draw(im)
        rows = [("٢٤", "منتخب"), ("٥١", "مباراة"), ("٣٠", "يوم")]
        for i, (num, word) in enumerate(rows):
            k = (t - 0.15 - i * span * 0.28) / 0.35
            if k <= 0:
                continue
            y = 40 + 260 + i * 400
            K.write(im, 40 + 1400, y, num, 300, 1.0, RED, font="number")
            K.write(im, 40 + 700, y + 20, word, 190, min(1, k), INK)
            M.stroke(d, M.wobble([(40 + 1650, y + 150), (40 + 300, y + 165)], i, 4), (k - 0.6) / 0.6, 12)
        return im
    return K.card_shot(make)


def s_not_all(span):
    def f(t):
        over, d = K.canvas()
        x, y = NEAR.xy(*RIYADH, SS)
        M.pin(d, x, y, t / 0.35, s=1.8)
        K.write(over, x - 300, y - 80, "الرياض؟", 120, (t - 0.4) / 0.4)
        k = M.ease((t - span * 0.5) / 0.3)
        if k > 0:
            L = 260 * k
            for o in (-1, 1):
                M.stroke(d, M.wobble([(x - L, y - 120 - L * o), (x + L, y - 120 + L * o)], 7 + o, 4), 1, 26)
            K.write(over, W, 2950, "لا!", 300, (t - span * 0.5 - 0.3) / 0.3)
        return K.finish(K.region().view(NEAR), over)
    return f


def s_cities(span):
    def f(t):
        over, d = K.canvas()
        pts = [NEAR.xy(*p, SS) for p in (RIYADH, JEDDAH, KHOBAR)]
        k = M.ease((t - 1.3) / 0.9)
        tri = [pts[1], pts[0], pts[2]]
        M.stroke(d, M.wobble(tri, 3, 3), k, 10, RED + (180,))
        region_pins(over, d, NEAR, t, start=0.1)
        K.write(over, W, 2950, "٨ ملاعب", 250, (t - 1.6) / 0.5)
        return K.finish(K.region().view(NEAR), over)
    return f


def s_where(span):
    def f(t):
        cam = M.lerp_cam(NEAR, M.Cam(46.0, 24.2, 9.0), M.ease(t / (span * 0.9)))
        over, d = K.canvas()
        x, y = cam.xy(*RIYADH, SS)
        M.pin(d, x, y, 1.0, s=1.8)
        ball(d, x - 330, y + 250, 90, rot=t * 3)
        K.write(over, x + 420, y - 60, "؟", 520, (t - 0.4) / 0.4, GREEN)
        return K.finish(K.region().view(cam), over)
    return f


def s_venues(span):
    """Two group matches in Riyadh, the third in Jeddah."""
    def f(t):
        over, d = K.canvas()
        xr, yr = NEAR.xy(*RIYADH, SS)
        xj, yj = NEAR.xy(*JEDDAH, SS)
        M.pin(d, xr, yr, t / 0.35, s=1.9, colour=(40, 150, 80))
        K.write(over, xr - 40, yr - 330, "مباراتين", 140, (t - 0.4) / 0.5, GREEN)
        k = M.ease((t - span * 0.45) / 0.6)
        mx, my_ = (xr + xj) / 2, min(yr, yj) - 260
        arc = [((1 - u) ** 2 * xr + 2 * (1 - u) * u * mx + u * u * xj,
                (1 - u) ** 2 * (yr - 60) + 2 * (1 - u) * u * my_ + u * u * (yj - 60)) for u in np.linspace(0, 1, 40)]
        M.stroke(d, M.wobble(arc, 4, 3), k, 14, GREEN + (230,))
        if k >= 1:
            M.pin(d, xj, yj, (t - span * 0.45 - 0.6) / 0.3, s=1.9, colour=(40, 150, 80))
            K.write(over, xj + 60, yj + 170, "الثالثة", 130, (t - span * 0.45 - 0.8) / 0.5, GREEN)
        return K.finish(K.region().view(NEAR), over)
    return f


def s_ticket(span):
    def make(t):
        cw, ch = K.CW, 1100
        im = M.card(cw, ch, seed=61, colour=(244, 236, 214))
        d = ImageDraw.Draw(im)
        ox, oy = 40, 40
        for yy in (oy + ch * 0.5,):                          # ticket notches and the tear line
            for xx in (ox, ox + cw):
                d.ellipse((xx - 60, yy - 60, xx + 60, yy + 60), fill=(0, 0, 0, 0))
        for x in range(ox + 1500, ox + 1501):
            for y in range(oy + 40, oy + ch - 40, 50):
                d.line((x, y, x, y + 26), fill=INK, width=6)
        d.rectangle((ox + 1530, oy + 60, ox + cw - 60, oy + ch - 60), fill=(40, 150, 80, 255))
        M.text(d, (ox + 1765, oy + ch / 2), "الافتتاح", M.caption_font(90), (250, 250, 240))
        K.write(im, ox + 760, oy + 330, "٧ يناير", 260, (t - 0.2) / 0.5, RED)
        M.text(d, (ox + 760, oy + 640), "السعودية ضد فلسطين", M.caption_font(110), INK)
        M.text(d, (ox + 760, oy + 850), "استاد الملك فهد", M.caption_font(80), (110, 100, 90))
        return im
    return K.card_shot(make, cam=STAD_CAM)


JAN_START = 5           # 1 January 2027 is a Friday; the week starts on Sunday (column 0, on the right)


def _calendar(t, circles):
    cw, ch = K.CW, 1750
    im = M.card(cw, ch, seed=70)
    d = ImageDraw.Draw(im)
    ox, oy = 40, 40
    d.rectangle((ox, oy, ox + cw, oy + 210), fill=(40, 150, 80, 255))
    M.text(d, (ox + cw / 2, oy + 105), "يناير ٢٠٢٧", M.caption_font(115), (250, 250, 240))
    days = ["أحد", "اثنين", "ثلاثاء", "أربعاء", "خميس", "جمعة", "سبت"]
    cell = (cw - 80) / 7
    for i, s_ in enumerate(days):
        M.text(d, (ox + cw - 40 - cell * (i + 0.5), oy + 275), s_, M.caption_font(54), (110, 100, 90))
    where = {}
    for day in range(1, 32):
        idx = JAN_START + day - 1
        row, col = divmod(idx, 7)
        x = ox + cw - 40 - cell * (col + 0.5)
        y = oy + 400 + row * 200
        where[day] = (x, y)
        M.text(d, (x, y), arabic_amount(day), M.number_font(100), INK)
    for j, (day, name, start) in enumerate(circles):
        x, y = where[day]
        k = (t - start) / 0.5
        M.stroke(d, M.ring_path(x, y + 5, 105, 95, seed=day), k, 16)
        lx = ox + cw - 330 - j * 640                       # the legend, right to left
        K.write(im, lx, oy + 1610, f"{arabic_amount(day)} {name}", 120, (k - 0.6) / 0.6, RED)
    return im


def s_opener_cal(span):
    return K.card_shot(lambda t: _calendar(t, [(7, "فلسطين", 0.3)]), cam=STAD_CAM, y=2080)


def s_group_cal(span):
    return K.card_shot(lambda t: _calendar(t, [(7, "فلسطين", -9), (12, "عمان", 0.2), (17, "الكويت بجدة", span * 0.5)]),
                       cam=STAD_CAM, y=2080)


def s_capacity(span):
    def make(t):
        cw, ch = K.CW, 1750
        im = M.card(cw, ch, seed=80)
        d = ImageDraw.Draw(im)
        k = M.ease((t - 0.5) / (span * 0.6))
        cx, cy = 40 + cw / 2, 40 + 650
        rx, ry = 560 + 180 * k, 400 + 130 * k
        stadium(d, cx, cy, rx, ry)
        if k > 0.02:
            M.stroke(d, M.ring_path(cx, cy, rx + 30, ry + 30, seed=81), k, 16)
        value = int(round((58_000 + 14_000 * k) / 100)) * 100
        K.count(im, cx, 40 + 1330, value, 300)
        K.write(im, cx, 40 + 1590, "متفرج", 130, 1.0, INK)
        return im
    return K.card_shot(make, cam=STAD_CAM)


def s_handshake(span):
    def make(t):
        cw, ch = K.CW, 1700
        im = M.card(cw, ch, seed=90)
        d = ImageDraw.Draw(im)
        k = min(1.0, t / (span * 0.8))
        K._clock(d, 40 + cw / 2, 40 + 560, 420, (k * 20) % 1.0)   # the minute hand spins 20 times
        K.count(im, 40 + cw / 2, 40 + 1230, int(20 * k), 340)
        K.write(im, 40 + cw / 2, 40 + 1520, "ساعة بدون نوم!", 130, (k - 0.95) / 0.05 if k >= 1 else 0, INK)
        return im
    return K.card_shot(make, cam=STAD_CAM)


def s_final(span):
    def make(t):
        cw, ch = K.CW, 1750
        im = M.card(cw, ch, seed=95)
        d = ImageDraw.Draw(im)
        trophy(d, 40 + cw / 2, 40 + 720, 1.5 * M.ease(t / 0.5) + 0.01)
        K.write(im, 40 + cw / 2, 40 + 1350, "النهائي", 160, (t - 0.5) / 0.4, INK)
        K.write(im, 40 + cw / 2, 40 + 1580, "٥ فبراير", 170, (t - 0.9) / 0.4, RED)
        return im
    return K.card_shot(make, cam=STAD_CAM)


def s_night(span, end=False):
    a = M.Cam(46.79, 24.77, 0.22) if not end else M.Cam(46.77, 24.76, 0.26)
    b = M.Cam(46.77, 24.76, 0.26) if not end else M.Cam(46.74, 24.75, 0.34)

    def f(t):
        cam = M.lerp_cam(a, b, M.ease(t / span))
        over, d = K.canvas()
        K.traffic(d, cam, t + (6 if end else 0))
        x, y = cam.xy(*STADIUM, SS)
        M.stroke(d, M.ring_path(x + 10, y - 60, 210, 190, seed=61), 1 if end else (t - 0.2) / 0.6, 18,
                 (60, 200, 110, 240))
        M.pin(d, x, y, 1.0, s=1.7, colour=(40, 170, 90))
        if not end:
            K.write(over, W, 2950, "إن شاء الله", 220, (t - 0.4) / 0.6, M.GOLD)
        return K.finish(K.city(True).view(cam), over)
    return f


MAKERS = [s_hook, s_numbers, s_not_all, s_cities, s_where, s_venues, s_ticket, s_group_cal,
          s_capacity, s_handshake, s_final, s_night, lambda sp: s_night(sp, end=True)]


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
