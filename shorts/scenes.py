"""Illustrated backgrounds for the card shots, drawn in code (owner, 29 Nov: "like pictures,
not a board with numbers"). Each scene is a full 1080x1920 picture in the same flat style as
the icons; the bottom third stays calm and darker so the captions (68% of the height) read.

    scene(name, step=0) -> PIL RGB image

Draft options shown to the owner: "day" (sky, sun, skyline, dunes, a road), "rays" (a bold
sunburst poster) and "paper" (layered paper-cut hills at sunset).
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920
_CACHE: dict = {}


def _vgrad(top, bottom, h=H, w=W, stops=None) -> Image.Image:
    ramp = np.linspace(0, 1, h)[:, None, None]
    rows = (np.array(top) + (np.array(bottom) - np.array(top)) * ramp).astype(np.uint8)
    return Image.fromarray(np.repeat(rows, w, axis=1), "RGB")


def _wave(y0: float, amp: float, length: float, phase: float, step: int = 12) -> list:
    pts = [(x, y0 + amp * math.sin(x / length * 2 * math.pi + phase)
            + amp * 0.4 * math.sin(x / (length * 0.37) * 2 * math.pi + phase * 1.7))
           for x in range(0, W + step, step)]
    return pts + [(W, H), (0, H)]


def _cloud(d: ImageDraw.ImageDraw, cx: float, cy: float, s: float, fill) -> None:
    for dx, dy, r in ((-0.9, 0.15, 0.55), (-0.3, -0.2, 0.75), (0.45, -0.05, 0.65), (1.0, 0.2, 0.45)):
        d.ellipse((cx + dx * s - r * s, cy + dy * s - r * s, cx + dx * s + r * s, cy + dy * s + r * s), fill=fill)
    d.rounded_rectangle((cx - 1.4 * s, cy, cx + 1.45 * s, cy + 0.65 * s), int(0.32 * s), fill=fill)


def _day() -> Image.Image:
    img = _vgrad((96, 172, 236), (206, 232, 250))
    d = ImageDraw.Draw(img)
    for r, c in ((210, (255, 238, 190)), (160, (255, 226, 150)), (115, (255, 205, 80))):
        d.ellipse((820 - r, 360 - r, 820 + r, 360 + r), fill=c)
    _cloud(d, 260, 330, 80, (255, 255, 255))
    _cloud(d, 640, 560, 56, (240, 248, 255))
    _cloud(d, 930, 700, 44, (236, 246, 255))
    g = random.Random(4)
    x = 0
    while x < W:                                   # far skyline, soft blue
        w = g.randint(60, 120)
        h = g.randint(90, 300)
        top = 1040 - h
        d.rectangle((x, top, x + w, 1080), fill=(168, 196, 228))
        for wy in range(top + 18, 1060, 34):
            for wx in range(x + 12, x + w - 12, 26):
                d.rectangle((wx, wy, wx + 10, wy + 14), fill=(196, 216, 240))
        x += w + g.randint(4, 18)
    d.polygon(_wave(1010, 26, 760, 0.6), fill=(240, 206, 146))
    d.polygon(_wave(1060, 22, 540, 2.1), fill=(229, 184, 116))
    d.rectangle((0, 1110, W, 1290), fill=(76, 80, 88))                 # the road
    for x in range(-40, W, 180):
        d.rounded_rectangle((x, 1192, x + 100, 1206), 7, fill=(250, 250, 250))
    d.rectangle((0, 1100, W, 1112), fill=(150, 150, 156))
    img.paste(_vgrad((206, 160, 98), (150, 104, 60), h=H - 1290), (0, 1290))   # sand
    d = ImageDraw.Draw(img)
    for _ in range(140):
        sx, sy = g.uniform(0, W), g.uniform(1300, H)
        d.ellipse((sx - 3, sy - 2, sx + 3, sy + 2), fill=(176, 130, 80))
    return img


def _rays() -> Image.Image:
    img = _vgrad((255, 178, 64), (214, 92, 36))
    d = ImageDraw.Draw(img)
    cx, cy, n = 540, 820, 22
    for k in range(n):
        if k % 2:
            continue
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        d.polygon([(cx, cy), (cx + 2600 * math.cos(a0), cy + 2600 * math.sin(a0)),
                   (cx + 2600 * math.cos(a1), cy + 2600 * math.sin(a1))], fill=(255, 198, 96))
    shade = Image.new("L", (W, H), 0)                                    # calmer bottom for captions
    ImageDraw.Draw(shade).rectangle((0, 1180, W, H), fill=255)
    shade = shade.filter(ImageFilter.GaussianBlur(120))
    img = Image.composite(Image.new("RGB", (W, H), (178, 70, 30)), img, shade)
    d = ImageDraw.Draw(img)
    for r, c in ((330, (255, 244, 220)), (300, (255, 226, 160))):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=c)
    g = random.Random(9)
    colours = [(255, 255, 255), (52, 120, 230), (40, 180, 130), (240, 70, 90), (255, 230, 90)]
    for _ in range(46):
        x, y = g.uniform(30, W - 30), g.uniform(120, 1150)
        if math.hypot(x - cx, y - cy) < 360:
            continue
        c, s = g.choice(colours), g.uniform(10, 22)
        if g.random() < 0.5:
            d.ellipse((x - s / 2, y - s / 2, x + s / 2, y + s / 2), fill=c)
        else:
            a = g.uniform(0, math.pi)
            pts = [(x + s * math.cos(a + q * math.pi / 2) * (1 if q % 2 else 0.45),
                    y + s * math.sin(a + q * math.pi / 2) * (1 if q % 2 else 0.45)) for q in range(4)]
            d.polygon(pts, fill=c)
    return img


def _paper() -> Image.Image:
    img = _vgrad((255, 214, 160), (255, 150, 128))
    d = ImageDraw.Draw(img)
    for r, c in ((300, (255, 226, 176)), (240, (255, 238, 196))):
        d.ellipse((540 - r, 640 - r, 540 + r, 640 + r), fill=c)
    _cloud(d, 210, 420, 60, (255, 232, 208))
    _cloud(d, 880, 300, 50, (255, 230, 204))
    layers = [(900, 40, 900, 0.3, (244, 150, 140)), (980, 46, 700, 1.4, (214, 112, 132)),
              (1080, 40, 820, 2.6, (168, 84, 128)), (1200, 34, 620, 0.9, (118, 62, 116)),
              (1360, 28, 900, 2.0, (78, 44, 96))]
    for y0, amp, length, phase, colour in layers:
        pts = _wave(y0, amp, length, phase)
        shadow = Image.new("L", (W, H), 0)
        ImageDraw.Draw(shadow).polygon([(x, y - 14) for x, y in pts], fill=120)
        shadow = shadow.filter(ImageFilter.GaussianBlur(16))
        img = Image.composite(Image.new("RGB", (W, H), (60, 30, 60)), img, shadow)
        ImageDraw.Draw(img).polygon(pts, fill=colour)
    return img


SCENES = {"day": _day, "rays": _rays, "paper": _paper}
GROUND = {"day": 1150, "rays": 820, "paper": 1000}     # where an icon stands (its centre y)


def scene(name: str) -> Image.Image:
    if name not in _CACHE:
        _CACHE[name] = SCENES[name]()
    return _CACHE[name].copy()
