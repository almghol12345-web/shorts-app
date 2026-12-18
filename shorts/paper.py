"""The paper-map look: a printed road map on real-looking paper, with a journalist's red marker,
push pins, taped cards and handwritten notes on top. Everything is drawn from free data
(OpenStreetMap roads, Natural Earth coastlines): no AI pictures, no stock footage.

A video is a list of shots. A shot is (seconds, frame(t) -> RGB Image, caption lines).
"""
from __future__ import annotations

import json
import math
import os
import subprocess
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets" / "fonts"
MAPS = ROOT / "data" / "maps"

W, H = 1080, 1920
FPS = int(os.environ.get("PAPER_FPS", "30"))
SS = 2                                   # overlays are drawn at 2x and reduced: smooth edges

PAPER = (236, 226, 204)
INK = (46, 38, 34)
RED = (204, 36, 42)
SEA = (198, 212, 206)
NIGHT = (22, 26, 46)
GOLD = (246, 192, 92)


# ------------------------------------------------------------------ fonts ------------------
@lru_cache(maxsize=64)
def _font(name: str, size: int, weight: str = "") -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(FONTS / name), size)
    if weight:
        f.set_variation_by_name(weight)
    return f


def caption_font(size: int):
    return _font("NotoSansArabic-Black.ttf", size)


def hand_font(size: int):
    """Handwriting (Ruqaa) for marker notes. It has no thousands separator: words only."""
    return _font("ArefRuqaa-Bold.ttf", size)


def number_font(size: int):
    return _font("Changa.ttf", size, "ExtraBold")


def text(d: ImageDraw.ImageDraw, xy, s: str, fnt, fill, anchor="mm", stroke=0, stroke_fill=PAPER,
         direction="rtl"):
    d.text(xy, s, font=fnt, fill=fill, anchor=anchor, direction=direction, stroke_width=stroke,
           stroke_fill=stroke_fill)


# ------------------------------------------------------------------ geography --------------
def my(lat: float) -> float:
    """Mercator y in degrees, so one unit up equals one degree of longitude across."""
    return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))


@dataclass
class Cam:
    lon: float
    lat: float
    span: float                          # degrees of longitude across the screen

    def xy(self, lon: float, lat: float, k: float = 1.0) -> tuple[float, float]:
        s = W / self.span * k
        return W * k / 2 + (lon - self.lon) * s, H * k / 2 - (my(lat) - my(self.lat)) * s


def lerp_cam(a: Cam, b: Cam, q: float) -> Cam:
    """Zoom in log space so the move feels even."""
    return Cam(a.lon + (b.lon - a.lon) * q, a.lat + (b.lat - a.lat) * q,
               math.exp(math.log(a.span) + (math.log(b.span) - math.log(a.span)) * q))


def ease(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


class Raster:
    """A big pre-drawn map; frames are cut out of it and scaled to the screen."""

    def __init__(self, img: Image.Image, lon0: float, lon1: float, lat0: float, lat1: float):
        self.img, self.lon0, self.lon1 = img, lon0, lon1
        self.y0, self.y1 = my(lat0), my(lat1)
        self.ppd = img.width / (lon1 - lon0)

    def px(self, lon: float, lat: float) -> tuple[float, float]:
        return (lon - self.lon0) * self.ppd, (self.y1 - my(lat)) * self.ppd

    def view(self, cam: Cam) -> Image.Image:
        cx, cy = self.px(cam.lon, cam.lat)
        w = min(cam.span * self.ppd, self.img.width, self.img.height * W / H)
        h = w * H / W
        x0 = min(max(cx - w / 2, 0), self.img.width - w)
        y0 = min(max(cy - h / 2, 0), self.img.height - h)
        return self.img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + w, y0 + h))


