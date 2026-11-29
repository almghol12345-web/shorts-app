"""Narration with Darijat (tts.darijat.com), an Arabic-dialect voice service, used when
DARIJAT_API_KEY is set.

API (V2): POST {DARIJAT_API_URL}/api/v2/external/generate-audio
          {"text": ..., "voice_name": ..., "speed": 1.0}
The service does not return word timings, so each script line is generated on its own:
the line's exact start/end come from the audio length, and words inside a line are spread
by their length. Captions therefore stay in sync line by line.
"""
import base64
import os
import subprocess
import time
from pathlib import Path

import requests

DEFAULT_URL = "https://tts.darijat.com"
PAUSE = 0.18          # breath between lines, seconds
GAP = 1.2             # seconds between requests (the service rate-limits bursts)
_last_call = [0.0]


def _cfg():
    return (os.environ.get("DARIJAT_API_URL", "").strip() or DEFAULT_URL).rstrip("/"), \
        os.environ.get("DARIJAT_API_KEY", "").strip(), \
        os.environ.get("DARIJAT_VOICE", "").strip() or "جسار"   # facts: جسار (what got views); stories: فيصل (set by the workflow)


def _save_audio(resp: requests.Response, out: Path, headers: dict) -> None:
    """The response may be the audio itself, or JSON with a URL or base64 audio."""
    ctype = resp.headers.get("content-type", "")
    if ctype.startswith("audio/") or ctype == "application/octet-stream":
        out.write_bytes(resp.content)
        return
    data = resp.json()
    payload = data.get("data", data) if isinstance(data, dict) else {}
    for key in ("audio_url", "url", "file_url", "audio_file", "download_url", "link"):
        link = payload.get(key) if isinstance(payload, dict) else None
        if isinstance(link, str) and link.startswith("http"):
            got = requests.get(link, timeout=120)
            got.raise_for_status()
            out.write_bytes(got.content)
            return
    for key in ("audio", "audio_base64", "audioContent", "content"):
        b64 = payload.get(key) if isinstance(payload, dict) else None
        if isinstance(b64, str) and len(b64) > 100:
            out.write_bytes(base64.b64decode(b64.split(",")[-1]))
            return
    keys = list(payload.keys()) if isinstance(payload, dict) else type(payload).__name__
    raise RuntimeError(f"unexpected Darijat response (keys: {keys})")


def generate(text: str, out: Path) -> None:
    url, key, voice = _cfg()
    headers = {"Authorization": f"Bearer {key}", "X-API-Key": key, "api-key": key,
               "Content-Type": "application/json", "Accept": "audio/mpeg, application/json"}
    # the service limits how fast requests may come: space them out and wait out a 429
    for attempt in range(7):
        wait = _last_call[0] + GAP - time.time()
        if wait > 0:
            time.sleep(wait)
        _last_call[0] = time.time()
        resp = requests.post(f"{url}/api/v2/external/generate-audio", headers=headers, timeout=180,
                             json={"text": text, "voice_name": voice, "speed": 1.0})
        if resp.status_code in (429, 502, 503) and attempt < 6:
            pause = int(resp.headers.get("retry-after", "0") or 0) or 10 * (attempt + 1)
            print(f"[voice] Darijat busy ({resp.status_code}); waiting {pause}s")
            time.sleep(pause)
            continue
        break
    if not resp.ok:
        raise RuntimeError(f"Darijat HTTP {resp.status_code}: {resp.text[:300]}")
    _save_audio(resp, out, headers)


def _duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def synthesize(lines: list[str], out: Path, workdir: Path):
    """Writes one mp3 for the whole script and returns [(word, start, end), ...].

    Default (owner, 29 Nov): the whole script is read in ONE request, so the voice flows from
    line to line like a person talking. DARIJAT_FLOW=off goes back to one request per line."""
    if os.environ.get("DARIJAT_FLOW", "on").strip().lower() not in ("off", "0", "false", "no"):
        return synthesize_flow(lines, out, workdir)
    return synthesize_lines(lines, out, workdir)


def synthesize_lines(lines: list[str], out: Path, workdir: Path):
    """One request per line: exact line timings from each clip's length."""
    workdir.mkdir(parents=True, exist_ok=True)
    parts, timed, t = [], [], 0.0
    gap = workdir / "gap.mp3"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                    "-t", f"{PAUSE}", "-c:a", "libmp3lame", str(gap)], check=True)
    for i, line in enumerate(lines):
        clip = workdir / f"line_{i:02d}.mp3"
        generate(line, clip)
        d = _duration(clip)
        words = [w for w in line.split() if any(c.isalnum() for c in w)]
        weights = [len(w) + 2 for w in words] or [1]
        total = sum(weights)
        cur = t + 0.05
        span = max(d - 0.1, 0.1)
        for w, k in zip(words, weights):
            dur = span * k / total
            timed.append((w, cur, cur + dur))
            cur += dur
        parts += [clip, gap]
        t += d + PAUSE
    listing = workdir / "lines.txt"
    listing.write_text("\n".join(f"file '{p.resolve()}'" for p in parts), encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                    "-ar", "44100", "-ac", "1", "-c:a", "libmp3lame", "-b:a", "160k", str(out)], check=True)
    return timed


