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