# ------------------------------------------------------------------ paper ------------------
def paper(w: int, h: int, base=PAPER, seed: int = 1, grain: float = 1.0, folds=True) -> Image.Image:
    rng = np.random.default_rng(seed)

    def blotch(cell: int, amp: float) -> np.ndarray:
        small = rng.standard_normal((max(2, h // cell), max(2, w // cell))).astype(np.float32)
        return np.asarray(Image.fromarray(small, "F").resize((w, h), Image.BICUBIC)) * amp

    n = blotch(220, 6.0 * grain) + blotch(48, 2.6 * grain)
    n += rng.standard_normal((h, w)).astype(np.float32) * 2.0 * grain
    if folds:                                              # creases of a map folded in three
        for fx in (w * 0.5,):
            dx = np.abs(np.arange(w, dtype=np.float32) - fx)
            n += (-9 * np.exp(-(dx / 2.5) ** 2) + 4 * np.exp(-((dx - 6) / 5) ** 2))[None, :]
        for fy in (h / 3, 2 * h / 3):
            dy = np.abs(np.arange(h, dtype=np.float32) - fy)
            n += (-9 * np.exp(-(dy / 2.5) ** 2) + 4 * np.exp(-((dy - 6) / 5) ** 2))[:, None]
    out = np.empty((h, w, 3), np.uint8)
    for c in range(3):
        out[..., c] = np.clip(base[c] + n, 0, 255)
    return Image.fromarray(out, "RGB")


@lru_cache(maxsize=1)
def vignette() -> Image.Image:
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.62)) ** 2)
    a = np.clip((r - 0.7) * 160, 0, 90).astype(np.uint8)
    v = np.zeros((H, W, 4), np.uint8)
    v[..., 0], v[..., 1], v[..., 2], v[..., 3] = 40, 26, 14, a
    return Image.fromarray(v, "RGBA")


# ------------------------------------------------------------------ maps -------------------
ROAD_DAY = {  # class: [(width, colour)] drawn in order, widths in raster pixels
    "secondary": [(3, (170, 152, 130))],
    "primary": [(5, (128, 108, 90))],
    "motorway_link": [(6, (84, 64, 52)), (2, (232, 178, 96))],
    "trunk_link": [(6, (84, 64, 52)), (2, (232, 178, 96))],
    "trunk": [(12, (70, 52, 44)), (6, (232, 178, 96))],
    "motorway": [(13, (66, 48, 40)), (7, (226, 158, 70))],
}
ROAD_NIGHT = {
    "secondary": [(3, (52, 60, 96))],
    "primary": [(5, (88, 94, 140))],
    "motorway_link": [(4, GOLD)],
    "trunk_link": [(4, GOLD)],
    "trunk": [(8, (250, 206, 120))],
    "motorway": [(9, (255, 214, 130))],
}
ORDER = ["secondary", "primary", "motorway_link", "trunk_link", "trunk", "motorway"]


@lru_cache(maxsize=1)
def roads() -> list[dict]:
    return json.loads((MAPS / "riyadh_roads.json").read_text())


def city_raster(night: bool = False, ppd: int = 7200, labels: list | None = None) -> Raster:
    lon0, lon1, lat0, lat1 = 46.38, 47.02, 24.40, 25.05
    tmp = Raster(Image.new("RGB", (1, 1)), lon0, lon1, lat0, lat1)
    w = int((lon1 - lon0) * ppd)
    h = int((tmp.y1 - tmp.y0) * ppd)
    img = paper(w, h, NIGHT if night else PAPER, seed=3 if night else 2, grain=0.6 if night else 1.0)
    r = Raster(img, lon0, lon1, lat0, lat1)
    d = ImageDraw.Draw(img)
    style = ROAD_NIGHT if night else ROAD_DAY
    by = {k: [w_ for w_ in roads() if w_["k"] == k] for k in ORDER}
    passes = max(len(v) for v in style.values())
    for layer in range(passes):                            # all casings first, then all fills
        for k in ORDER:
            if layer >= len(style[k]):
                continue
            width, col = style[k][layer]
            for way in by[k]:
                pts = [r.px(lon, lat) for lon, lat in way["p"]]
                if len(pts) > 1:
                    d.line(pts, fill=col, width=width, joint="curve")
    for s, lon, lat, angle, size in labels or []:          # printed names, rotated along the road
        lab = Image.new("RGBA", (int(size * len(s) * 0.7) + 40, int(size * 1.8)), (0, 0, 0, 0))
        text(ImageDraw.Draw(lab), (lab.width / 2, lab.height / 2), s, caption_font(size),
             (200, 196, 230) if night else INK, stroke=4, stroke_fill=NIGHT if night else PAPER)
        lab = lab.rotate(angle, expand=True, resample=Image.BICUBIC)
        x, y = r.px(lon, lat)
        img.paste(lab, (int(x - lab.width / 2), int(y - lab.height / 2)), lab)
    return r


