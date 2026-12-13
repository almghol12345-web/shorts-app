"""Change the title of one published video, keeping everything else.
Usage: python scripts/set_title.py <video id> "<new title>" ["<line to add>"] ["<words to remove>"]
An empty title keeps the old one. Hashtags that followed the old title (e.g. #shorts) are kept at
the end. A description line is added once, after the source line (e.g. the map credit). Words to
remove (comma-separated, e.g. "#رعب") are taken out of the description and the tags. A fifth
argument replaces the first line of the description."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from shorts.config import Config  # noqa: E402
from shorts.upload import _client  # noqa: E402


def main() -> None:
    vid, new = sys.argv[1].strip(), sys.argv[2].strip()
    add = sys.argv[3].strip() if len(sys.argv) > 3 else ""
    drop = [w.strip() for w in (sys.argv[4] if len(sys.argv) > 4 else "").split(",") if w.strip()]
    first = sys.argv[5].strip() if len(sys.argv) > 5 else ""
    yt = _client(Config())
    item = yt.videos().list(part="snippet", id=vid).execute()["items"][0]
    sn = item["snippet"]
    old = sn["title"]
    if new:
        tags = [w for w in old.split() if w.startswith("#") and w not in new]
        sn["title"] = (new + (" " + " ".join(tags) if tags else ""))[:100]
    if add and add not in sn.get("description", ""):
        lines = sn.get("description", "").split("\n")
        at = next((i + 1 for i, ln in enumerate(lines) if "المصدر" in ln), len(lines))
        lines.insert(at, add)
        sn["description"] = "\n".join(lines)[:5000]
        print(f"{vid}: description += {add}")
    for w in drop:
        desc = sn.get("description", "")
        if w in desc:
            desc = " ".join(t for t in desc.split(" ") if t.strip() != w)
            sn["description"] = "\n".join(ln.rstrip() for ln in desc.split("\n"))
            print(f"{vid}: description -= {w}")
        if sn.get("tags"):
            sn["tags"] = [t for t in sn["tags"] if t != w.lstrip("#")]
    if first:                                          # e.g. the hook in normal spelling, not as spoken
        lines = sn.get("description", "").split("\n")
        print(f"{vid}: first line '{lines[0]}' -> '{first}'")
        lines[0] = first
        sn["description"] = "\n".join(lines)[:5000]
    yt.videos().update(part="snippet", body={"id": vid, "snippet": {
        k: sn[k] for k in ("title", "description", "categoryId", "tags", "defaultLanguage") if k in sn}}).execute()
    print(f"{vid}: '{old}' -> '{sn['title']}'")


if __name__ == "__main__":
    main()
