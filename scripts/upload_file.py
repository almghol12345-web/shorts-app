"""Publishes a finished video file exactly as the owner approved it (the pixel videos are drawn
on another machine, so the runner must not render them again: a new voice take would differ).

    python scripts/upload_file.py "<topic>" path/to/video.mp4

Same rules as the pipeline: the board must say approved, never twice, and the quality gate
measures the file before anything is sent to YouTube.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from shorts import history, qa, studio  # noqa: E402
from shorts.config import Config  # noqa: E402
from shorts.spoken import plain  # noqa: E402


def main() -> None:
    topic, video = sys.argv[1], Path(sys.argv[2])
    cfg = Config()
    allowed, why = studio.can_publish(topic, history.used_topics(cfg.history_file))
    if not allowed:
        raise SystemExit(f"[upload] refused: {why}")
    entry = next(e for e in json.loads((ROOT / "data" / "requests.json").read_text(encoding="utf-8"))
                 if e["topic"] == topic)
    report = qa.inspect(video, expected_seconds=None, silent_voice=False, fallback_shots=[])
    print(report.summary())
    if not report.passed:
        raise SystemExit("[upload] the quality gate blocked this video")
    if not cfg.can_upload:
        raise SystemExit("[upload] YouTube credentials are not configured")
    from shorts.upload import EDUCATION, upload_plain
    tags = entry.get("tags", [])
    hashtags = " ".join("#" + t for t in tags[:4]) + " #shorts"
    description = entry.get("description", "").strip() + "\n\n" + hashtags
    question = plain(entry.get("question", "")).strip()
    video_id = upload_plain(cfg, entry["title"], description, [t.replace("_", " ") for t in tags], video,
                            comment=(question + " 👇") if question else "", category=EDUCATION)
    print(f"[upload] https://youtube.com/shorts/{video_id}")
    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    history.record(cfg.history_file, topic, entry["title"], video_id, journal=cfg.output_dir / "published.jsonl")


if __name__ == "__main__":
    main()