def _rings(geom: dict):
    if geom["type"] == "Polygon":
        yield from geom["coordinates"][:1]
    else:
        for poly in geom["coordinates"]:
            yield poly[0]


def region_raster(ppd: int = 100, home: str = "SAU") -> Raster:
    """The Arabian Peninsula on paper: sea wash, land, coastlines, and only the home country's border
    (no other borders are drawn)."""
    from PIL import ImageChops, ImageFilter
    lon0, lon1, lat0, lat1 = 26.0, 64.0, 2.0, 42.0
    tmp = Raster(Image.new("RGB", (1, 1)), lon0, lon1, lat0, lat1)
    w, h = int((lon1 - lon0) * ppd), int((tmp.y1 - tmp.y0) * ppd)
    sea = paper(w, h, SEA, seed=5)
    land = paper(w, h, (226, 220, 204), seed=6)
    home_paper = paper(w, h, (242, 222, 176), seed=7)
    r = Raster(sea, lon0, lon1, lat0, lat1)
    feats = json.loads((MAPS / "saudi.json").read_text())["features"]
    mask = Image.new("L", (w, h), 0)
    hmask = Image.new("L", (w, h), 0)
    for f in feats:
        for ring in _rings(f["geometry"]):
            pts = [r.px(lon, lat) for lon, lat in ring]
            ImageDraw.Draw(mask).polygon(pts, fill=255)
            if f["properties"]["a3"] == home:
                ImageDraw.Draw(hmask).polygon(pts, fill=255)
    sea.paste(land, (0, 0), mask)
    sea.paste(home_paper, (0, 0), hmask)
    wide = ImageChops.subtract(mask.filter(ImageFilter.MaxFilter(15)), mask)        # sea-side hatch band
    sea.paste(Image.new("RGB", (w, h), (160, 180, 176)), (0, 0), wide.point(lambda v: 110 if v else 0))
    coast = ImageChops.subtract(mask.filter(ImageFilter.MaxFilter(3)), mask.filter(ImageFilter.MinFilter(3)))
    sea.paste(Image.new("RGB", (w, h), (110, 98, 86)), (0, 0), coast)
    d = ImageDraw.Draw(sea)
    for f in feats:
        if f["properties"]["a3"] == home:
            for ring in _rings(f["geometry"]):
                pts = [r.px(lon, lat) for lon, lat in ring]
                d.line(pts + pts[:1], fill=INK, width=6, joint="curve")
    return r


# ------------------------------------------------------------------ marker and props -------
def wobble(points: list[tuple[float, float]], seed: int, amp: float = 3.0) -> list[tuple[float, float]]:
    """Add a hand tremor to a path, the same every frame."""
    rng = np.random.default_rng(seed)
    phase = rng.uniform(0, 6.28, 3)
    out = []
    for i, (x, y) in enumerate(points):
        u = i / max(1, len(points) - 1)
        out.append((x + amp * math.sin(9 * u + phase[0]) + amp * 0.5 * math.sin(23 * u + phase[1]),
                    y + amp * math.cos(7 * u + phase[2])))
    return out


def ring_path(cx, cy, rx, ry, seed=0, turns=1.12, n=90):
    rng = np.random.default_rng(seed)
    a0 = rng.uniform(0, 6.28)
    pts = []
    for i in range(n):
        u = i / (n - 1)
        a = a0 - turns * 2 * math.pi * u
        grow = 1 + 0.06 * u
        pts.append((cx + rx * grow * math.cos(a), cy + ry * grow * math.sin(a)))
    return wobble(pts, seed, amp=rx * 0.03)


