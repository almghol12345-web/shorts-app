"""Reads one script from data/requests.json with جسار exactly like a real video (one request,
no tashkeel) and saves the narration and its word timings, so the pixel video can be drawn on
another machine. Topic from VOICE_TOPIC. Output: output/voice/narration.mp3 + narration.json.
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from shorts import voice  # noqa: E402


def main() -> None:
    topic = os.environ["VOICE_TOPIC"]
    entry = next(e for e in json.loads((ROOT / "data" / "requests.json").read_text(encoding="utf-8"))
                 if e["topic"] == topic)
    lines = entry["lines"] + ([entry["question"]] if entry.get("question") else [])
    out = ROOT / "output" / "voice"
    out.mkdir(parents=True, exist_ok=True)
    n = voice.synthesize(lines, os.environ.get("SHORTS_VOICE", "ar-SA-HamedNeural"), out / "work")
    if n.silent:
        raise SystemExit("voice was silent: Darijat failed")
    src = Path(n.audio)
    (out / f"narration{src.suffix}").write_bytes(src.read_bytes())
    data = {"topic": topic, "length": n.length, "line_sizes": n.line_sizes,
            "words": [[w.text, w.start, w.end] for w in n.words]}
    (out / "narration.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[voice] {n.length:.1f}s, {len(n.words)} words")


if __name__ == "__main__":
    main()
