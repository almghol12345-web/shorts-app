"""The dates Short in the pixel look: one drawn beat per narration line, timed to جسار.
Detailed shaded sprites from shorts/pixel_art.py on the 270x480 grid, smooth text on top.

    python scripts/pixel_dates.py narration.json narration.m4a out.mp4
    python scripts/pixel_dates.py - - out.mp4          (no voice: 3 s per line, for checking)
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw  # noqa: E402

from shorts import pixel as P  # noqa: E402
from shorts import pixel_art as A  # noqa: E402
from shorts.cards import arabic_amount  # noqa: E402

INK = A.INK
W, H = P.GW, P.GH
CX = W // 2
TABLE = 330


def tube(img, x0, y0, x1, y1):
    """An empty glass tube (shaded across), returns the inside box."""
    d = ImageDraw.Draw(img)
    d.rectangle((x0 - 2, y0 - 2, x1 + 2, y1 + 2), fill=INK)
    w = x1 - x0
    for x in range(x0, x1 + 1):
        u = (x - x0) / max(w, 1) * 2 - 1
        k = 1 - abs(u) * 0.6
        d.line((x, y0, x, y1), fill=(int(28 + 20 * k), int(28 + 22 * k), int(60 + 36 * k)))
    for y in range(y0 + 10, y1, 16):                               # measuring ticks
        d.line((x1 - 6, y, x1, y), fill=(120, 116, 170))
    return x0 + 1, y0 + 1, x1 - 1, y1 - 1


def fill_water(img, x0, top, x1, y1, t):
    d = ImageDraw.Draw(img)
    if top >= y1:
        return
    for x in range(x0, x1 + 1):
        u = (x - x0) / max(x1 - x0, 1)
        col = A.WATER_RAMP[3] if u < 0.25 else A.WATER_RAMP[2] if u < 0.75 else A.WATER_RAMP[1]
        d.line((x, top, x, y1), fill=col)
    wave = 1 if math.sin(t * 5) > 0 else 0
    d.line((x0, top + wave, x1, top + wave), fill=A.WATER_RAMP[5])


# ---------------------------------------------------------------- beats -----------------
def b_open(img, t, span):
    A.night(img, t)
    A.table(img, TABLE)
    age = P.ease(t / max(span - 0.4, 0.5))
    A.paste(img, A.date(3), 60, TABLE - 66)
    A.paste(img, A.banana(1.7, int(round(age * 20))), 186, TABLE - 32)


def l_open(layer, t, at, span):
    days = 1 + int(29 * P.ease(t / max(span - 0.4, 0.5)))
    P.label(layer, at(CX, 140), f"يوم {arabic_amount(days)}", 24)


def b_jar(img, t, span):
    A.night(img, t)
    A.table(img, TABLE)
    A.paste(img, A.jar(2), CX, TABLE - 62)
    k = P.ease((t - 0.6) / 0.25)
    if k > 0:
        d = ImageDraw.Draw(img)
        L = int(70 * k)
        for o in range(-6, 7):
            d.line((CX - L + o, 260 - L, CX + L + o, 260 + L), fill=(150, 20, 40) if abs(o) > 4 else (240, 56, 76))
            d.line((CX + L + o, 260 - L, CX - L + o, 260 + L), fill=(150, 20, 40) if abs(o) > 4 else (240, 56, 76))


def l_jar(layer, t, at, span):
    P.label(layer, at(CX + 6, TABLE - 66), "حافظة", 11, (110, 40, 40), shade=False)


def b_water(img, t, span):
    A.night(img, t, bottom=400)
    bob = int(round(3 * math.sin(t * 3)))
    A.paste(img, A.drop(6), CX, 230 + bob)
    for k, (x, y) in enumerate(((60, 300), (210, 170), (80, 150), (200, 320))):
        A.paste(img, A.drop(2), x, y + int(round(2 * math.sin(t * 2 + k))))


def b_banana_water(img, t, span):
    A.night(img, t)
    A.table(img, TABLE)
    A.paste(img, A.banana(1.6, 0), 104, TABLE - 30)
    x0, y0, x1, y1 = tube(img, 206, 150, 238, TABLE - 4)
    fill = P.ease((t - 0.2) / 1.6) * 0.75
    fill_water(img, x0, int(y1 - (y1 - y0) * fill), x1, y1, t)


def l_banana_water(layer, t, at, span):
    fill = P.ease((t - 0.2) / 1.6) * 75
    P.label(layer, at(104, 150), f"{arabic_amount(round(fill))}٪", 30)


def b_germs(img, t, span):
    A.night(img, t, bottom=120)
    d = ImageDraw.Draw(img)
    for i, col in enumerate(((22, 70, 120), (20, 62, 108), (18, 54, 96), (16, 46, 84))):   # a pool
        d.rectangle((0, 140 + i * 60, W, H), fill=col)
    for x in range(0, W, 18):
        y = 140 + (1 if (x // 18 + int(t * 4)) % 2 else 0)
        d.line((x, y, x + 10, y), fill=A.WATER_RAMP[4])
    for k in range(6):                                                # bubbles rising
        y = 360 - ((t * 30 + k * 40) % 200)
        x = 30 + k * 42
        d.ellipse((x, y, x + 3, y + 3), outline=A.WATER_RAMP[4])
    n = min(8, 2 ** int(t / max(span / 4, 0.4)))
    spots = [(135, 250), (80, 210), (190, 290), (70, 320), (200, 200), (135, 340), (110, 180), (220, 350)]
    for k in range(n):
        x, y = spots[k]
        A.paste(img, A.germ(3, 0, int(t * 8 + k) % 6), x + int(4 * math.sin(t * 2 + k)), y + int(3 * math.cos(t * 3 + k)))


def b_date_inside(img, t, span):
    A.night(img, t)
    A.paste(img, A.date(3), 92, 250)
    x0, y0, x1, y1 = tube(img, 196, 140, 236, 350)
    k = P.ease((t - 0.2) / 1.4)
    wtop = int(y1 - (y1 - y0) * 0.21 * k)
    fill_water(img, x0, wtop, x1, y1, t)
    stop = int(wtop - (y1 - y0) * 0.66 * k)
    if wtop - 1 > stop:
        d = ImageDraw.Draw(img)
        d.rectangle((x0, stop, x1, wtop - 1), fill=(236, 236, 250))
        for yy in range(stop + 3, wtop - 4, 8):
            for xx in range(x0 + 3, x1 - 4, 9):
                d.rectangle((xx, yy, xx + 4, yy + 4), fill=(250, 250, 255), outline=(176, 176, 206))


def l_date_inside(layer, t, at, span):
    k = P.ease((t - 0.2) / 1.4)
    P.label(layer, at(216, 126), f"سكر {arabic_amount(round(66 * k))}٪", 15, (246, 246, 255))
    P.label(layer, at(216, 368), f"موية {arabic_amount(round(21 * k))}٪", 15, A.WATER_RAMP[4])


def b_question(img, t, span):
    A.night(img, t, bottom=400)
    for k, (x, y) in enumerate(((60, 330), (200, 310), (110, 360), (170, 352), (230, 370))):
        A.paste(img, A.sugar(2), x, y + int(round(3 * math.sin(t * 3 + k))))


def l_question(layer, t, at, span):
    P.label(layer, at(CX, 220), "؟", 80 + 4 * math.sin(t * 5))


SUGAR_PILE = [(196, 220), (226, 236), (198, 252), (230, 270), (204, 288), (176, 244), (180, 276), (212, 304)]


def b_pull(img, t, span):
    A.night(img, t, bottom=140)
    for x, y in SUGAR_PILE:
        A.paste(img, A.sugar(2), x, y)
    dry = P.ease((t - 0.5) / max(span - 0.7, 0.8))
    mx = 60 + 14 * P.ease(t / 0.6)
    A.paste(img, A.germ(3, int(round(dry * 10)), int(t * 8) % 6), mx, 260)
    if dry < 0.95:
        for k in range(8):                                            # water pulled out of the germ
            p = (t * 0.8 + k / 8) % 1
            x = mx + 30 + (160 - mx - 30) * p
            y = 260 + math.sin(p * math.pi * 2 + k) * 16
            A.paste(img, A.drop(1), x, y)


def b_sponge(img, t, span):
    A.night(img, t, bottom=200)
    A.table(img, TABLE)
    k = P.ease((t - 0.3) / max(span - 0.6, 0.8))
    w = int(130 - 70 * k)
    A.paste(img, A.sponge(w), CX, TABLE - 33)
    d = ImageDraw.Draw(img)
    for side in (-1, 1):                                              # a press closing in
        x = CX + side * (w // 2 + 14)
        d.rectangle((x - 8, 220, x + 8, TABLE - 2), fill=INK)
        d.rectangle((x - 7, 221, x + 7, TABLE - 3), fill=(120, 124, 150))
        d.line((x - 7 + (2 if side < 0 else 10), 221, x - 7 + (2 if side < 0 else 10), TABLE - 3), fill=(176, 180, 206))
        ax0, ax1 = sorted((x + side * 8, x + side * 44))                # the press arm
        d.rectangle((ax0, 236, ax1, 248), fill=INK)
        d.rectangle((ax0 + 1, 237, ax1 - 1, 247), fill=(100, 104, 130))
    if k < 0.95:
        for n in range(5):
            p = (t * 1.4 + n / 5) % 1
            A.paste(img, A.drop(1), CX - 24 + n * 12, TABLE + 6 + p * 60)


def b_dry(img, t, span):
    A.night(img, t)
    A.table(img, TABLE)
    A.paste(img, A.date(3), 186, TABLE - 66)
    shake = int(round(2 * math.sin(t * 18))) if (t % 1.2) < 0.4 else 0
    A.paste(img, A.germ(3, 10, 0), 74 + shake, TABLE - 26)


def b_honey(img, t, span):
    A.night(img, t)
    A.table(img, TABLE)
    A.paste(img, A.honey_jar(2), 118, TABLE - 64)
    d = ImageDraw.Draw(img)
    drip = int(8 + 22 * ((t * 0.5) % 1))
    d.rectangle((148, TABLE - 124, 154, TABLE - 124 + drip), fill=A.HONEY_RAMP[3])
    d.ellipse((147, TABLE - 126 + drip, 155, TABLE - 118 + drip), fill=A.HONEY_RAMP[3])
    A.paste(img, A.germ(3, 10, 0), 224, TABLE - 26)


def b_palm(img, t, span):
    A.night(img, t, bottom=300, seed=8)
    d = ImageDraw.Draw(img)
    d.ellipse((192, 92, 228, 128), fill=(250, 236, 180))              # crescent moon
    d.ellipse((202, 86, 238, 122), fill=(13, 12, 33))
    d.rectangle((0, 380, W, H), fill=(28, 24, 50))
    d.line((0, 380, W, 380), fill=(70, 62, 110))
    A.paste(img, A.palm(170), 46, 380 - 104)
    A.paste(img, A.palm(150), 230, 380 - 94)
    A.paste(img, A.date(3), CX, 270 + int(round(3 * math.sin(t * 2))))
    k = int(t * 4) % 6                                                 # a sparkle moving over the date
    d.point((CX - 14 + k * 4, 228 + k * 2), fill=(255, 250, 220))


BEATS = [(b_open, l_open, False), (b_jar, l_jar, True), (b_water, None, True), (b_banana_water, l_banana_water, False),
         (b_germs, None, True), (b_date_inside, l_date_inside, True), (b_question, l_question, True),
         (b_pull, None, True), (b_sponge, None, True), (b_dry, None, True), (b_honey, None, True),
         (b_palm, None, True), (b_palm, None, False)]
ZOOMS = [(1.2, 1.0), (1.0, 1.06), (1.2, 1.1), (1.0, 1.05), (1.1, 1.0), (1.0, 1.06), (1.0, 1.08),
         (1.0, 1.1), (1.08, 1.0), (1.0, 1.08), (1.0, 1.06), (1.15, 1.0), (1.0, 1.06)]


def build(headers: list, spans: list[float]) -> list:
    shots = []
    for i, span in enumerate(spans):
        beat, labels, mos = BEATS[min(i, len(BEATS) - 1)]
        h1, h2 = headers[i]
        extra = {"overlay": (lambda a, b: lambda layer, t: P.header(layer, a, b, reveal=t / 0.4))(h1, h2)}
        if labels:
            extra["labels"] = (lambda f, sp: lambda layer, t, at: f(layer, t, at, sp))(labels, span)
        shots.append(P.Shot(span, (lambda b, sp: lambda img, t, light: b(img, t, sp))(beat, span),
                            zoom=ZOOMS[min(i, len(ZOOMS) - 1)], focus=(CX, 250), mosaic_in=mos and i > 0,
                            extra=extra))
    return shots


def main() -> None:
    narr_path, audio, out = sys.argv[1], sys.argv[2], sys.argv[3]
    entry = next(e for e in json.loads((ROOT / "data" / "requests.json").read_text(encoding="utf-8"))
                 if e["topic"] == "dates never spoil")
    headers = entry["headers"] + [entry["question_header"]]
    if narr_path == "-":
        spans = [3.0] * len(headers)
        audio_path = None
    else:
        from shorts.darijat import flow_spans
        from shorts.spoken import bare_for_voice, speakable
        audio_path = Path(audio)
        lines = [bare_for_voice(speakable(l)) for l in entry["lines"] + [entry["question"]]]
        cuts = flow_spans(lines, audio_path)
        starts = [0.0] + [a for a, _ in cuts[1:]]
        ends = starts[1:] + [cuts[-1][1] + 1.0]
        spans = [b - a for a, b in zip(starts, ends)]
    P.render(build(headers, spans), Path(out), audio=audio_path)
    print("[pixel] wrote", out, f"{sum(spans):.1f}s")


if __name__ == "__main__":
    main()
