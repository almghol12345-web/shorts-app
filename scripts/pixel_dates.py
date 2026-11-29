"""The dates Short in the pixel look: one drawn beat per narration line, timed to جسار.

    python scripts/pixel_dates.py narration.json narration.mp3 out.mp4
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
from shorts.cards import arabic_amount  # noqa: E402

INK = (8, 7, 22)
W, H = P.GW, P.GH
CX = W // 2
TABLE = 158

# ---------------------------------------------------------------- sprites ---------------
DATE = ["....kk....", "...kssk...", "..kmmmmk..", ".kmhmmmmk.", ".kmhmmmmk.", "kmhmmmmdmk",
        "kmhmmmmdmk", "kmmhmmmdmk", "kmmmmmdmmk", "kmmmmmdmmk", ".kmmmmdmk.", ".kmmmmmmk.",
        "..kmmmmk..", "...kddk...", "....kk...."]
DATE_C = {"k": INK, "s": (96, 74, 40), "m": (152, 76, 38), "h": (222, 134, 74), "d": (98, 42, 22)}


def pattern(img, rows, colours, cx, cy, s=1):
    d = ImageDraw.Draw(img)
    h, w = len(rows), len(rows[0])
    x0, y0 = int(cx - w * s / 2), int(cy - h * s / 2)
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch != ".":
                d.rectangle((x0 + c * s, y0 + r * s, x0 + c * s + s - 1, y0 + r * s + s - 1), fill=colours[ch])


def date(img, cx, cy, s=2, light=None, shine=True, t=0.0):
    pattern(img, DATE, DATE_C, cx, cy, s)
    if light is not None and shine:
        light.glow(cx, cy, 10 * s, (255, 170, 90), 0.28)
        k = int(t * 3) % 4
        sx, sy = cx + (3 - k) * s, cy - 4 * s
        ImageDraw.Draw(img).point((sx, sy), fill=(255, 250, 220))


def banana(img, cx, cy, rot=0.0, age=0.0, size=1.0):
    """A banana arc; age 0 = fresh yellow, 1 = black."""
    d = ImageDraw.Draw(img)
    col = tuple(int(a + (b - a) * min(1, age * 1.4)) for a, b in zip((250, 214, 64), (120, 84, 30)))
    if age > 0.75:
        k = (age - 0.75) / 0.25
        col = tuple(int(a + (b - a) * k) for a, b in zip(col, (40, 28, 18)))
    rx, ry = 26 * size, 26 * size
    box = (cx - rx, cy - ry - 8 * size, cx + rx, cy + ry - 8 * size)
    wd = int(12 * size)
    d.arc(box, 25 + rot, 155 + rot, fill=INK, width=wd)
    d.arc((box[0] + 1, box[1] + 1, box[2] - 1, box[3] - 1), 28 + rot, 152 + rot, fill=col, width=wd - 2)
    d.arc((box[0] + 3, box[1] + 3, box[2] - 3, box[3] - 3), 40 + rot, 140 + rot, fill=tuple(min(255, c + 30) for c in col), width=2)
    ex, ey = int(cx + 22 * size), int(cy + 2 * size)
    d.rectangle((ex - 1, ey - 4, ex + 2, ey), fill=INK)
    d.point((ex, ey - 3), fill=(90, 70, 30))
    if 0.15 < age:
        n = int(age * 22)
        for k in range(n):
            a = math.radians(40 + (k * 37) % 100)
            r = (22 + (k * 7) % 5) * size
            px, py = cx + r * math.cos(a), cy - 8 * size + r * math.sin(a)
            d.rectangle((px, py, px + 1, py), fill=(70, 46, 20))


def microbe(img, cx, cy, t, scale=1.0, dry=0.0, light=None):
    """A green germ with eyes; dry 0..1 shrinks it, turns it grey-brown, eyes become X."""
    d = ImageDraw.Draw(img)
    r = max(3, int((7 - 3 * dry) * scale))
    wob = int(round(math.sin(t * 6 + cx) * (1 - dry)))
    col = tuple(int(a + (b - a) * dry) for a, b in zip((96, 224, 120), (120, 104, 76)))
    for k in range(8):                      # little hairs
        a = k * math.pi / 4 + t * 2
        x1, y1 = cx + (r + 1) * math.cos(a), cy + (r + 1) * math.sin(a)
        x2, y2 = cx + (r + 3) * math.cos(a + 0.3 * math.sin(t * 8)), cy + (r + 3) * math.sin(a)
        d.line((x1, y1, x2, y2), fill=INK if dry > 0.5 else (60, 160, 90))
    d.ellipse((cx - r - 1, cy - r - 1 + wob, cx + r + 1, cy + r + 1 - wob), fill=INK)
    d.ellipse((cx - r, cy - r + wob, cx + r, cy + r - wob), fill=col)
    d.point((cx - r // 2, cy - r // 2), fill=tuple(min(255, c + 60) for c in col))
    ey = cy - 1
    for ex in (cx - 2, cx + 2):
        if dry > 0.6:
            d.point((ex - 1, ey - 1), fill=INK); d.point((ex + 1, ey + 1), fill=INK)
            d.point((ex - 1, ey + 1), fill=INK); d.point((ex + 1, ey - 1), fill=INK)
        else:
            d.rectangle((ex - 1, ey - 1, ex, ey), fill=(250, 250, 255))
            d.point((ex, ey), fill=INK)
    if light is not None and dry < 0.5:
        light.glow(cx, cy, r * 3, (90, 230, 120), 0.18)


def drop(img, x, y, s=1, light=None):
    d = ImageDraw.Draw(img)
    d.polygon([(x, y - 3 * s), (x - 2 * s, y), (x + 2 * s, y)], fill=P.CYAN)
    d.ellipse((x - 2 * s, y - s, x + 2 * s, y + 2 * s), fill=P.CYAN)
    d.point((x - s, y), fill=(220, 255, 255))
    if light is not None:
        light.glow(x, y, 5 * s, P.CYAN, 0.3)


def sugar(img, x, y, s=2):
    d = ImageDraw.Draw(img)
    d.rectangle((x - s - 1, y - s - 1, x + s + 1, y + s + 1), fill=INK)
    d.rectangle((x - s, y - s, x + s, y + s), fill=(246, 246, 255))
    d.line((x - s, y - s, x + s, y - s), fill=(255, 255, 255))
    d.line((x + s, y - s + 1, x + s, y + s), fill=(190, 190, 214))


def table(img):
    d = ImageDraw.Draw(img)
    d.rectangle((0, TABLE, W, H), fill=(70, 44, 52))
    d.line((0, TABLE, W, TABLE), fill=(130, 88, 92))
    d.line((0, TABLE + 1, W, TABLE + 1), fill=INK)
    for y in range(TABLE + 8, H, 10):
        d.line((0, y, W, y), fill=(58, 36, 44))


def world_text(img, x, y, s, size, colour):
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    P.text(d, x, y, s, size, colour)


# ---------------------------------------------------------------- beats -----------------
def b_open(img, t, light, span):
    P.stars(img, t, top=34, bottom=90)
    table(img)
    age = P.ease(t / max(span - 0.4, 0.5))
    date(img, 36, TABLE - 24, 3, light, t=t)
    banana(img, 96, TABLE - 26, age=age, size=1.35)
    light.glow(67, 60, 26, P.VIOLET, 0.15)


def w_open(layer, t, at, span):
    days = 1 + int(29 * P.ease(t / max(span - 0.4, 0.5)))
    P.label(layer, at(CX, 66), f"يوم {arabic_amount(days)}", 15)


def b_jar(img, t, light, span):
    P.stars(img, t, top=34, bottom=90)
    table(img)
    d = ImageDraw.Draw(img)
    d.rectangle((47, 84, 88, TABLE), fill=INK)
    d.rectangle((49, 86, 86, TABLE - 1), fill=(70, 96, 130))
    d.rectangle((52, 90, 55, TABLE - 6), fill=(140, 180, 220))
    d.rectangle((45, 78, 90, 86), fill=INK)
    d.rectangle((47, 80, 88, 84), fill=(170, 60, 70))
    d.rectangle((52, 110, 83, 132), fill=(236, 226, 196), outline=INK)
    k = P.ease((t - 0.6) / 0.25)
    if k > 0:
        th = 3
        L = int(28 * k)
        for o in range(-th, th + 1):
            d.line((67 - L + o, 118 - L, 67 + L + o, 118 + L), fill=(240, 50, 70))
            d.line((67 + L + o, 118 - L, 67 - L + o, 118 + L), fill=(240, 50, 70))
        light.glow(67, 118, 30, (255, 60, 80), 0.3 * k)


def w_jar(layer, t, at, span):
    P.label(layer, at(67.5, 121), "حافظة", 9, (120, 40, 40), shade=False)


def b_water(img, t, light, span):
    P.stars(img, t, top=34, bottom=120)
    s = 3 + int(math.sin(t * 4) > 0.6)
    drop(img, CX, 112, s, light)
    light.glow(CX, 112, 40, P.CYAN, 0.25)


def b_banana_water(img, t, light, span):
    P.stars(img, t, top=34, bottom=90)
    table(img)
    banana(img, 56, 128, age=0.0, size=1.5)
    fill = P.ease((t - 0.2) / 1.6) * 0.75
    d = ImageDraw.Draw(img)
    bx0, by0, bx1, by1 = 106, 74, 120, 150          # the meter beside the banana
    d.rectangle((bx0 - 1, by0 - 1, bx1 + 1, by1 + 1), fill=INK)
    d.rectangle((bx0, by0, bx1, by1), fill=(30, 28, 60))
    top = by1 - (by1 - by0) * fill
    d.rectangle((bx0, top, bx1, by1), fill=(40, 170, 210))
    d.line((bx0, top, bx1, top), fill=(200, 252, 255))
    light.glow((bx0 + bx1) / 2, top + 6, 14, P.CYAN, 0.3)


def w_banana_water(layer, t, at, span):
    fill = P.ease((t - 0.2) / 1.6) * 75
    P.label(layer, at(54, 66), f"{arabic_amount(round(fill))}٪", 18)


def b_germs(img, t, light, span):
    d = ImageDraw.Draw(img)
    d.rectangle((0, 70, W, 178), fill=(26, 60, 96))          # a pool of water
    for x in range(0, W, 12):
        y = 70 + (1 if (x // 12 + int(t * 4)) % 2 else 0)
        d.line((x, y, x + 6, y), fill=(120, 220, 240))
    light.glow(CX, 120, 70, P.CYAN, 0.12)
    n = min(8, 2 ** int(t / max(span / 4, 0.4)))
    spots = [(67, 120), (40, 100), (95, 140), (35, 150), (100, 96), (66, 156), (60, 90), (110, 160)]
    for k in range(n):
        x, y = spots[k]
        microbe(img, x + int(3 * math.sin(t * 2 + k)), y + int(2 * math.cos(t * 3 + k)), t + k, 1.3, 0, light)


def b_date_inside(img, t, light, span):
    P.stars(img, t, top=34, bottom=90)
    pattern(img, DATE, DATE_C, CX - 22, 118, 6)
    d = ImageDraw.Draw(img)
    # inside view: a column split water / sugar
    x0, x1, y0, y1 = 88, 116, 72, 160
    d.rectangle((x0 - 1, y0 - 1, x1 + 1, y1 + 1), fill=INK)
    d.rectangle((x0, y0, x1, y1), fill=(30, 28, 60))
    k = P.ease((t - 0.2) / 1.4)
    wtop = y1 - (y1 - y0) * 0.21 * k
    d.rectangle((x0, wtop, x1, y1), fill=(40, 170, 210))
    stop = wtop - (y1 - y0) * 0.66 * k
    if wtop - 1 > stop:
        d.rectangle((x0, stop, x1, wtop - 1), fill=(236, 236, 250))
    for yy in range(int(stop) + 2, int(wtop) - 2, 6):
        for xx in range(x0 + 3, x1 - 2, 7):
            d.rectangle((xx, yy, xx + 2, yy + 2), outline=(190, 190, 214))
    light.glow((x0 + x1) / 2, (wtop + y1) / 2, 10, P.CYAN, 0.25)


def w_date_inside(layer, t, at, span):
    k = P.ease((t - 0.2) / 1.4)
    P.label(layer, at(102, 63), f"سكر {arabic_amount(round(66 * k))}٪", 10, (246, 246, 255))
    P.label(layer, at(102, 171), f"موية {arabic_amount(round(21 * k))}٪", 10, P.CYAN)


def b_question(img, t, light, span):
    P.stars(img, t, top=34, bottom=150)
    for k, (x, y) in enumerate([(36, 140), (98, 132), (58, 158), (84, 150)]):
        sugar(img, x, y + int(math.sin(t * 3 + k) * 2), 3)
    light.glow(CX, 96, 30, P.PINK, 0.3)


def w_question(layer, t, at, span):
    P.label(layer, at(CX, 96), "؟", 44 + 2 * math.sin(t * 5))


def b_pull(img, t, light, span):
    P.stars(img, t, top=34, bottom=70)
    for k, (x, y) in enumerate([(100, 100), (112, 112), (98, 124), (114, 136), (102, 148), (88, 112), (90, 136)]):
        sugar(img, x, y, 3)
    light.glow(104, 124, 26, (240, 240, 255), 0.15)
    dry = P.ease((t - 0.4) / max(span - 0.6, 0.8))
    mx = 30 + 8 * P.ease(t / 0.6)
    microbe(img, mx, 124, t, 2.0, dry, light)
    for k in range(9):                                       # water pulled out of the germ
        p = (t * 0.9 + k / 9) % 1
        if dry > 0.95:
            break
        x = mx + 14 + (86 - mx - 14) * p
        y = 124 + math.sin(p * math.pi * 2 + k) * 8
        drop(img, int(x), int(y), 1, light)


def b_sponge(img, t, light, span):
    P.stars(img, t, top=34, bottom=80)
    table(img)
    d = ImageDraw.Draw(img)
    k = P.ease((t - 0.3) / max(span - 0.6, 0.8))
    w = int(64 - 38 * k)
    x0, x1, y0, y1 = CX - w // 2, CX + w // 2, 104, TABLE - 1
    d.rectangle((x0 - 1, y0 - 1, x1 + 1, y1 + 1), fill=INK)
    d.rectangle((x0, y0, x1, y1), fill=(240, 206, 70) if k < 0.9 else (214, 186, 92))
    for yy in range(y0 + 4, y1 - 2, 8):
        for xx in range(x0 + 3, x1 - 2, 7):
            d.rectangle((xx, yy, xx + 1, yy + 1), fill=(190, 150, 40))
    for side in (-1, 1):                                       # two hands squeezing
        hx = CX + side * (w // 2 + 8)
        d.rectangle((hx - 8, 108, hx + 8, 146), fill=INK)
        d.rectangle((hx - 7, 109, hx + 7, 145), fill=(226, 184, 144))
        for fy in (118, 126, 134):
            d.line((hx - 7, fy, hx + 7, fy), fill=(180, 136, 100))
        d.rectangle((hx - 5 + (2 if side < 0 else 0), 113, hx + 3 + (2 if side < 0 else 0), 116), fill=(240, 238, 252))
    if k < 0.95:
        for n in range(4):
            p = (t * 1.6 + n / 4) % 1
            drop(img, CX - 8 + n * 5, int(y1 - 6 + p * 0), 1, None)
            drop(img, CX - 6 + n * 4, int(y1 + 2 + p * 30), 1, light)


def b_dry(img, t, light, span):
    P.stars(img, t, top=34, bottom=90)
    table(img)
    date(img, 92, TABLE - 20, 3, light, t=t)
    shake = int(round(math.sin(t * 18))) if (t % 1.2) < 0.4 else 0
    microbe(img, 38 + shake, TABLE - 14, t, 2.2, 1.0, None)


def b_honey(img, t, light, span):
    P.stars(img, t, top=34, bottom=90)
    table(img)
    d = ImageDraw.Draw(img)
    d.rectangle((44, 86, 92, TABLE), fill=INK)
    d.rectangle((46, 88, 90, TABLE - 1), fill=(210, 130, 30))
    d.rectangle((49, 92, 52, TABLE - 6), fill=(250, 190, 80))
    d.rectangle((42, 78, 94, 88), fill=INK)
    d.rectangle((44, 80, 92, 86), fill=(120, 70, 40))
    drip = int(6 + 10 * ((t * 0.5) % 1))
    d.rectangle((80, 86, 83, 86 + drip), fill=(230, 150, 40))
    light.glow(68, 122, 34, (255, 170, 60), 0.3)
    microbe(img, 114, TABLE - 12, t, 1.6, 1.0, None)


def b_palm(img, t, light, span):
    P.stars(img, t, top=34, bottom=130, seed=8)
    d = ImageDraw.Draw(img)
    d.ellipse((96, 40, 116, 60), fill=(250, 236, 180))           # crescent moon
    d.ellipse((101, 37, 121, 57), fill=P.BG)
    light.glow(104, 50, 16, (255, 240, 180), 0.25)
    d.rectangle((0, 170, W, H), fill=(30, 26, 52))
    d.line((0, 170, W, 170), fill=(70, 62, 110))
    for px, h in ((26, 92), (112, 78)):                          # palm silhouettes
        top = 170 - h
        d.rectangle((px - 2, top, px + 2, 170), fill=(52, 40, 60), outline=INK)
        for a in (-150, -120, -60, -30, -175, -5):
            r = 18
            ang = math.radians(a)
            d.line((px, top, px + r * math.cos(ang), top - r * math.sin(ang) * -0.6 + 6), fill=(46, 96, 70), width=3)
    date(img, CX, 128, 4, light, t=t)
    light.glow(CX, 128, 40, (255, 190, 110), 0.2 + 0.08 * math.sin(t * 3))


# line index -> (beat, world-text, mosaic in)
BEATS = [(b_open, w_open, False), (b_jar, w_jar, True), (b_water, None, True), (b_banana_water, w_banana_water, False),
         (b_germs, None, True), (b_date_inside, w_date_inside, True), (b_question, w_question, True),
         (b_pull, None, True), (b_sponge, None, True), (b_dry, None, True), (b_honey, None, True),
         (b_palm, None, True), (b_palm, None, False)]
ZOOMS = [(1.25, 1.0), (1.0, 1.08), (1.3, 1.15), (1.0, 1.06), (1.15, 1.0), (1.0, 1.08), (1.0, 1.1),
         (1.0, 1.12), (1.1, 1.0), (1.0, 1.1), (1.0, 1.08), (1.2, 1.0), (1.0, 1.08)]


def spans_from(narr: dict, n: int) -> list[float]:
    words, sizes = narr["words"], narr["line_sizes"]
    starts, k = [], 0
    for s in sizes:
        starts.append(words[k][1] if k < len(words) else starts[-1])
        k += s
    starts[0] = 0.0
    ends = starts[1:] + [narr["length"]]
    return [b - a for a, b in zip(starts, ends)][:n]


def build(headers: list, spans: list[float]) -> list:
    shots = []
    for i, span in enumerate(spans):
        beat, world, mos = BEATS[min(i, len(BEATS) - 1)]
        h1, h2 = headers[i]
        shots.append(P.Shot(span, (lambda b, sp: lambda img, t, light: b(img, t, light, sp))(beat, span),
                            zoom=ZOOMS[min(i, len(ZOOMS) - 1)], focus=(CX, 118), mosaic_in=mos and i > 0,
                            extra={"overlay": (lambda a, b: lambda layer, t: P.header(layer, a, b, reveal=t / 0.4))(h1, h2),
                                   **({"labels": (lambda w, sp: lambda layer, t, at: w(layer, t, at, sp))(world, span)} if world else {})}))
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