def _ends(line: str) -> str:
    line = line.strip()
    return line if line[-1:] in ".؟!،?" else line + "."


def _flow_audio(lines: list[str], out: Path, workdir: Path) -> None:
    """The whole text in one request; if the service refuses a long text, halves it (at a line
    break) and joins the parts with a short breath."""
    try:
        generate(" ".join(_ends(l) for l in lines), out)
        return
    except RuntimeError as exc:
        if len(lines) < 2:
            raise
        print(f"[voice] one request refused ({str(exc)[:120]}); reading the script in two parts")
    half = len(lines) // 2
    a, b, gap = workdir / f"{out.stem}_a.mp3", workdir / f"{out.stem}_b.mp3", workdir / "gap.mp3"
    _flow_audio(lines[:half], a, workdir)
    _flow_audio(lines[half:], b, workdir)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                    "-t", f"{PAUSE}", "-c:a", "libmp3lame", str(gap)], check=True)
    listing = workdir / f"{out.stem}_parts.txt"
    listing.write_text("\n".join(f"file '{p.resolve()}'" for p in (a, gap, b)), encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                    "-ar", "44100", "-ac", "1", "-c:a", "libmp3lame", "-b:a", "160k", str(out)], check=True)


def _silences(path: Path) -> list[tuple[float, float]]:
    import re
    res = subprocess.run(["ffmpeg", "-v", "info", "-i", str(path), "-af", "silencedetect=noise=-35dB:d=0.1",
                          "-f", "null", "-"], capture_output=True, text=True)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", res.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", res.stderr)]
    return list(zip(starts, ends))


def pick_boundaries(silences: list[tuple[float, float]], expected: list[float], total: float):
    """Chooses one pause for each line break, in order: close to where the text says the break
    should be, and longer pauses preferred (a full stop pauses longer than a comma). Returns
    [(end of line i, start of line i+1), ...], or None when there are too few pauses."""
    inner = [(a, b) for a, b in silences if a > 0.05 and b < total - 0.05]
    n, m = len(expected), len(inner)
    if n == 0:
        return []
    if m < n:
        return None
    big = float("inf")

    def cost(i, j):
        a, b = inner[j]
        return abs((a + b) / 2 - expected[i]) - 1.5 * min(b - a, 0.6)

    best = [[big] * m for _ in range(n)]
    back = [[-1] * m for _ in range(n)]
    for j in range(m):
        best[0][j] = cost(0, j)
    for i in range(1, n):
        run_min, run_arg = big, -1
        for j in range(i, m):
            if best[i - 1][j - 1] < run_min:
                run_min, run_arg = best[i - 1][j - 1], j - 1
            best[i][j] = run_min + cost(i, j)
            back[i][j] = run_arg
    j = min(range(n - 1, m), key=lambda k: best[n - 1][k])
    chosen = []
    for i in range(n - 1, -1, -1):
        chosen.append(inner[j])
        j = back[i][j]
    return list(reversed(chosen))


def synthesize_flow(lines: list[str], out: Path, workdir: Path):
    """One request for the whole script; line timings are found from the pauses in the audio."""
    workdir.mkdir(parents=True, exist_ok=True)
    _flow_audio(lines, out, workdir)
    total = _duration(out)
    words_per_line = [[w for w in line.split() if any(c.isalnum() for c in w)] for line in lines]
    weights = [sum(len(w) + 2 for w in ws) or 1 for ws in words_per_line]
    cum, expected = 0, []
    for k in weights[:-1]:
        cum += k
        expected.append(total * cum / sum(weights))
    picked = pick_boundaries(_silences(out), expected, total)
    if picked is None:
        print("[voice] few pauses in the audio; line timings estimated from the text")
        picked = [(e, e) for e in expected]
    spans, start = [], 0.0
    for a, b in picked:
        spans.append((start, a))
        start = b
    spans.append((start, total))
    timed = []
    for words, (a, b) in zip(words_per_line, spans):
        ws = [len(w) + 2 for w in words] or [1]
        cur, span = a + 0.03, max(b - a - 0.06, 0.1)
        for w, k in zip(words, ws):
            dur = span * k / sum(ws)
            timed.append((w, cur, cur + dur))
            cur += dur
    return timed