def stroke(d: ImageDraw.ImageDraw, pts, k: float, width: float, fill=RED + (235,)):
    """A marker line revealed up to fraction k, with round ends."""
    if k <= 0 or len(pts) < 2:
        return
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    total = sum(seg) * min(1.0, k)
    out = [pts[0]]
    for i, s in enumerate(seg):
        if total <= s:
            q = total / s if s else 0
            out.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * q, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * q))
            break
        total -= s
        out.append(pts[i + 1])
    d.line(out, fill=fill, width=int(width), joint="curve")
    r = width / 2
    for x, y in (out[0], out[-1]):
        d.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def pin(d: ImageDraw.ImageDraw, x: float, y: float, drop: float, s: float = 1.0, colour=RED):
    """A push pin whose point is at (x, y); drop 0..1 animates it falling in."""
    if drop <= 0:
        return
    fall = (1 - ease(drop)) * 260 * s
    bounce = math.sin(min(1, drop * 1.6) * math.pi) * 0 if drop < 1 else 0
    yy = y - fall - bounce
    r = 22 * s
    d.ellipse((x - 16 * s, y - 6 * s, x + 26 * s, y + 8 * s), fill=(40, 26, 14, int(70 * ease(drop))))
    d.line((x, y, x + 6 * s, yy - r * 1.4), fill=(150, 150, 160, 255), width=int(5 * s))
    cx, cy = x + 8 * s, yy - r * 1.9
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(110, 16, 22, 255))
    d.ellipse((cx - r + 3 * s, cy - r + 2 * s, cx + r - 3 * s, cy + r - 5 * s), fill=colour + (255,))
    d.ellipse((cx - r * 0.5, cy - r * 0.6, cx - r * 0.1, cy - r * 0.2), fill=(255, 210, 210, 230))


def tape(w: int, h: int, seed: int = 0, colour=(238, 228, 196, 225)) -> Image.Image:
    """A strip of masking tape with torn ends."""
    rng = np.random.default_rng(seed)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    top = [(0, 0), (w, 0)]
    right = [(w - rng.uniform(0, 10), y) for y in np.linspace(0, h, 9)]
    left = [(rng.uniform(0, 10), y) for y in np.linspace(h, 0, 9)]
    d.polygon(top + right + [(w, h), (0, h)] + left, fill=colour)
    for y in (2, h - 3):
        d.line((8, y, w - 8, y), fill=(210, 198, 160, 200), width=2)
    return im


def card(w: int, h: int, seed: int = 0, colour=(246, 240, 226)) -> Image.Image:
    """A paper card with a soft shadow and two bits of tape (2x size); a fresh copy to draw on."""
    return _card(w, h, seed, colour).copy()


@lru_cache(maxsize=16)
def _card(w: int, h: int, seed: int, colour) -> Image.Image:
    pad = 40
    im = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("L", im.size, 0)
    ImageDraw.Draw(sh).rectangle((pad + 10, pad + 16, pad + w + 10, pad + h + 16), fill=90)
    from PIL import ImageFilter
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    im.paste(Image.new("RGBA", im.size, (40, 26, 14, 255)), (0, 0), sh)
    face = paper(w, h, colour, seed=seed + 11, grain=0.7, folds=False).convert("RGBA")
    im.paste(face, (pad, pad))
    for x, ang in ((pad + 30, 18), (pad + w - 150, -14)):
        t = tape(150, 46, seed + x).rotate(ang, expand=True, resample=Image.BICUBIC)
        im.alpha_composite(t, (int(x), pad - 30))
    return im


