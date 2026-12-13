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
    from shorts import seo
    from shorts.upload import EDUCATION, _client, upload_plain
    # the same title and description shape as every video that did well (🤯 #topic #shorts in
    # the title, a short description, ONE source link): the dates Short went out with a bare
    # title and four links and the Shorts feed barely showed it (2 views from the feed)
    import re
    links = re.findall(r"https?://\S+", entry.get("description", ""))
    try:
        trending = seo.trending_hashtags(_client(cfg))
    except Exception as exc:
        print(f"[seo] trending hashtags skipped ({str(exc)[:120]})")
        trending = []
    # the voice lines are spelled as spoken (ه for ة); the description opens with the first on-screen
    # header instead, which is in normal spelling
    head = entry.get("headers") or []
    hook = " .. ".join(h for h in head[0] if h) if head and head[0] else plain(entry["lines"][0])
    title, description, tags = seo.build(entry["title"], hook, entry.get("tags", []), trending,
                                         kind="news", source=links[0] if links else "",
                                         question=plain(entry.get("question", "")))
    description = description.replace(seo.AI_NOTE, "الرسومات مرسومة للتوضيح. المعلومة مأخوذة من مصادر موثوقة.")
    credit = "الخريطة: © مساهمو OpenStreetMap"
    if "OpenStreetMap" in entry.get("description", "") and credit not in description:   # the map licence asks for it
        parts = description.split("\n")
        at = next((i + 1 for i, ln in enumerate(parts) if "المصدر" in ln), len(parts))
        parts.insert(at, credit)
        description = "\n".join(parts)
    print(f"[upload] title: {title}")
    print(f"[upload] description:\n{description}")
    question = plain(entry.get("question", "")).strip()
    import os
    publish_at = os.environ.get("PUBLISH_AT", "").strip()
    video_id = upload_plain(cfg, title, description, tags, video,
                            comment=(question + " 👇") if question else "", category=EDUCATION,
                            publish_at=publish_at)
    if publish_at:
        print(f"[upload] goes public at {publish_at}")
    old = os.environ.get("REPLACE_ID", "").strip()
    if old:                      # the owner asked for a fixed re-upload: the old copy goes private
        yt = _client(cfg)
        yt.videos().update(part="status", body={"id": old, "status": {
            "privacyStatus": "private", "selfDeclaredMadeForKids": False}}).execute()
        print(f"[upload] old copy {old} is now private")
    print(f"[upload] https://youtube.com/shorts/{video_id}")
    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    history.record(cfg.history_file, topic, entry["title"], video_id, journal=cfg.output_dir / "published.jsonl")


if __name__ == "__main__":
    main()
