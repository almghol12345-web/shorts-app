"""Riyadh Metro Short in the paper-and-marker look: the real metro lines on the Riyadh map
(OpenStreetMap), a driverless train sketch, the three secrets on cards. One shot per narration line.

    python scripts/paper_metro.py narration.m4a out.mp4
    python scripts/paper_metro.py - out.mp4             (no voice, 3.2 s a line)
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

TOPIC = "riyadh metro driverless"
W, H, SS = M.W, M.H, M.SS
RED, INK = M.RED, M.INK
CAM = M.Cam(46.70, 24.76, 0.36)
WIDE = M.Cam(46.70, 24.77, 0.40)
CENTRE = (46.70, 24.74)


def _hex(c: str) -> tuple:
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


@lru_cache(maxsize=1)
def lines():
    """One route per line (the direction with the most track), as lists of polylines in lon/lat."""
    data = json.loads((ROOT / "data" / "maps" / "metro.json").read_text())
    best = {}
    for ln in data["lines"]:
        n = sum(len(w) for w in ln["ways"])
        if ln["ref"] not in best or n > best[ln["ref"]][0]:
            best[ln["ref"]] = (n, ln)
    return [(_hex(ln["colour"]), ln["ways"]) for _, ln in sorted(best.values(), key=lambda v: v[1]["ref"])]


@lru_cache(maxsize=1)
def tracks():
    """Every way as (colour, points in mercator, cumulative length) for moving trains."""
    out = []
    for col, ways in lines():
        for w in ways:
            p = np.array([[lon, M.my(lat)] for lon, lat in w])
            if len(p) < 2:
                continue
            seg = np.sqrt((np.diff(p, axis=0) ** 2).sum(1))
            out.append((col, p, np.concatenate([[0], np.cumsum(seg)]), float(seg.sum())))
    return out


def draw_lines(over, cam, reveal=1.0, width=14, night=False):
    layer = Image.new("RGBA", over.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for col, ways in lines():
        for w in ways:
            pts = [cam.xy(lon, lat, SS) for lon, lat in w]
            if len(pts) > 1:
                d.line(pts, fill=(255, 255, 255, 255) if night else INK + (255,), width=width + 8, joint="curve")
    for col, ways in lines():
        for w in ways:
            pts = [cam.xy(lon, lat, SS) for lon, lat in w]
            if len(pts) > 1:
                d.line(pts, fill=col + (255,), width=width, joint="curve")
    if reveal < 1:
        cx, cy = cam.xy(*CENTRE, SS)
        mask = Image.new("L", over.size, 0)
        r = 60 + 2600 * M.ease(reveal)
        ImageDraw.Draw(mask).ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
        layer.putalpha(Image.fromarray(np.minimum(np.array(layer.getchannel("A")), np.array(mask))))
    over.alpha_composite(layer)


def trains(d, cam, t, r=11):
    s = W * SS / cam.span
    cx, cy = cam.lon, M.my(cam.lat)
    for j, (col, p, cum, L) in enumerate(tracks()):
        n = max(1, int(L / 0.02))
        for i in range(n):
            u = (t * 0.012 + i * L / n + j * 0.0071) % L
            x, y = np.interp(u, cum, p[:, 0]), np.interp(u, cum, p[:, 1])
            px, py = W * SS / 2 + (x - cx) * s, H * SS / 2 - (y - cy) * s
            d.rounded_rectangle((px - r * 1.6, py - r, px + r * 1.6, py + r), r, fill=(255, 255, 255, 255),
                                outline=col + (255,), width=5)


# ------------------------------------------------------------------ sketches ---------------
def train_front(d, cx, cy, s=1.0, colour=(0, 174, 230), empty=True):
    """Front of a driverless metro car: big windscreen, the line colour, headlights, an empty seat."""
    w, h = 620 * s, 760 * s
    d.rounded_rectangle((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), int(140 * s), fill=(236, 238, 242, 255),
                        outline=INK, width=int(10 * s))
    d.rounded_rectangle((cx - w * 0.4, cy - h * 0.4, cx + w * 0.4, cy + h * 0.05), int(80 * s),
                        fill=(60, 84, 120, 255), outline=INK, width=int(8 * s))
    if empty:                                              # the empty driver's seat behind the glass
        d.rounded_rectangle((cx - 70 * s, cy - 120 * s, cx + 70 * s, cy - 10 * s), int(30 * s),
                            outline=(170, 190, 214, 255), width=int(6 * s))
        d.rectangle((cx - 90 * s, cy - 10 * s, cx + 90 * s, cy + 20 * s), outline=(170, 190, 214, 255),
                    width=int(6 * s))
    d.rectangle((cx - w / 2 + 6, cy + h * 0.12, cx + w / 2 - 6, cy + h * 0.2), fill=colour + (255,))
    for x in (cx - w * 0.3, cx + w * 0.3):
        d.ellipse((x - 40 * s, cy + h * 0.28, x + 40 * s, cy + h * 0.28 + 60 * s), fill=(255, 236, 160, 255),
                  outline=INK, width=int(6 * s))
    d.rectangle((cx - w * 0.15, cy + h * 0.3, cx + w * 0.15, cy + h * 0.36), fill=INK)


def screens(d, x0, y0, cols, rows, sw, sh, t, colours):
    for r in range(rows):
        for c in range(cols):
            x, y = x0 + c * (sw + 24), y0 + r * (sh + 24)
            d.rectangle((x, y, x + sw, y + sh), fill=(30, 36, 58, 255), outline=INK, width=6)
            col = colours[(r * cols + c) % len(colours)]
            pts = [(x + 20 + (sw - 40) * u, y + sh / 2 + math.sin(u * 5 + r + c) * sh * 0.25)
                   for u in np.linspace(0, 1, 12)]
            d.line(pts, fill=col, width=6)
            u = (t * 0.4 + (r * cols + c) * 0.17) % 1
            px, py = pts[int(u * 11)]
            d.ellipse((px - 10, py - 10, px + 10, py + 10), fill=(255, 255, 255))


def person_back(d, x, y, s=1.0):
    d.ellipse((x - 45 * s, y - 150 * s, x + 45 * s, y - 60 * s), fill=(250, 250, 250, 255), outline=INK, width=6)
    d.chord((x - 110 * s, y - 70 * s, x + 110 * s, y + 140 * s), 180, 360, fill=(250, 250, 250, 255), outline=INK,
            width=6)


# ------------------------------------------------------------------ shots ------------------
def s_hook(span):
    def f(t):
        over, d = K.canvas()
        draw_lines(over, CAM, reveal=min(1.0, t / 1.6))
        if t > 1.0:
            k = M.ease((t - 1.0) / 0.5)
            train_front(d, W, 2650 + (1 - k) * 900, 1.15)
            M.stroke(d, M.ring_path(W, 2560, 230, 150, seed=5), (t - 1.8) / 0.5, 16)
            K.write(over, W + 560, 2250, "؟", 520, (t - 2.3) / 0.4)
        return K.finish(K.city().view(CAM), over)
    return f


def s_riders(span):
    def f(t):
        over, d = K.canvas()
        draw_lines(over, CAM)
        trains(d, CAM, t)
        k = M.ease((t - 0.2) / (span * 0.7))
        K.count(over, W, 2900, int(331 * k), 380)
        K.write(over, W, 3220, "مليون راكب وأكثر", 120, (k - 0.85) / 0.15)
        return K.finish(K.city().view(CAM), over)
    return f


def s_no_hidden(span):
    def make(t):
        cw, ch = K.CW, 1750
        im = M.card(cw, ch, seed=41)
        d = ImageDraw.Draw(im)
        train_front(d, 40 + cw / 2, 40 + 760, 1.45)
        k = M.ease((t - span * 0.45) / 0.3)
        if k > 0:
            for o in (-1, 1):
                L = 520 * k
                M.stroke(d, M.wobble([(40 + cw / 2 - L, 40 + 640 - L * o * 0.6),
                                      (40 + cw / 2 + L, 40 + 640 + L * o * 0.6)], 3 + o, 4), 1, 26)
            K.write(im, 40 + cw / 2, 40 + 1500, "لا!", 260, (t - span * 0.45 - 0.3) / 0.3)
        return im
    return K.card_shot(make, cam=CAM)


def s_record(span):
    def f(t):
        cam = M.lerp_cam(CAM, WIDE, M.ease(t / span))
        over, d = K.canvas()
        draw_lines(over, cam)
        k = M.ease((t - 0.2) / (span * 0.6))
        K.count(over, W, 2850, int(176 * k), 360)
        K.write(over, W, 3160, "كيلو بدون سواق", 120, (k - 0.85) / 0.15)
        if k >= 1:                                          # a red stamp, written by hand
            x, y = W + 560, 1350
            M.stroke(d, M.ring_path(x, y, 250, 250, seed=9), (t - span * 0.6) / 0.4, 14)
            K.write(over, x, y - 40, "رقم", 110, (t - span * 0.6 - 0.2) / 0.3)
            K.write(over, x, y + 80, "عالمي", 110, (t - span * 0.6 - 0.35) / 0.3)
        return K.finish(K.city().view(cam), over)
    return f


def s_three(span):
    def make(t):
        cw, ch = K.CW, 1300
        im = M.card(cw, ch, seed=43)
        d = ImageDraw.Draw(im)
        for i in range(3):
            k = (t - 0.2 - i * 0.35) / 0.3
            if k <= 0:
                continue
            x = 40 + cw - 330 - i * 690
            d.rectangle((x - 230, 40 + 280, x + 230, 40 + 820), fill=(230, 218, 190, 255), outline=INK, width=8)
            d.polygon([(x - 230, 40 + 280), (x, 40 + 520), (x + 230, 40 + 280)], outline=INK, width=8)
            K.write(im, x, 40 + 650, arabic_amount(i + 1), 240, min(1, k), INK, font="number")
        if t > span * 0.55:
            x = 40 + cw - 330 - 2 * 690
            M.stroke(d, M.ring_path(x, 40 + 560, 330, 360, seed=12), (t - span * 0.55) / 0.4, 16)
            K.write(im, x, 40 + 1080, "الأغرب", 150, (t - span * 0.55 - 0.3) / 0.4)
        return im
    return K.card_shot(make, cam=CAM)


def s_computer(span):
    def make(t):
        cw, ch = K.CW, 1700
        im = M.card(cw, ch, seed=45)
        d = ImageDraw.Draw(im)
        x0, y0, x1, y1 = 40 + 160, 40 + 160, 40 + cw - 160, 40 + 1150
        d.rounded_rectangle((x0, y0, x1, y1), 40, fill=(30, 36, 58, 255), outline=INK, width=12)
        d.rectangle((W * 0 + 40 + cw / 2 - 90, y1, 40 + cw / 2 + 90, y1 + 180), fill=(120, 120, 130, 255),
                    outline=INK, width=8)
        d.rectangle((40 + cw / 2 - 320, y1 + 180, 40 + cw / 2 + 320, y1 + 230), fill=(120, 120, 130, 255),
                    outline=INK, width=8)
        cols = [c for c, _ in lines()]
        for i, col in enumerate(cols):                     # six lines, a train moving on each
            y = y0 + 130 + i * 150
            d.line((x0 + 120, y, x1 - 120, y), fill=col, width=14)
            for k in range(7):
                sx = x0 + 120 + (x1 - x0 - 240) * k / 6
                d.ellipse((sx - 14, y - 14, sx + 14, y + 14), fill=(255, 255, 255), outline=col, width=5)
            u = (t * 0.25 + i * 0.13) % 1
            px = x1 - 120 - (x1 - x0 - 240) * u if i % 2 else x0 + 120 + (x1 - x0 - 240) * u
            d.rounded_rectangle((px - 46, y - 26, px + 46, y + 26), 18, fill=(255, 255, 255), outline=INK, width=4)
        K.write(im, 40 + cw / 2, 40 + 1560, "يعرف وين كل مترو", 130, (t - 0.5) / 0.6)
        return im
    return K.card_shot(make, cam=CAM)


def s_control(span):
    def make(t):
        cw, ch = K.CW, 1750
        im = M.card(cw, ch, seed=47)
        d = ImageDraw.Draw(im)
        cols = [c for c, _ in lines()]
        screens(d, 40 + 150, 40 + 160, 3, 2, 530, 330, t, cols)
        d.rectangle((40 + 100, 40 + 1150, 40 + cw - 100, 40 + 1230), fill=(150, 120, 90, 255), outline=INK, width=8)
        for i in range(3):
            person_back(d, 40 + 420 + i * 600, 40 + 1300, 1.3)
        K.write(im, 40 + cw / 2, 40 + 1600, "تتابع الخطوط كلها", 120, (t - 0.6) / 0.6)
        return im
    return K.card_shot(make, cam=CAM)


def s_doors(span):
    def make(t):
        cw, ch = K.CW, 1750
        im = M.card(cw, ch, seed=49)
        d = ImageDraw.Draw(im)
        floor = 40 + 1250
        arrive = M.ease(t / (span * 0.45))
        opening = M.ease((t - span * 0.55) / 0.5)
        tx = 40 + cw / 2 + (1 - arrive) * 2200                 # the train glides in and stops
        d.rounded_rectangle((tx - 900, floor - 760, tx + 900, floor - 40), 60, fill=(236, 238, 242, 255),
                            outline=INK, width=8)
        d.rectangle((tx - 900, floor - 300, tx + 900, floor - 250), fill=(0, 174, 230, 255))
        for k in (-1, 0, 1):
            dx = tx + k * 600
            gap = 110 * opening
            d.rectangle((dx - 110 - gap, floor - 640, dx - gap, floor - 60), fill=(200, 210, 222, 255), outline=INK,
                        width=5)
            d.rectangle((dx + gap, floor - 640, dx + 110 + gap, floor - 60), fill=(200, 210, 222, 255), outline=INK,
                        width=5)
        glass = Image.new("RGBA", im.size, (0, 0, 0, 0))   # platform glass doors in front
        g = ImageDraw.Draw(glass)
        for k in (-1, 0, 1):
            dx = 40 + cw / 2 + k * 600
            gap = 130 * opening
            g.rectangle((dx - 130 - gap, floor - 820, dx - gap, floor), fill=(150, 200, 230, 110),
                        outline=(40, 80, 120, 255), width=6)
            g.rectangle((dx + gap, floor - 820, dx + 130 + gap, floor), fill=(150, 200, 230, 110),
                        outline=(40, 80, 120, 255), width=6)
        g.rectangle((40 + 60, floor - 860, 40 + cw - 60, floor - 820), fill=(90, 110, 130, 255))
        for k in range(-2, 3):                              # posts between the glass doors
            px = 40 + cw / 2 + k * 600 + (300 if k < 2 else 0)
            if k < 2:
                g.rectangle((px - 12, floor - 820, px + 12, floor), fill=(90, 110, 130, 255))
        im.alpha_composite(glass)
        d.rectangle((40, floor, 40 + cw, floor + 40), fill=INK)
        if opening > 0.95:
            K.write(im, 40 + cw / 2, 40 + 1520, "تفتح بالضبط", 140, (t - span * 0.55 - 0.5) / 0.4)
        return im
    return K.card_shot(make, cam=CAM)


def s_elevator(span):
    def make(t):
        cw, ch = K.CW, 1750
        im = M.card(cw, ch, seed=51)
        d = ImageDraw.Draw(im)
        ex, ey = 40 + 520, 40 + 820
        open_k = M.ease((t - 1.0) / 0.6)
        d.rectangle((ex - 300, ey - 600, ex + 300, ey + 500), fill=(60, 64, 80, 255), outline=INK, width=10)
        g = 280 * open_k
        d.rectangle((ex - 290, ey - 590, ex - 2 - g, ey + 490), fill=(200, 204, 214, 255), outline=INK, width=6)
        d.rectangle((ex + 2 + g, ey - 590, ex + 290, ey + 490), fill=(200, 204, 214, 255), outline=INK, width=6)
        d.rounded_rectangle((ex + 360, ey - 80, ex + 440, ey + 120), 20, fill=(214, 206, 190, 255), outline=INK,
                            width=6)
        lit = t > 0.6
        d.ellipse((ex + 375, ey - 50, ex + 425, ey), fill=RED if lit else (240, 240, 240), outline=INK, width=4)
        d.ellipse((ex + 375, ey + 40, ex + 425, ey + 90), fill=(240, 240, 240), outline=INK, width=4)
        train_front(d, 40 + 1500, 40 + 820, 0.85)
        K.write(im, 40 + 1020, 40 + 780, "مثل", 120, (t - 0.8) / 0.4, INK)
        K.write(im, 40 + cw / 2, 40 + 1560, "بس بطول ١٧٦ كيلو", 130, (t - span * 0.6) / 0.5)
        return im
    return K.card_shot(make, cam=CAM)


def s_night(span, end=False):
    a, b = (M.Cam(46.70, 24.75, 0.32), CAM) if not end else (CAM, WIDE)

    def f(t):
        cam = M.lerp_cam(a, b, M.ease(t / span))
        over, d = K.canvas()
        draw_lines(over, cam, width=16, night=True)
        trains(d, cam, t + (8 if end else 0))
        if not end:
            K.write(over, W, 2950, "ما شاء الله", 230, (t - 0.3) / 0.6, M.GOLD)
        else:
            train_front(d, W, 2700, 1.0)
        return K.finish(K.city(True).view(cam), over)
    return f


MAKERS = [s_hook, s_riders, s_no_hidden, s_record, s_three, s_computer, s_control, s_doors, s_elevator,
          s_night, lambda sp: s_night(sp, end=True)]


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
