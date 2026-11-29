"""Pixel-art motion graphics (owner, 29 Nov: "the drawing, the design and the motion of the
reference video, only the topic changes").

The grammar taken from the owner's reference, none of its drawings: everything is drawn on a
small 216x384 grid with no smoothing and blown up 5x, on a dark navy night with neon light
(cyan, pink, violet) that glows in dithered steps; a bordered box at the top carries the line
(white, then a yellow second line); big pink pixel numbers; a slow camera zoom; scene changes
dissolve through big mosaic blocks. Each shot draws the MECHANISM being explained.

    Shot(seconds, draw)       draw(img, t, light) paints one low-res frame at time t
    render(shots, out)        writes the mp4 (30 fps, 1080x1920)
"""
import math
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image, ImageDraw, ImageFont

GW, GH, SCALE = 135, 240, 8          # big, even pixels: crisp on phones and after YouTube
TW, TH, TSCALE = 270, 480, 4         # the text layer: finer grid so Arabic reads, still pixel
FPS = 30
FONT = Path(__file__).resolve().parent.parent / "assets" / "fonts" / "NotoSansArabic-Black.ttf"

BG = (12, 11, 29)
GRID = (28, 26, 56)
BOX, BOX_EDGE = (15, 14, 36), (91, 85, 181)
WHITE, YELLOW, PINK = (238, 236, 250), (245, 211, 107), (255, 138, 216)
CYAN, VIOLET, BLUE = (90, 222, 232), (150, 120, 255), (90, 120, 255)

_FONTS: dict = {}


def font(size: int) -> ImageFont.FreeTypeFont:
    if size not in _FONTS:
        _FONTS[size] = ImageFont.truetype(str(FONT), size)
    return _FONTS[size]


