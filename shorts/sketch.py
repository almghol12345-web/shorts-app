"""Reusable ink-sketch pieces that add detail and life to the paper scenes: pencil hatching, a camel
that can walk, dunes, sun, clouds, birds, palms, little flags. All draw on the 2x overlay.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

INK = (34, 30, 28)
SAND = (214, 170, 110)
SAND_D = (186, 140, 86)
CAMEL = (196, 148, 92)
CAMEL_D = (160, 116, 70)


def hatch(over: Image.Image, poly, spacing=18, angle=-0.9, colour=(60, 50, 40, 120), width=3):
    """Pencil hatching clipped to a polygon."""
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    x0, y0, x1, y1 = int(min(xs)) - 2, int(min(ys)) - 2, int(max(xs)) + 2, int(max(ys)) + 2
    if x1 - x0 < 4 or y1 - y0 < 4:
        return
    layer = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    L = (x1 - x0) + (y1 - y0)
    c, s = math.cos(angle), math.sin(angle)
    for k in range(-L, L, spacing):
        ox, oy = (x1 - x0) / 2 + k * -s, (y1 - y0) / 2 + k * c
        ld.line((ox - c * L, oy - s * L, ox + c * L, oy + s * L), fill=colour, width=width)
    mask = Image.new("L", layer.size, 0)
    ImageDraw.Draw(mask).polygon([(x - x0, y - y0) for x, y in poly], fill=255)
    over.paste(layer, (x0, y0), Image.composite(layer, Image.new("RGBA", layer.size, (0, 0, 0, 0)), mask).split()[3])


def smooth(pts, n=2, closed=True):
    """Chaikin corner cutting: turns a rough polygon into soft curves."""
    for _ in range(n):
        out = []
        m = len(pts) if closed else len(pts) - 1
        for i in range(m):
            (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % len(pts)]
            out += [(0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1), (0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1)]
        if not closed:
            out = [pts[0]] + out + [pts[-1]]
        pts = out
    return pts


# a dromedary in side view, facing left; units: body length ~1, y negative is up, ground at y=0
_BODY = [(-0.66, -1.15), (-0.65, -1.10), (-0.58, -1.08), (-0.50, -1.06), (-0.45, -0.97), (-0.40, -0.84),
         (-0.35, -0.72), (-0.31, -0.60), (-0.22, -0.52), (0.05, -0.49), (0.28, -0.52), (0.40, -0.60),
         (0.46, -0.72), (0.45, -0.85), (0.36, -0.94), (0.24, -1.07), (0.07, -1.14), (-0.08, -1.08),
         (-0.18, -0.95), (-0.25, -0.88), (-0.30, -0.93), (-0.36, -1.08), (-0.42, -1.21), (-0.50, -1.26),
         (-0.60, -1.25)]
_HUMP = [(0.32, -0.95), (0.20, -1.07), (0.06, -1.13), (-0.07, -1.07), (-0.17, -0.93), (0.0, -0.86), (0.2, -0.88)]
_BELLY = [(-0.30, -0.56), (-0.18, -0.49), (0.08, -0.47), (0.30, -0.51), (0.40, -0.60), (0.1, -0.62), (-0.2, -0.62)]
_LEGS = [(-0.27, -0.56, -0.30), (-0.19, -0.52, -0.17), (0.29, -0.54, 0.31), (0.38, -0.60, 0.42)]


def camel(over: Image.Image, x: float, base: float, s: float, t: float = 0.0, walk: bool = False, facing: int = -1,
          colour=CAMEL, night: bool = False, hump_cut: float = 0.0):
    """Draw a camel; s = pixels per body unit (~ body length). facing -1 looks left, +1 right.
    walk swings the legs with t. hump_cut (0..1) opens the hump to show the fat inside."""
    d = ImageDraw.Draw(over)
    line = (230, 200, 120) if night else INK
    fx = -1 if facing > 0 else 1

    def P(u, v):
        return (x + fx * u * s, base + v * s)

    for i, (u0, v0, u1) in enumerate(_LEGS):                     # legs first, behind the body: tapered, with knees
        ph = t * 5.0 + (0 if i in (0, 3) else math.pi)
        sw = 0.05 * math.sin(ph) if walk else 0.0
        far = i in (1, 2)
        w0, w1, w2 = 0.075, 0.042, 0.032
        top, knee, foot = (u0, v0 - 0.10), ((u0 + u1) / 2 + sw, -0.30), (u1 + sw * 1.6, -0.02)
        left = [P(top[0] - w0 / 2, top[1]), P(knee[0] - w1 / 2 - 0.006, knee[1]), P(foot[0] - w2 / 2, foot[1])]
        right = [P(foot[0] + w2 / 2, foot[1]), P(knee[0] + w1 / 2 + 0.006, knee[1]), P(top[0] + w0 / 2, top[1])]
        leg = smooth(left + right, 1)
        d.polygon(leg, fill=((CAMEL_D if far else colour) + (255,)))
        d.line(leg + [leg[0]], fill=line, width=max(2, int(0.007 * s)), joint="curve")
        kx, ky = P(knee[0], knee[1])
        d.arc((kx - 0.03 * s, ky - 0.02 * s, kx + 0.03 * s, ky + 0.02 * s), 200, 340, fill=line, width=max(2, int(0.004 * s)))
        fx_, fy_ = P(foot[0], 0.0)
        d.ellipse((fx_ - 0.05 * s, fy_ - 0.028 * s, fx_ + 0.05 * s, fy_ + 0.008 * s), fill=(110, 80, 50, 255), outline=line,
                  width=max(2, int(0.005 * s)))
    body = smooth([P(u, v) for u, v in _BODY], 2)
    d.polygon(body, fill=colour + (255,))
    hatch(over, smooth([P(u, v) for u, v in ((-0.36, -1.0), (-0.30, -0.92), (-0.25, -0.88), (-0.30, -0.70),
                                              (-0.36, -0.75))], 1),
          spacing=max(8, int(0.02 * s)), colour=(90, 60, 30, 90), width=max(2, int(0.004 * s)))
    hatch(over, [P(u, v) for u, v in _BELLY], spacing=max(8, int(0.022 * s)), colour=(90, 60, 30, 110),
          width=max(2, int(0.005 * s)))
    if hump_cut > 0:
        hp = [P(u, v) for u, v in _HUMP]
        d.polygon(hp, fill=(250, 226, 150, int(255 * hump_cut)))
        for k in range(int(14 * hump_cut)):                       # fat cells
            u = -0.12 + (k % 7) * 0.06
            v = -0.98 - (k // 7) * 0.06
            r = 0.022 * s
            cx, cy = P(u, v)
            d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(220, 180, 80, 255), width=max(2, int(0.005 * s)))
    d.line(body + [body[0]], fill=line, width=max(3, int(0.01 * s)), joint="curve")
    for k in range(9):                                              # a few fur strokes on the hump and neck
        u, v = [(0.15, -1.06), (0.05, -1.09), (-0.05, -1.04), (0.25, -0.99), (-0.32, -0.98), (-0.37, -1.09),
                (-0.40, -1.15), (0.33, -0.90), (-0.12, -1.0)][k]
        a0, b0 = P(u, v)
        d.line((a0, b0, a0 + fx * 0.02 * s, b0 + 0.025 * s), fill=line, width=max(2, int(0.004 * s)))
    ex, ey = P(-0.555, -1.205)
    d.ellipse((ex - 0.012 * s, ey - 0.012 * s, ex + 0.012 * s, ey + 0.012 * s), fill=line)
    ax, ay = P(-0.47, -1.26)
    d.polygon([P(-0.46, -1.235), P(-0.47, -1.29), P(-0.49, -1.24)], fill=colour + (255,), outline=line)
    nx, ny = P(-0.625, -1.165)
    d.line((nx, ny, nx + fx * 0.015 * s, ny + 0.01 * s), fill=line, width=max(2, int(0.006 * s)))
    tail = [P(0.445, -0.78), P(0.47, -0.66), P(0.46, -0.58)]
    d.line(tail, fill=line, width=max(2, int(0.008 * s)), joint="curve")


def dunes(d, base: float, width: float = 2160, layers=((140, SAND), (100, SAND_D)), seed: int = 0, t: float = 0.0):
    for k, (amp, col) in enumerate(layers):
        pts = [(x, base + k * 110 - amp * (0.5 + 0.5 * math.sin(x / (240 + 40 * k) + k * 2 + seed)))
               for x in range(-40, int(width) + 80, 40)]
        d.polygon(pts + [(width + 80, base + 900), (-40, base + 900)], fill=col + (255,))
        d.line(pts, fill=INK, width=5, joint="curve")
        for j in range(0, len(pts) - 1, 3):                         # wind ripples on the sand
            x, y = pts[j]
            d.arc((x - 50, y + 40, x + 50, y + 70), 200, 340, fill=(150, 110, 60, 150), width=3)


def sun(d, x: float, y: float, r: float, t: float = 0.0, colour=(250, 196, 70)):
    for i in range(14):
        a = i * math.pi / 7 + t * 0.3
        d.line((x + r * 1.25 * math.cos(a), y + r * 1.25 * math.sin(a), x + r * 1.6 * math.cos(a),
                y + r * 1.6 * math.sin(a)), fill=colour + (255,), width=9)
    d.ellipse((x - r, y - r, x + r, y + r), fill=colour + (255,), outline=INK, width=6)


def cloud(d, x: float, y: float, s: float = 1.0, colour=(250, 250, 248)):
    for dx, dy, r in ((-80, 10, 60), (-20, -20, 80), (60, 0, 65), (110, 20, 45)):
        d.ellipse((x + (dx - r) * s, y + (dy - r) * s, x + (dx + r) * s, y + (dy + r) * s), fill=colour + (255,))
    d.arc((x - 150 * s, y - 110 * s, x + 170 * s, y + 90 * s), 190, 350, fill=INK, width=4)
    d.line((x - 140 * s, y + 70 * s, x + 160 * s, y + 70 * s), fill=INK, width=4)


def birds(d, x: float, y: float, t: float, n: int = 3, s: float = 1.0):
    for i in range(n):
        bx = x + i * 90 * s + 40 * math.sin(t * 0.7 + i)
        by = y + (i % 2) * 40 * s + 10 * math.sin(t * 1.3 + i * 2)
        flap = 14 * s * math.sin(t * 8 + i)
        d.line((bx - 30 * s, by - flap, bx, by), fill=INK, width=4)
        d.line((bx, by, bx + 30 * s, by - flap), fill=INK, width=4)


def palm(d, x: float, base: float, h: float, t: float = 0.0):
    sway = 10 * math.sin(t * 1.2)
    top = (x + sway, base - h)
    d.line([(x, base), (x + sway * 0.4, base - h * 0.5), top], fill=(130, 96, 60, 255), width=int(h * 0.06), joint="curve")
    for k in range(int(h * 0.06 / 6)):
        y = base - k * 26
        d.line((x - h * 0.03, y, x + h * 0.03, y - 8), fill=INK, width=2)
    for i in range(7):
        a = -math.pi + i * math.pi / 6 + 0.1 * math.sin(t + i)
        L = h * 0.42
        pts = [top, (top[0] + L * 0.5 * math.cos(a), top[1] + L * 0.5 * math.sin(a) - 20),
               (top[0] + L * math.cos(a), top[1] + L * math.sin(a) + 30)]
        d.line(pts, fill=(70, 130, 70, 255), width=int(h * 0.035), joint="curve")
        d.line(pts, fill=INK, width=2)


def flag(d, x: float, base: float, h: float, t: float, colour=(40, 140, 80)):
    d.line((x, base, x, base - h), fill=INK, width=6)
    wave = [(x + i * 14, base - h + 6 * math.sin(t * 4 + i * 0.6)) for i in range(9)]
    low = [(px, py + h * 0.28) for px, py in reversed(wave)]
    d.polygon(wave + low, fill=colour + (255,), outline=INK)


# ------------------------------------------------------------------ sea pieces (Red Sea, 20 Dec) ---
SEA_B = (104, 172, 216)                  # sky-blue water
SEA_D = (66, 128, 186)                   # deeper band
SEA_N = (34, 44, 78)                     # water at night
WOOD = (150, 100, 60)


def sea(d, top: float, t: float, width: float = 2160, bottom: float = 3840, colour=SEA_B, deep=SEA_D,
        night: bool = False, seed: int = 0):
    """Moving water from `top` down: a wavy surface line, a deeper band, little wave marks and glints."""
    line = (200, 190, 150) if night else INK
    pts = [(x, top + 12 * math.sin(x / 95 + t * 1.6 + seed)) for x in range(-40, int(width) + 80, 30)]
    d.polygon(pts + [(width + 80, bottom), (-40, bottom)], fill=colour + (255,))
    pts2 = [(x, top + 520 + 18 * math.sin(x / 150 - t * 1.1 + seed)) for x in range(-40, int(width) + 80, 30)]
    d.polygon(pts2 + [(width + 80, bottom), (-40, bottom)], fill=deep + (255,))
    d.line(pts, fill=line, width=5, joint="curve")
    rng = np.random.default_rng(40 + seed)
    for i in range(34):                                        # wave marks drifting sideways
        x0, y0 = rng.uniform(0, width), rng.uniform(top + 60, min(bottom, top + 1500))
        x = (x0 + t * (25 + 10 * (i % 3))) % (width + 160) - 80
        w = rng.uniform(40, 80)
        d.arc((x - w, y0 - 14, x + w, y0 + 14), 200, 340, fill=line + (150,), width=4)
    for i in range(10):                                        # glints
        x0, y0 = rng.uniform(0, width), rng.uniform(top + 40, top + 900)
        a = int(200 * max(0.0, math.sin(t * 2.2 + i * 1.7)))
        if a:
            d.line((x0 - 22, y0, x0 + 22, y0), fill=(255, 255, 250, a), width=5)


def dhow(over, x: float, y: float, s: float, t: float = 0.0, facing: int = -1):
    """A wooden boat with a triangular sail, bobbing; y is the waterline, s ~ hull length in px."""
    d = ImageDraw.Draw(over)
    y = y + 0.025 * s * math.sin(t * 2.0)
    fx = 1 if facing > 0 else -1

    def P(u, v):
        return (x + fx * u * s, y + v * s)

    hull = smooth([P(-0.55, -0.16), P(-0.40, 0.02), P(0.35, 0.04), P(0.55, -0.20), P(0.48, -0.10),
                   P(-0.45, -0.08)], 2)
    d.polygon(hull, fill=WOOD + (255,))
    hatch(over, hull, spacing=max(8, int(0.03 * s)), angle=0.0, colour=(70, 40, 20, 110), width=max(2, int(0.006 * s)))
    d.line(hull + [hull[0]], fill=INK, width=max(3, int(0.012 * s)), joint="curve")
    mx, my_ = P(0.0, -0.08)
    tx, ty = P(0.0, -0.80)
    flap = 0.03 * math.sin(t * 1.5)
    A, B, C = P(-0.50, -0.98), P(0.42, -0.36), P(0.10 + flap, -0.14)     # lateen sail under a slanted yard
    d.polygon([A, B, C], fill=(248, 240, 222, 255))
    for k in range(1, 4):                                      # sail seams, from the yard to the foot
        q = k / 4
        top = (A[0] + (B[0] - A[0]) * q, A[1] + (B[1] - A[1]) * q)
        bot = (A[0] + (C[0] - A[0]) * q, A[1] + (C[1] - A[1]) * q)
        d.line((top, (bot[0] + (C[0] - bot[0]) * q, bot[1] + (C[1] - bot[1]) * q)), fill=(200, 182, 150, 255),
               width=max(2, int(0.005 * s)))
    d.line([A, C, B], fill=INK, width=max(3, int(0.008 * s)), joint="curve")
    d.line((mx, my_, tx, ty), fill=INK, width=max(3, int(0.016 * s)))
    d.line((A, B), fill=(110, 70, 40), width=max(4, int(0.016 * s)))                    # the yard
    d.line((A, B), fill=INK, width=max(2, int(0.005 * s)))


def fish(d, x: float, y: float, s: float, t: float = 0.0, colour=(240, 150, 60), facing: int = -1):
    fx = 1 if facing > 0 else -1
    wig = 0.15 * math.sin(t * 7 + x)
    body = (x - 0.5 * s, y - 0.22 * s, x + 0.5 * s, y + 0.22 * s)
    tail = [(x - fx * 0.45 * s, y), (x - fx * 0.85 * s, y - (0.28 - wig) * s), (x - fx * 0.85 * s, y + (0.28 + wig) * s)]
    d.polygon(tail, fill=colour + (255,), outline=INK)
    d.ellipse(body, fill=colour + (255,), outline=INK, width=max(2, int(0.05 * s)))
    d.line((x + fx * 0.05 * s, y - 0.2 * s, x + fx * 0.05 * s, y + 0.2 * s), fill=INK, width=max(2, int(0.03 * s)))
    ex = x + fx * 0.3 * s
    d.ellipse((ex - 0.06 * s, y - 0.1 * s, ex + 0.06 * s, y + 0.02 * s), fill=INK)


def person(d, x: float, base: float, h: float, t: float = 0.0, night: bool = False):
    """A man in a white thobe and red-checked ghutra, front view, sketched; h = height in px."""
    line = (200, 190, 150) if night else INK
    head = h * 0.13
    hy = base - h + head
    body = [(x - h * 0.12, base - h * 0.80), (x + h * 0.12, base - h * 0.80), (x + h * 0.16, base - 6),
            (x - h * 0.16, base - 6)]
    d.polygon(body, fill=(250, 250, 248, 255), outline=line)
    d.line((x, base - h * 0.78, x, base - h * 0.55), fill=(200, 200, 196), width=3)
    for side in (-1, 1):                                       # arms
        sw = 0.02 * h * math.sin(t * 1.5 + side)
        d.line((x + side * h * 0.12, base - h * 0.78, x + side * (h * 0.17 + sw), base - h * 0.42), fill=line, width=max(3, int(h * 0.012)))
    gh = [(x - head * 1.0, hy - head * 0.2), (x, hy - head * 1.25), (x + head * 1.0, hy - head * 0.2),
          (x + head * 1.25, base - h * 0.74), (x + head * 0.6, base - h * 0.78), (x + head * 0.7, hy + head * 0.2),
          (x - head * 0.7, hy + head * 0.2), (x - head * 0.6, base - h * 0.78), (x - head * 1.25, base - h * 0.74)]
    d.polygon(gh, fill=(246, 236, 236, 255), outline=line)
    d.ellipse((x - head * 0.75, hy - head, x + head * 0.75, hy + head * 0.8), fill=(214, 170, 130, 255), outline=line, width=3)
    d.chord((x - head * 0.8, hy - head * 1.1, x + head * 0.8, hy - head * 0.1), 180, 360, fill=(246, 236, 236, 255), outline=line)
    for k in range(-3, 4):                                     # red checks on the ghutra
        d.line((x + k * head * 0.28, hy - head * 1.0, x + k * head * 0.36, hy + head * 0.1), fill=(200, 50, 50, 200), width=3)
    d.arc((x - head * 0.95, hy - head * 1.05, x + head * 0.95, hy - head * 0.45), 190, 350, fill=(20, 20, 20), width=max(4, int(h * 0.02)))
    d.ellipse((x - head * 0.3, hy - head * 0.05, x - head * 0.14, hy + head * 0.1), fill=line)
    d.ellipse((x + head * 0.14, hy - head * 0.05, x + head * 0.3, hy + head * 0.1), fill=line)
