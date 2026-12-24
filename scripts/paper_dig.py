"""Dig-through-the-Earth Short in the paper-and-marker look (24 Dec): from Riyadh straight through the
centre, out in the middle of the Pacific. Globes use Natural Earth land (data/maps/world.json); the
cut-away Earth, the car, the fall, the core, the Kola borehole and the orange are ink sketches.

    python scripts/paper_dig.py narration.m4a out.mp4
    python scripts/paper_dig.py - out.mp4          (no voice, 3.2 s a line)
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
import paper_mariana as Mar  # noqa: E402
from shorts import paper as M  # noqa: E402
from shorts import sketch as S  # noqa: E402
from shorts.cards import arabic_amount  # noqa: E402

TOPIC = "dig through earth"
W, H, SS = M.W, M.H, M.SS
RED, INK, GOLD = M.RED, M.INK, M.GOLD
RIYADH = (46.68, 24.71)
ANTI = (-133.32, -24.71)
GAMBIER = [(-134.48, -23.34), (-134.97, -23.12), (-134.92, -23.20)]
CRUST = (150, 112, 80)
MANTLE = (214, 96, 48)
MANTLE_D = (176, 64, 36)
OUTER = (246, 160, 52)
INNER = (255, 236, 160)
YEL = (255, 236, 160)

lay, halo, mix = Mar.lay, Mar.halo, Mar.mix


@lru_cache(maxsize=2)
def sheet(night: bool = False) -> Image.Image:
    return M.paper(W, H, M.NIGHT if night else M.PAPER, seed=161 if night else 160, grain=0.7 if night else 1.0)


def put_globe(over, lon0, lat0, R, cy):
    g = Mar.globe(lon0, lat0, R)
    gx, gy = W - g.width // 2, int(cy - g.height // 2)
    over.alpha_composite(g, (gx, gy))
    cx, cyy = gx + g.width / 2, gy + g.height / 2

    def at(lon, lat):
        px, py = Mar.ortho(lon, lat, lon0, lat0, R)
        return cx + px, cyy + py
    return at


def earth_cut(over, d, cx, cy, R, t, glow=True):
    """The Earth cut in half: thin crust, mantle, liquid outer core, white-hot inner core."""
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(90, 150, 200, 255))          # sea-blue rim
    rc = R * 0.985
    d.ellipse((cx - rc, cy - rc, cx + rc, cy + rc), fill=CRUST + (255,))
    rm = R * 0.96
    for i in range(10):                                                            # mantle, hotter inward
        r = rm - (rm - R * 0.55) * i / 10
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=mix(MANTLE_D, MANTLE, i / 9) + (255,))
    ro, ri = R * 0.55, R * 0.19
    d.ellipse((cx - ro, cy - ro, cx + ro, cy + ro), fill=OUTER + (255,))
    for i in range(6):                                                             # slow swirls in the liquid core
        a0 = (t * 30 + i * 60) % 360
        r = ro * (0.5 + 0.08 * i)
        d.arc((cx - r, cy - r, cx + r, cy + r), a0, a0 + 70, fill=(255, 200, 90, 255), width=8)
    d.ellipse((cx - ri, cy - ri, cx + ri, cy + ri), fill=INNER + (255,))
    if glow:
        halo(over, [(cx, cy, ri * 1.6, (255, 230, 150), 150 + 40 * math.sin(t * 3))], 12)
    for r in (R, rc, rm, ro, ri):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=INK, width=6 if r == R else 4)


def car(over, x, y, s, angle, col=(60, 120, 190)):
    im = Image.new("RGBA", (int(s * 1.2), int(s * 0.7)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    w, h = im.size
    d.rounded_rectangle((0.05 * w, 0.35 * h, 0.95 * w, 0.75 * h), int(0.1 * h), fill=col + (255,), outline=INK, width=6)
    d.polygon([(0.25 * w, 0.36 * h), (0.38 * w, 0.08 * h), (0.68 * w, 0.08 * h), (0.80 * w, 0.36 * h)], fill=col + (255,),
              outline=INK)
    d.polygon([(0.32 * w, 0.34 * h), (0.41 * w, 0.14 * h), (0.52 * w, 0.14 * h), (0.52 * w, 0.34 * h)], fill=(200, 230, 250, 255))
    d.polygon([(0.56 * w, 0.34 * h), (0.56 * w, 0.14 * h), (0.66 * w, 0.14 * h), (0.74 * w, 0.34 * h)], fill=(200, 230, 250, 255))
    for wx in (0.25 * w, 0.75 * w):
        d.ellipse((wx - 0.13 * h, 0.62 * h, wx + 0.13 * h, 0.88 * h), fill=(30, 30, 34, 255))
    im = im.rotate(angle, expand=True, resample=Image.BICUBIC)
    over.alpha_composite(im, (int(x - im.width / 2), int(y - im.height / 2)))


def clock_card(minutes: float) -> Image.Image:
    im = M.card(480, 480, seed=170)
    d = ImageDraw.Draw(im)
    cx, cy, R = 280, 280, 180
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(252, 250, 244, 255), outline=INK, width=10)
    for i in range(12):
        a = i * math.pi / 6
        d.line((cx + (R - 28) * math.sin(a), cy - (R - 28) * math.cos(a), cx + (R - 8) * math.sin(a), cy - (R - 8) * math.cos(a)),
               fill=INK, width=6)
    if minutes > 0:                                                  # the minutes gone, shaded like a pie
        d.pieslice((cx - R + 14, cy - R + 14, cx + R - 14, cy + R - 14), -90, -90 + 6 * minutes, fill=(250, 200, 190, 255))
    am = minutes / 60 * 2 * math.pi
    d.line((cx, cy, cx + 150 * math.sin(am), cy - 150 * math.cos(am)), fill=RED, width=9)
    d.line((cx, cy, cx, cy - 90), fill=INK, width=14)
    d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=INK)
    return im


def tunnel(d, cx, top, bot, k=1.0):
    y1 = top + (bot - top) * k
    d.line((cx, top, cx, y1), fill=(30, 24, 22, 255), width=34)
    for y in np.arange(top, y1, 70):
        d.line((cx, y, cx, min(y1, y + 36)), fill=RED + (255,), width=8)


def ar(n: int) -> str:
    return arabic_amount(n).replace("،", "").replace("٬", "")


# ------------------------------------------------------------------ shots ------------------
def s_hook(span):
    def f(t):
        over, d = K.canvas()
        at = put_globe(over, 45.0, 20.0, 760, 1700)
        x, y = at(*RIYADH)
        M.pin(d, x, y, (t - 0.2) / 0.5, s=1.8)
        K.write(over, x + 260, y - 90, "الرياض", 130, (t - 0.4) / 0.4, INK)
        q = M.ease((t - 0.8) / 0.8)                                  # the hole and an arrow going through
        if q > 0:
            d.ellipse((x - 40 * q, y + 30, x + 40 * q, y + 60), fill=(20, 16, 14, 255))
            arrow_pts = [(x, y + 60), (x + 30, y + 60 + 900 * q)]
            M.stroke(d, M.wobble(arrow_pts, 3, 3), 1, 18)
            ex, ey = arrow_pts[1]
            d.polygon([(ex - 50, ey - 40), (ex + 50, ey - 40), (ex, ey + 50)], fill=RED + (255,))
        K.write(over, W, 2780, "وين تطلع؟", 190, (t - span * 0.55) / 0.5)
        return K.finish(sheet(), over)
    return f


def s_myth(span):
    def f(t):
        over, d = K.canvas()
        at = put_globe(over, -97.0, 30.0, 760, 1700)
        x, y = at(-100.0, 38.0)
        K.write(over, x, y - 40, "أمريكا؟", 200, (t - 0.2) / 0.4, INK)
        q = (t - span * 0.55) / 0.35
        if q > 0:
            for o in (-1, 1):
                L = 300 * min(1, q)
                M.stroke(d, M.wobble([(x - L, y - 40 - L * 0.6 * o), (x + L, y - 40 + L * 0.6 * o)], 5 + o, 4), 1, 26)
            K.write(over, W, 2780, "لا!", 300, (q - 0.4) / 0.4)
        return K.finish(sheet(), over)
    return f


def s_ocean(span):
    def f(t):
        over, d = K.canvas()
        at = put_globe(over, -133.0, -18.0, 760, 1700)
        x, y = at(*ANTI)
        for i in range(3):                                           # splash rings where you come out
            r = ((t * 120 + i * 90) % 270) + 20
            d.ellipse((x - r, y - r * 0.5, x + r, y + r * 0.5), outline=(255, 255, 255, 255), width=5)
        M.pin(d, x, y, (t - 0.2) / 0.5, s=1.8)
        for lon, lat in GAMBIER:                                     # tiny islands (too small for the land data)
            gx, gy = at(lon, lat)
            d.ellipse((gx - 9, gy - 7, gx + 9, gy + 7), fill=(232, 214, 170, 255), outline=INK, width=3)
        gx, gy = at(*GAMBIER[1])
        q = (t - 0.9) / 0.5
        M.stroke(d, M.ring_path(gx, gy, 70, 60, seed=4), q, 12)
        K.write(over, gx - 330, gy - 110, "جزر صغيرة", 110, (q - 0.4) / 0.5, INK)
        K.write(over, W, 2780, "المحيط الهادي", 180, (t - span * 0.5) / 0.5, (40, 90, 150))
        return K.finish(sheet(), over)
    return f


def s_daynight(span):
    def f(t):
        over, d = K.canvas()
        mid = 1860
        d.rectangle((60, 640, W * 2 - 60, mid), fill=(222, 236, 244, 255), outline=INK, width=8)      # Riyadh, noon
        S.sun(d, 1700, 950, 130, t)
        S.cloud(d, 500 + 20 * t, 980, 0.9)
        for i in range(9):
            bx = 160 + i * 210
            h = [260, 420, 330, 600, 380, 300, 520, 340, 240][i]
            d.rectangle((bx, mid - 40 - h, bx + 170, mid - 40), fill=(236, 220, 190, 255), outline=INK, width=5)
            for wy in range(int(mid - 40 - h + 40), mid - 80, 70):
                d.rectangle((bx + 30, wy, bx + 70, wy + 30), fill=(150, 190, 220, 255))
                d.rectangle((bx + 100, wy, bx + 140, wy + 30), fill=(150, 190, 220, 255))
        S.palm(d, 1980, mid - 40, 360, t)
        d.rectangle((60, mid + 40, W * 2 - 60, 3060), fill=(26, 32, 60, 255), outline=INK, width=8)   # the other side, night
        d.ellipse((1560, mid + 160, 1780, mid + 380), fill=(246, 238, 206, 255))
        lyr, dl = lay()
        Mar.water(lyr, dl, mid + 700, t, bottom=3060, dark_at=3060, seed=3)
        cut = Image.new("L", lyr.size, 0)
        ImageDraw.Draw(cut).rectangle((68, mid + 48, W * 2 - 68, 3052), fill=255)
        lyr.putalpha(Image.fromarray(np.minimum(np.asarray(lyr.getchannel("A")), np.asarray(cut))))
        over.alpha_composite(lyr)
        for i in range(6):                                           # moonlight on the water
            yy = mid + 760 + i * 50
            w = 200 - i * 22 + 20 * math.sin(t * 2 + i)
            d.line((1670 - w / 2, yy, 1670 + w / 2, yy), fill=GOLD + (230,), width=8)
        K.write(over, 560, 880, "الظهر", 190, (t - 0.2) / 0.4, INK)
        K.write(over, 560, mid + 300, "ليل", 220, (t - span * 0.45) / 0.4, YEL)
        return K.finish(sheet(), over)
    return f


def s_drive(span):
    def f(t):
        over, d = K.canvas()
        cx, cy, R = W, 1820, 900
        earth_cut(over, d, cx, cy, R, t)
        top, bot = cy - R, cy + R
        k = M.ease((t - 0.3) / (span * 0.75))
        tunnel(d, cx, top, bot)
        car(over, cx, top + (bot - top) * k, 300, -90)
        km = int(12742 * k)
        K.write(over, 430, 1000, ar(km), 170, 1.0 if k > 0 else 0, RED, font="number")
        K.write(over, 430, 1170, "كيلو", 110, 1.0 if k > 0 else 0, INK)
        days = 4.42 * k
        c = M.card(420, 420, seed=171)
        dc = ImageDraw.Draw(c)
        dc.rectangle((40, 40, 460, 150), fill=RED + (255,))
        M.text(dc, (250, 96), "يوم", M.caption_font(60), (255, 250, 240))
        M.text(dc, (250, 280), arabic_amount(int(days)), M.number_font(150), INK)
        if days % 1 >= 0.4:
            M.text(dc, (250, 400), "ونص", M.caption_font(60), RED)
        c = c.rotate(5, expand=True, resample=Image.BICUBIC)
        over.alpha_composite(c, (1640, 820))
        return K.finish(sheet(), over)
    return f


def s_question(span):
    def f(t):
        over, d = K.canvas()
        ground = 1900
        d.rectangle((0, ground, W * 2, 3200), fill=CRUST + (255,))
        S.hatch(over, [(0, ground), (W * 2, ground), (W * 2, 3200), (0, 3200)], spacing=34, angle=-0.8,
                colour=(70, 50, 34, 90), width=3)
        d.line((0, ground, W * 2, ground), fill=INK, width=8)
        d.polygon([(W - 160, ground), (W + 160, ground), (W + 120, 3200), (W - 120, 3200)], fill=(18, 14, 12, 255))
        S.person(d, W - 420, ground, 900, t)
        S.sun(d, 1800, 900, 90, t)
        K.write(over, W + 450, 1250, "؟", 520, (t - 0.1) / 0.3)
        return K.finish(sheet(), over)
    return f


def s_fall(span):
    def f(t):
        over, d = K.canvas()
        cx, cy, R = W, 1820, 900
        earth_cut(over, d, cx, cy, R, t)
        top, bot = cy - R, cy + R
        tunnel(d, cx, top, bot)
        k = min(1.0, max(0.0, (t - 0.3) / (span * 0.75)))
        y = cy - R * math.cos(math.pi * k)                           # speeds up to the centre, slows to the far side
        lyr = Image.new("RGBA", (300, 700), (0, 0, 0, 0))
        S.person(ImageDraw.Draw(lyr), 150, 660, 600, t)
        lyr = lyr.rotate(180 * k, expand=True, resample=Image.BICUBIC)
        over.alpha_composite(lyr, (int(cx - lyr.width / 2), int(y - lyr.height / 2)))
        c = clock_card(38.2 * k).rotate(-5, expand=True, resample=Image.BICUBIC)
        over.alpha_composite(c, (1620, 760))
        K.write(over, 420, 1000, f"{ar(int(38 * k))} دقيقة", 140, 1.0 if k > 0 else 0, RED, font="number")
        return K.finish(sheet(), over)
    return f


def s_core(span):
    def f(t):
        over, d = K.canvas()
        cx, cy, R = W, 2000, 1500
        earth_cut(over, d, cx, cy, R, t)
        S.sun(d, 1780, 900, 150, t)
        K.write(over, 430, 900, "٦٠٠٠", 220, (t - 0.4) / 0.4, RED, font="number")
        K.write(over, 430, 1120, "درجة", 120, (t - 0.6) / 0.4, INK)
        K.write(over, 1780, 1170, "مثل الشمس", 120, (t - span * 0.5) / 0.4, INK)
        M.stroke(d, M.ring_path(cx, cy, R * 0.25, R * 0.25, seed=5), (t - 0.8) / 0.6, 18)
        return K.finish(sheet(), over)
    return f


def derrick(d, x, base, h):
    d.polygon([(x - 0.25 * h, base), (x, base - h), (x + 0.25 * h, base)], outline=INK, width=8)
    for i in range(1, 6):
        yy = base - h * i / 6
        w = 0.25 * h * (1 - i / 6)
        d.line((x - w, yy, x + w, yy), fill=INK, width=5)
        d.line((x - w, yy, x + 0.25 * h * (1 - (i - 1) / 6), base - h * (i - 1) / 6), fill=INK, width=3)
    d.rectangle((x - 0.32 * h, base - 0.06 * h, x + 0.32 * h, base), fill=(190, 60, 50, 255), outline=INK, width=5)


def s_kola(span):
    def f(t):
        over, d = K.canvas()
        ground = 1200
        d.rectangle((0, ground, W * 2, 3300), fill=CRUST + (255,))
        for i in range(5):                                           # rock layers
            yy = ground + 260 + i * 380
            d.line([(x, yy + 30 * math.sin(x / 300 + i)) for x in range(0, W * 2 + 40, 60)], fill=(110, 80, 56), width=5)
        S.hatch(over, [(0, ground), (W * 2, ground), (W * 2, 3300), (0, 3300)], spacing=40, angle=-0.8,
                colour=(70, 50, 34, 70), width=3)
        d.line((0, ground, W * 2, ground), fill=INK, width=8)
        derrick(d, 760, ground, 420)
        k = M.ease((t - 0.2) / (span * 0.6))
        y12 = ground + 160 * k                                       # 12 km: a scratch at the top...
        d.line((760, ground, 760, y12), fill=RED, width=14)
        Mar.bracket(d, 960, ground, y12, k)
        K.write(over, 1240, ground + 90, "١٢ كيلو", 140, (t - 0.6) / 0.4, RED, font="number")
        q = (t - span * 0.45) / 0.5                                  # ...of a way to the centre that runs off the page
        if q > 0:
            yend = ground + 220 + (3300 - ground - 220) * min(1.0, q)
            for yy in np.arange(ground + 220, yend, 60):
                d.line((760, yy, 760, yy + 30), fill=YEL + (255,), width=10)
            if q >= 1:
                d.polygon([(700, 3180), (820, 3180), (760, 3290)], fill=YEL + (255,))
            K.write(over, 1380, 2150, "والمركز", 150, (q - 0.4) / 0.4, YEL)
            K.write(over, 1380, 2400, "٦٣٧١ كيلو", 160, (q - 0.6) / 0.4, YEL, font="number")
        c = M.card(380, 300, seed=172)
        dc = ImageDraw.Draw(c)
        M.text(dc, (230, 150), "٢٠ سنة", M.number_font(110), RED)
        over.alpha_composite(c.rotate(-4, expand=True, resample=Image.BICUBIC), (1560, 700))
        return K.finish(sheet(), over)
    return f


def s_orange(span):
    def f(t):
        over, d = K.canvas()
        cx, cy, R = W, 1850, 760
        d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(236, 140, 40, 255), outline=INK, width=10)   # the peel
        rp = R * 0.9
        d.ellipse((cx - rp, cy - rp, cx + rp, cy + rp), fill=(250, 238, 214, 255))                     # pith
        rf = R * 0.84
        d.ellipse((cx - rf, cy - rf, cx + rf, cy + rf), fill=(250, 170, 70, 255))
        for i in range(10):                                          # segments
            a = i * math.pi / 5
            d.line((cx, cy, cx + rf * math.cos(a), cy + rf * math.sin(a)), fill=(252, 226, 190, 255), width=12)
        rng = np.random.default_rng(5)
        for i in range(60):
            a, r = rng.uniform(0, 2 * math.pi), rng.uniform(0.2, 0.8) * rf
            d.ellipse((cx + r * math.cos(a) - 6, cy + r * math.sin(a) - 14, cx + r * math.cos(a) + 6, cy + r * math.sin(a) + 14),
                      fill=(255, 196, 110, 255))
        d.ellipse((cx - 30, cy - 30, cx + 30, cy + 30), fill=(252, 236, 210, 255))
        hx, hy = cx, cy - R                                          # the "hole": a hair-thin scratch on top
        d.line((hx - 4, hy, hx + 4, hy + 2), fill=INK, width=3)
        q = M.ease((t - 0.5) / 0.6)
        if q > 0:                                                    # a lens on the scratch
            lx, ly, lr = 1660, 900, 300
            d.line((hx, hy, lx - lr * 0.7, ly + lr * 0.7), fill=INK, width=5)
            d.ellipse((lx - lr, ly - lr, lx + lr, ly + lr), fill=(252, 250, 244, 255), outline=INK, width=14)
            d.rectangle((lx - lr + 30, ly - 20, lx + lr - 30, ly + lr - 40), fill=(236, 140, 40, 255))
            d.line((lx - 40, ly - 20, lx - 40, ly - 12), fill=INK, width=4)
            K.write(over, lx, ly + 110, "قشرة", 90, q, (120, 60, 10))
            K.write(over, lx - 40, ly - 140, "حفرتنا", 90, (q - 0.3) / 0.5, RED)
        return K.finish(sheet(), over)
    return f


def s_end(span):
    def f(t):
        over, d = K.canvas()
        cx, cy, R = W, 2100, 1100
        earth_cut(over, d, cx, cy, R, t)
        S.person(d, cx, cy - R + 6, 300, t)
        halo(over, [(cx, cy - R - 60, 90, GOLD, 120)], 6)
        K.write(over, W, 860, "سبحان الله", 240, (t - 0.3) / 0.6, GOLD, font="number")
        return K.finish(sheet(True), over)
    return f


MAKERS = [s_hook, s_myth, s_ocean, s_daynight, s_drive, s_question, s_fall, s_core, s_kola, s_orange, s_end]


def build(spans, headers):
    return [M.Shot(sp, MAKERS[i](sp), *headers[i], fade_in=i > 0) for i, sp in enumerate(spans)]


def main() -> None:
    audio, out = sys.argv[1], sys.argv[2]
    entry = next(e for e in json.loads((ROOT / "data" / "requests.json").read_text()) if e["topic"] == TOPIC)
    headers = entry["headers"]
    if audio == "-":
        spans, audio_path = [3.2] * len(headers), None
    else:
        from shorts import pixel as P_
        audio_path = Path(audio)
        spans = P_.spans_for(entry, audio_path)
    M.render(build(spans, headers), Path(out), audio_path)


if __name__ == "__main__":
    main()
