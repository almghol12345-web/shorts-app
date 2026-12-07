"""Re-voice only some lines of a script with جسار, so they can be spliced into narration the owner
already heard (the rest stays exactly as it was). Topic from VOICE_TOPIC; the line numbers come
from the entry's "revoice" list (0-based over lines + question). Output: output/voice/line_<n>.<ext>.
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
    done = {}
    for i in entry.get("revoice", []):
        n = voice.synthesize([lines[i]], os.environ.get("SHORTS_VOICE", "ar-SA-HamedNeural"), out / f"work{i}")
        if n.silent:
            raise SystemExit(f"line {i}: voice was silent")
        src = Path(n.audio)
        (out / f"line_{i}{src.suffix}").write_bytes(src.read_bytes())
        done[i] = {"text": lines[i], "length": n.length}
        print(f"[voice] line {i}: {n.length:.1f}s  {lines[i]}")
    (out / "lines.json").write_text(json.dumps({"topic": topic, "lines": done}, ensure_ascii=False, indent=1),
                                    encoding="utf-8")


if __name__ == "__main__":
    main()
