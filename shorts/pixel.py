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
import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image, ImageDraw, ImageFont

GW, GH = 270, 480                    # the drawing grid (detailed sprites, see pixel_art.py)
# output = grid x SCALE. 8 gives 2160x3840 (4K): YouTube keeps a 4K upload sharp, a 1080 one
# it softens. Text is drawn smooth at the full output size, never pixelated (owner: "clear").
SCALE = int(os.environ.get("PIXEL_SCALE", "8"))
TW, TH = 270, 480                    # layout units for the text layer (scaled to the output)
GLOW = float(os.environ.get("PIXEL_GLOW", "0"))   # soft light read as blur to the owner: off
FPS = int(os.environ.get("PIXEL_FPS", "60"))   # 60 frames a second: smooth motion (owner: "سلس")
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
        if GLOW <= 0:
            return img
        a = np.clip(self.acc * GLOW, 0, 1.2)
        q = np.floor(a * levels + 0.3) / levels          # clean bands of light, no speckle
        base = np.asarray(img, np.float32)
        out = np.clip(base + q * 210, 0, 255).astype(np.uint8)
        return Image.fromarray(out, "RGB")


def text(d: ImageDraw.ImageDraw, x: float, y: float, s: str, size: int, fill) -> None:
    d.text((x, y), s, font=font(size), fill=fill, anchor="mm", direction="rtl", language="ar")


def header(img: Image.Image, line1: str, line2: str = "", reveal: float = 1.0) -> None:
    """The box at the top, on the full-size text layer: crisp edges, smooth readable Arabic."""
    k = img.width / TW
    d = ImageDraw.Draw(img)
    w, h, top = 250 * k, (46 if line2 else 30) * k, 18 * k
    box_w = int(w * ease(reveal / 0.6)) if reveal < 0.6 else int(w)
    if box_w < 6 * k:
        return
    x0 = int(img.width / 2 - box_w / 2)
    d.rectangle((x0, top, x0 + box_w, top + h), fill=BOX, outline=BOX_EDGE, width=max(1, int(k)))
    d.rectangle((x0 + 2 * k, top + 2 * k, x0 + box_w - 2 * k, top + h - 2 * k), outline=(40, 37, 90),
                width=max(1, int(k / 2)))
    if reveal > 0.35:
        size = int(18 * k)
        while font(size).getlength(line1) > w - 18 * k and size > 12 * k:
            size -= 2
        text(d, img.width / 2, top + (14 if line2 else 15) * k, line1, size, WHITE)
        if line2:
            size2 = int(18 * k)
            while font(size2).getlength(line2) > w - 18 * k and size2 > 12 * k:
                size2 -= 2
            text(d, img.width / 2, top + 33 * k, line2, size2, YELLOW)


def label(img: Image.Image, at, s: str, size: float, colour=PINK, shade: bool = True) -> None:
    """Smooth text pinned to a point of the drawing. at = (x, y, units): screen pixels and how
    many screen pixels one grid pixel is right now (the camera's zoom)."""
    x, y, u = at
    d = ImageDraw.Draw(img)
    sz = max(8, int(size * u))
    if shade:
        text(d, x + u * 0.8, y + u * 1.2, s, sz, tuple(int(c * 0.35) for c in colour))
    text(d, x, y, s, sz, colour)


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


def _view(zoom: float, focus):
    cw, ch = GW / zoom, GH / zoom
    x0 = min(max(focus[0] - cw / 2, 0), GW - cw)
    y0 = min(max(focus[1] - ch / 2, 0), GH - ch)
    return x0, y0, cw, ch


_BIG: dict = {}


def _big_sprite(sprite: Image.Image) -> Image.Image:
    key = id(sprite)
    if key not in _BIG:
        _BIG[key] = (sprite, sprite.resize((sprite.width * SCALE, sprite.height * SCALE), Image.NEAREST))
    return _BIG[key][1]


def _camera(big: Image.Image, zoom: float, focus) -> Image.Image:
    """A smooth zoom on the full-size picture (sub-pixel), so the camera glides instead of
    stepping one grid pixel at a time."""
    if abs(zoom - 1.0) <= 1e-3:
        return big
    x0, y0, cw, ch = _view(zoom, focus)
    return big.resize(big.size, Image.BILINEAR, box=(x0 * SCALE, y0 * SCALE, (x0 + cw) * SCALE, (y0 + ch) * SCALE))


