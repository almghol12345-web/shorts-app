"""Hand-made feel for the paper look (owner, 18 Dec: "the style is nice, add detail, give it soul").

Applied to every frame by map_riyadh.finish and paper.compose:
  * boil     - the drawn layer wobbles a little, re-drawn every 4 frames, like hand-drawn animation
  * wash     - watercolour grain on the colours and darker, pooled edges like real ink
  * shadow   - a soft shadow under the drawings so they sit on the paper
  * props    - a coffee ring, a pencil, a paper clip and pencil doodles in the margins (day paper only)
  * push-in  - the camera creeps in through each shot
All work is uint8 OpenCV at 1x; the fields and textures are made once.
"""
from __future__ import annotations

import math
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw

W, H = 1080, 1920
BOIL_EVERY = 4            # frames per drawing pose (30 fps -> 7.5 poses a second)
BOIL_POSES = 6
BOIL_PX = 1.8
_frame = [0]


@lru_cache(maxsize=1)
def _boil_maps():
    rng = np.random.default_rng(7)
    bx, by = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    maps = []
    for _ in range(BOIL_POSES):
        gx = rng.normal(0, 1, (H // 90 + 2, W // 90 + 2)).astype(np.float32)
        gy = rng.normal(0, 1, (H // 90 + 2, W // 90 + 2)).astype(np.float32)
        dx = cv2.resize(gx, (W, H), interpolation=cv2.INTER_CUBIC) * BOIL_PX
        dy = cv2.resize(gy, (W, H), interpolation=cv2.INTER_CUBIC) * BOIL_PX
        maps.append(cv2.convertMaps(bx + dx, by + dy, cv2.CV_16SC2))
    return maps


@lru_cache(maxsize=1)
def _grain() -> np.ndarray:
    """Watercolour granulation: a multiplier around 1.0 (as float32, 3 channels)."""
    rng = np.random.default_rng(3)
    blot = cv2.resize(rng.normal(0, 1, (H // 40, W // 40)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    mid = cv2.resize(rng.normal(0, 1, (H // 6, W // 6)).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    fine = rng.normal(0, 1, (H, W)).astype(np.float32)
    g = 1.0 + 0.05 * blot + 0.03 * mid + 0.02 * fine
    return cv2.merge([g, g, g])


@lru_cache(maxsize=1)
def _props() -> Image.Image:
    """Things lying on the desk, drawn once; kept to the margins and faint."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(11)
    cx, cy, r = 40, 1180, 150                                   # a coffee ring, half off the left edge
    for k in range(3):
        rr = r - k * 6
        pts = [(cx + (rr + rng.uniform(-4, 4)) * math.cos(a), cy + (rr + rng.uniform(-4, 4)) * math.sin(a) * 0.96)
               for a in np.linspace(0, 2 * math.pi, 80)]
        d.line(pts + [pts[0]], fill=(122, 82, 40, 46 - k * 12), width=7 - k * 2, joint="curve")
    d.ellipse((cx - r * 0.8, cy - r * 0.8, cx + r * 0.8, cy + r * 0.8), fill=(140, 96, 50, 10))
    x0, y0, x1, y1 = 1150, 1555, 830, 1905                       # a pencil across the bottom-right corner
    ang = math.atan2(y1 - y0, x1 - x0)
    nx, ny = -math.sin(ang) * 15, math.cos(ang) * 15
    body = [(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)]
    d.polygon(body, fill=(236, 186, 60, 210), outline=(70, 60, 50, 200))
    tx, ty = x1 + math.cos(ang) * 55, y1 + math.sin(ang) * 55
    d.polygon([(x1 + nx, y1 + ny), (tx, ty), (x1 - nx, y1 - ny)], fill=(232, 208, 170, 220), outline=(70, 60, 50, 200))
    d.polygon([(x1 + math.cos(ang) * 40 + nx * 0.3, y1 + math.sin(ang) * 40 + ny * 0.3), (tx, ty),
               (x1 + math.cos(ang) * 40 - nx * 0.3, y1 + math.sin(ang) * 40 - ny * 0.3)], fill=(60, 60, 64, 230))
    d.line((x0 + nx * 0.2, y0 + ny * 0.2, x1 + nx * 0.2, y1 + ny * 0.2), fill=(250, 214, 110, 160), width=4)
    px, py = 1004, 34                                            # a paper clip at the top-right
    for k, (w_, h_) in enumerate(((44, 150), (30, 118))):
        d.rounded_rectangle((px - w_ / 2, py - 20 + k * 14, px + w_ / 2, py - 20 + k * 14 + h_), 22,
                            outline=(150, 154, 162, 210), width=5)
    pencil = (90, 90, 96, 70)                                    # pencil doodles in the margins
    for (sx, sy) in ((54, 640), (1022, 1010), (62, 1640)):
        pts = [(sx + 22 * math.cos(a) * (0.5 if i % 2 else 1), sy + 22 * math.sin(a) * (0.5 if i % 2 else 1))
               for i, a in enumerate(np.linspace(-math.pi / 2, 1.5 * math.pi, 11))]
        d.line(pts, fill=pencil, width=3, joint="curve")
    d.line([(990, 1280), (1040, 1300), (1020, 1340), (1060, 1360)], fill=pencil, width=3, joint="curve")
    return im


def _is_night(base: Image.Image) -> bool:
    return sum(base.convert("RGB").getpixel((W // 2, H - 40))) < 240


_DESKS: dict[int, np.ndarray] = {}


def _desk(base: Image.Image) -> np.ndarray:
    key = id(base)
    if key not in _DESKS:
        img = base.convert("RGBA")
        if not _is_night(base):
            img.alpha_composite(_props())
        _DESKS[key] = np.ascontiguousarray(np.asarray(img.convert("RGB")))
        if len(_DESKS) > 6:
            _DESKS.pop(next(iter(_DESKS)))
    return _DESKS[key]


def finish(base: Image.Image, over_1x: Image.Image) -> Image.Image:
    """Composite the drawn layer (1x RGBA) onto the paper with boil, wash and a soft shadow."""
    desk = _desk(base)
    o = np.asarray(over_1x)
    m1, m2 = _boil_maps()[(_frame[0] // BOIL_EVERY) % BOIL_POSES]
    _frame[0] += 1
    o = cv2.remap(o, m1, m2, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    a = o[:, :, 3]
    rgb = o[:, :, :3].astype(np.float32)
    edge = cv2.subtract(a, cv2.GaussianBlur(a, (0, 0), 2.4)).astype(np.float32) / 255.0
    rgb = rgb * _grain() * (1.0 - 0.45 * edge)[:, :, None]
    small = cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA)   # soft shadow, done at quarter size
    small = cv2.GaussianBlur(small, (0, 0), 2.2)
    sh = cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR)
    sh = cv2.warpAffine(sh, np.float32([[1, 0, 5], [0, 1, 8]]), (W, H))
    base_f = desk.astype(np.float32) * (1.0 - 0.17 * sh.astype(np.float32) / 255.0)[:, :, None]
    af = (a.astype(np.float32) / 255.0)[:, :, None]
    out = base_f * (1.0 - af) + rgb * af
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def push_in(img: Image.Image, q: float, amount: float = 0.035) -> Image.Image:
    """Creep the camera in: q goes 0..1 across the shot."""
    z = 1.0 + amount * max(0.0, min(1.0, q))
    if z <= 1.0001:
        return img
    m = cv2.getRotationMatrix2D((W / 2, H * 0.55), 0, z)
    arr = cv2.warpAffine(np.asarray(img), m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return Image.fromarray(arr, img.mode)