def ease(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


class Light:
    """Additive neon light, quantised in dithered steps so it glows like pixel art."""

    def __init__(self):
        self.acc = np.zeros((GH, GW, 3), np.float32)
        yy, xx = np.mgrid[0:GH, 0:GW]
        self._yy, self._xx = yy.astype(np.float32), xx.astype(np.float32)

    def glow(self, x: float, y: float, r: float, colour, strength: float = 1.0) -> None:
        if r <= 0 or strength <= 0:
            return
        d2 = (self._xx - x) ** 2 + (self._yy - y) ** 2
        fall = np.exp(-d2 / (2 * (r / 2.2) ** 2)) * strength
        self.acc += fall[..., None] * (np.array(colour, np.float32) / 255.0)[None, None, :]

    def apply(self, img: Image.Image, levels: int = 5) -> Image.Image:
        a = np.clip(self.acc, 0, 1.2)
        q = np.floor(a * levels + 0.3) / levels          # clean bands of light, no speckle
        base = np.asarray(img, np.float32)
        out = np.clip(base + q * 210, 0, 255).astype(np.uint8)
        return Image.fromarray(out, "RGB")


def text(d: ImageDraw.ImageDraw, x: float, y: float, s: str, size: int, fill) -> None:
    d.text((x, y), s, font=font(size), fill=fill, anchor="mm", direction="rtl", language="ar")


def header(img: Image.Image, line1: str, line2: str = "", reveal: float = 1.0) -> None:
    """The box at the top, drawn on the TEXT layer (TW x TH)."""
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    w = 250
    h = 44 if line2 else 28
    top = 18
    box_w = int(w * ease(reveal / 0.6)) if reveal < 0.6 else w
    if box_w < 6:
        return
    x0 = TW // 2 - box_w // 2
    d.rectangle((x0, top, x0 + box_w, top + h), fill=BOX, outline=BOX_EDGE)
    d.rectangle((x0 + 1, top + 1, x0 + box_w - 1, top + h - 1), outline=(40, 37, 90))
    if reveal > 0.35:
        size = 17
        while font(size).getlength(line1) > w - 16 and size > 12:
            size -= 1
        text(d, TW / 2, top + (13 if line2 else 14), line1, size, WHITE)
        if line2:
            size2 = 17
            while font(size2).getlength(line2) > w - 16 and size2 > 12:
                size2 -= 1
            text(d, TW / 2, top + 32, line2, size2, YELLOW)


def big_number(img: Image.Image, x: float, y: float, s: str, size: int = 34, colour=PINK) -> None:
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    shade = tuple(int(c * 0.45) for c in colour)
    text(d, x + 1, y + 2, s, size, shade)
    text(d, x, y, s, size, colour)


def stars(img: Image.Image, t: float, seed: int = 3, top: int = 50, bottom: int = 120) -> None:
    g = np.random.default_rng(seed)
    px = img.load()
    for _ in range(26):
        x, y = int(g.uniform(2, GW - 2)), int(g.uniform(top, bottom))
        tw = 0.5 + 0.5 * math.sin(t * g.uniform(1.5, 4) + g.uniform(0, 6))
        c = int(60 + 120 * tw)
        px[x, y] = (c, c, min(255, c + 40))


def mosaic(img: Image.Image, block: int) -> Image.Image:
    if block <= 1:
        return img
    small = img.resize((max(1, GW // block), max(1, GH // block)), Image.BOX)
    return small.resize((GW, GH), Image.NEAREST)


@dataclass
class Shot:
    seconds: float
    draw: Callable[[Image.Image, float, Light], None]
    zoom: tuple = (1.0, 1.0)            # camera zoom from -> to over the shot
    focus: tuple = (GW / 2, GH / 2)     # point the camera zooms on (grid units)
    mosaic_in: bool = False             # arrive through big mosaic blocks
    extra: dict = field(default_factory=dict)


def _camera(frame: Image.Image, zoom: float, focus) -> Image.Image:
    """Zoom happens on the small grid, so the screen keeps one even 6x6 pixel everywhere."""
    if abs(zoom - 1.0) > 1e-3:
        cw, ch = GW / zoom, GH / zoom
        x0 = min(max(focus[0] - cw / 2, 0), GW - cw)
        y0 = min(max(focus[1] - ch / 2, 0), GH - ch)
        frame = frame.resize((GW, GH), Image.NEAREST, box=(x0, y0, x0 + cw, y0 + ch))
    return frame.resize((GW * SCALE, GH * SCALE), Image.NEAREST)


def frame_at(shot: Shot, t: float) -> Image.Image:
    img = Image.new("RGB", (GW, GH), BG)
    light = Light()
    shot.draw(img, t, light)
    img = light.apply(img)
    if shot.extra.get("world"):            # crisp things that live in the scene (numbers, labels)
        shot.extra["world"](img, t)
    p = t / max(shot.seconds, 1e-3)
    z = shot.zoom[0] + (shot.zoom[1] - shot.zoom[0]) * (0.5 - 0.5 * math.cos(math.pi * min(1, p)))
    big = _camera(img, z, shot.focus)
    if shot.extra.get("overlay"):          # the header box: fixed on screen, the camera never moves it
        layer = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
        shot.extra["overlay"](layer, t)
        big = big.convert("RGBA")
        big.alpha_composite(layer.resize(big.size, Image.NEAREST))
        big = big.convert("RGB")
    if shot.mosaic_in and t < 0.35:
        small = big.resize((GW, GH), Image.BOX)
        big = mosaic(small, int(2 + (1 - t / 0.35) * 22)).resize(big.size, Image.NEAREST)
    return big


def render(shots: list[Shot], out: Path, audio: Path | None = None) -> Path:
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{GW * SCALE}x{GH * SCALE}", "-r", str(FPS), "-i", "-"]
    if audio:
        total = sum(int(round(sh.seconds * FPS)) for sh in shots) / FPS
        cmd += ["-i", str(audio), "-af", "loudnorm=I=-16:TP=-2:LRA=9,aresample=44100,apad",
                "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "14", "-tune", "animation", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for k, shot in enumerate(shots):
        n = int(round(shot.seconds * FPS))
        nxt = shots[k + 1] if k + 1 < len(shots) else None
        for i in range(n):
            t = i / FPS
            img = frame_at(shot, t)
            # leaving through mosaic when the next shot arrives that way
            if nxt is not None and nxt.mosaic_in and t > shot.seconds - 0.3:
                q = (t - (shot.seconds - 0.3)) / 0.3
                small = img.resize((GW, GH), Image.BOX)
                img = mosaic(small, int(2 + q * 22)).resize(img.size, Image.NEAREST)
            proc.stdin.write(img.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("pixel render failed")
    return out