def tally(d: ImageDraw.ImageDraw, x0: float, y0: float, n: int, frac_last: float = 1.0, size: float = 70,
          per_row: int = 4, colour=RED + (240,), width: float = 9, seed: int = 0):
    """Tally marks, five to a gate, right to left like Arabic writing."""
    gw = size * 1.25
    for i in range(n):
        g, j = divmod(i, 5)
        row, col = divmod(g, per_row)
        gx = x0 - col * gw
        gy = y0 + row * size * 1.3
        k = frac_last if i == n - 1 else 1.0
        if j < 4:
            x = gx - j * size * 0.22
            pts = wobble([(x, gy), (x - 3, gy + size * 0.5), (x + 2, gy + size)], seed + i, 2)
        else:
            pts = wobble([(gx + size * 0.12, gy + size * 0.15), (gx - size * 0.45, gy + size * 0.5),
                          (gx - size * 0.95, gy + size * 0.85)], seed + i, 2)
        stroke(d, pts, k, width, colour)


# ------------------------------------------------------------------ caption ----------------
@lru_cache(maxsize=32)
def caption(line1: str, line2: str) -> Image.Image:
    """The line's words on a strip of tape at the top: ink first line, red second line."""
    f1, f2 = caption_font(54), caption_font(50)
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    w1 = probe.textlength(line1, font=f1, direction="rtl")
    w2 = probe.textlength(line2, font=f2, direction="rtl") if line2 else 0
    while max(w1, w2) > W - 160 and f1.size > 30:
        f1, f2 = caption_font(f1.size - 2), caption_font(f2.size - 2)
        w1 = probe.textlength(line1, font=f1, direction="rtl")
        w2 = probe.textlength(line2, font=f2, direction="rtl") if line2 else 0
    tw = int(max(w1, w2) + 120)
    th = 110 if not line2 else 190
    im = tape(tw, th, seed=len(line1), colour=(242, 234, 206, 240))
    d = ImageDraw.Draw(im)
    if line2:
        text(d, (tw / 2, 58), line1, f1, INK)
        text(d, (tw / 2, 134), line2, f2, RED)
    else:
        text(d, (tw / 2, th / 2 + 2), line1, f1, INK)
    return im.rotate(-1.2, expand=True, resample=Image.BICUBIC)


def put_caption(img: Image.Image, line1: str, line2: str, t: float) -> None:
    cap = caption(line1, line2)
    k = ease(t / 0.18)
    if k < 1:
        s = 1.12 - 0.12 * k
        cap = cap.resize((int(cap.width * s), int(cap.height * s)), Image.BICUBIC)
        a = cap.getchannel("A").point(lambda v: int(v * k))
        cap.putalpha(a)
    img.alpha_composite(cap, (int(W / 2 - cap.width / 2), int(150 - cap.height / 2 + 40)))


# ------------------------------------------------------------------ video ------------------
@dataclass
class Shot:
    seconds: float
    frame: Callable[[float], Image.Image]               # t -> RGBA screen image (no caption)
    line1: str = ""
    line2: str = ""
    fade_in: bool = True


def compose(shot: Shot, t: float) -> Image.Image:
    from shorts import soul
    img = soul.push_in(shot.frame(t).convert("RGBA"), t / max(shot.seconds, 0.1))
    img.alpha_composite(vignette())
    if shot.line1:
        put_caption(img, shot.line1, shot.line2, t)
    return img.convert("RGB")


def render(shots: list[Shot], out: Path, audio: Path | None = None) -> Path:
    total = sum(int(round(s.seconds * FPS)) for s in shots) / FPS
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-"]
    if audio:
        cmd += ["-i", str(audio), "-af", "loudnorm=I=-16:TP=-2:LRA=9,aresample=44100,apad",
                "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}"]
    cmd += ["-c:v", "libx264", "-preset", "fast", "-b:v", "8M", "-minrate", "8M", "-maxrate", "8M",
            "-bufsize", "16M", "-x264-params", "nal-hrd=cbr", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    last = None
    for shot in shots:
        n = int(round(shot.seconds * FPS))
        for i in range(n):
            t = i / FPS
            img = compose(shot, t)
            if last is not None and shot.fade_in and t < 0.2:          # quick cross-fade between shots
                img = Image.blend(last, img, ease(t / 0.2))
            proc.stdin.write(img.tobytes())
            if i == n - 1:
                last = img
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("paper render failed")
    print(f"[paper] wrote {out} {total:.1f}s")
    return out