def frame_at(shot: Shot, t: float) -> Image.Image:
    img = Image.new("RGB", (GW, GH), BG)
    light = Light()
    actors = shot.draw(img, t, light) or []
    img = light.apply(img)
    if shot.extra.get("world"):            # crisp things that live in the scene (numbers, labels)
        shot.extra["world"](img, t)
    big = img.resize((GW * SCALE, GH * SCALE), Image.NEAREST)
    for sprite, x, y in actors:            # moving sprites: placed to the screen pixel, so motion is smooth
        bs = _big_sprite(sprite)
        big.paste(bs, (int(round((x - sprite.width / 2) * SCALE)), int(round((y - sprite.height / 2) * SCALE))), bs)
    p = t / max(shot.seconds, 1e-3)
    z = shot.zoom[0] + (shot.zoom[1] - shot.zoom[0]) * (0.5 - 0.5 * math.cos(math.pi * min(1, p)))
    big = _camera(big, z, shot.focus)
    if shot.extra.get("overlay") or shot.extra.get("labels"):
        layer = Image.new("RGBA", big.size, (0, 0, 0, 0))
        if shot.extra.get("labels"):       # smooth numbers pinned to the drawing
            x0, y0, cw, ch = _view(z, shot.focus) if abs(z - 1.0) > 1e-3 else (0, 0, GW, GH)
            u = big.width / cw

            def at(x, y):
                return ((x - x0) * u, (y - y0) * u, u)
            shot.extra["labels"](layer, t, at)
        if shot.extra.get("overlay"):      # the header box: fixed on screen
            shot.extra["overlay"](layer, t)
        big = big.convert("RGBA")
        big.alpha_composite(layer)
        big = big.convert("RGB")
    if shot.mosaic_in and t < 0.25:
        small = big.resize((GW, GH), Image.BOX)
        big = mosaic(small, int(2 + (1 - t / 0.25) * 18)).resize(big.size, Image.NEAREST)
    return big


def render(shots: list[Shot], out: Path, audio: Path | None = None) -> Path:
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{GW * SCALE}x{GH * SCALE}", "-r", str(FPS), "-i", "-"]
    if audio:
        total = sum(int(round(sh.seconds * FPS)) for sh in shots) / FPS
        cmd += ["-i", str(audio), "-af", "loudnorm=I=-16:TP=-2:LRA=9,aresample=44100,apad",
                "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}"]
    cmd += ["-c:v", "libx264", "-preset", "fast", "-tune", "animation", "-b:v", "8M", "-minrate", "8M",
            "-maxrate", "8M", "-bufsize", "16M", "-x264-params", "nal-hrd=cbr", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for k, shot in enumerate(shots):
        n = int(round(shot.seconds * FPS))
        nxt = shots[k + 1] if k + 1 < len(shots) else None
        for i in range(n):
            t = i / FPS
            img = frame_at(shot, t)
            # leaving through mosaic when the next shot arrives that way
            if nxt is not None and nxt.mosaic_in and t > shot.seconds - 0.2:
                q = (t - (shot.seconds - 0.2)) / 0.2
                small = img.resize((GW, GH), Image.BOX)
                img = mosaic(small, int(2 + q * 18)).resize(img.size, Image.NEAREST)
            proc.stdin.write(img.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("pixel render failed")
    return out


# ------------------------------------------------------------- one script, one beat a line ----
def build_shots(headers: list, spans: list[float], beats: list, zooms: list, focus=(GW / 2, GH / 2)) -> list:
    """beats[i] = (draw(img, t, span) -> actors, labels(layer, t, at, span) or None, mosaic_in)."""
    shots = []
    for i, span in enumerate(spans):
        draw, labels, mos = beats[min(i, len(beats) - 1)]
        h1, h2 = headers[i]
        extra = {"overlay": (lambda a, b: lambda layer, t: header(layer, a, b, reveal=t / 0.4))(h1, h2)}
        if labels:
            extra["labels"] = (lambda f, sp: lambda layer, t, at: f(layer, t, at, sp))(labels, span)
        shots.append(Shot(span, (lambda f, sp: lambda img, t, light: f(img, t, sp))(draw, span),
                          zoom=zooms[min(i, len(zooms) - 1)], focus=focus, mosaic_in=mos and i > 0, extra=extra))
    return shots


def spans_for(entry: dict, audio: Path | None) -> list[float]:
    """Seconds each line is on screen: from the voice's pauses (or 3 s a line without voice)."""
    n = len(entry["lines"]) + (1 if entry.get("question") else 0)
    if audio is None:
        return [3.0] * n
    from .darijat import flow_spans
    from .spoken import bare_for_voice, speakable
    lines = [bare_for_voice(speakable(l)) for l in entry["lines"] + ([entry["question"]] if entry.get("question") else [])]
    cuts = flow_spans(lines, audio)
    starts = [0.0] + [a for a, _ in cuts[1:]]
    ends = starts[1:] + [cuts[-1][1] + 1.0]
    return [b - a for a, b in zip(starts, ends)]


def make(topic: str, beats: list, zooms: list, out: Path, audio: Path | None = None, focus=(GW / 2, GH / 2)) -> Path:
    import json
    root = Path(__file__).resolve().parent.parent
    entry = next(e for e in json.loads((root / "data" / "requests.json").read_text(encoding="utf-8"))
                 if e["topic"] == topic)
    headers = entry["headers"] + ([entry["question_header"]] if entry.get("question") else [])
    spans = spans_for(entry, audio)
    render(build_shots(headers, spans, beats, zooms, focus), out, audio=audio)
    print(f"[pixel] wrote {out} {sum(spans):.1f}s")
    return out
