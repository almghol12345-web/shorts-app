"""Change channel videos' privacy: python scripts/set_privacy.py <ids comma-separated> <public|unlisted|private> [publish_at].

With publish_at (RFC 3339 UTC) the video stays private and goes public at that time (a new schedule).
Private without publish_at cancels any schedule (YouTube keeps publishAt on a plain private update,
so the video passes through unlisted for a moment to clear it)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from shorts.config import Config  # noqa: E402
from shorts.upload import _client  # noqa: E402


def main() -> None:
    yt = _client(Config())
    status = sys.argv[2]
    publish_at = sys.argv[3].strip() if len(sys.argv) > 3 else ""
    for video_id in [v.strip() for v in sys.argv[1].split(",") if v.strip()]:
        # An update replaces the whole status part: anything left out (embeddable, public stats) is reset
        # to false. So always send them, switched on like every other video on the channel.
        body = {"privacyStatus": "private" if publish_at else status, "selfDeclaredMadeForKids": False,
                "embeddable": True, "publicStatsViewable": True}
        if publish_at:
            body["publishAt"] = publish_at
        try:
            if status == "private" and not publish_at:            # clear an old schedule first
                yt.videos().update(part="status", body={"id": video_id, "status": {
                    "privacyStatus": "unlisted", "selfDeclaredMadeForKids": False, "embeddable": True,
                    "publicStatsViewable": True}}).execute()
            got = yt.videos().update(part="status", body={"id": video_id, "status": body}).execute()
            st = got.get("status", {})
            when = st.get("publishAt", "")
            print(f"{video_id} is now {st['privacyStatus']}"
                  f"{' (goes public at ' + when + ')' if when else ''}, embeddable={st.get('embeddable')}"
                  f", public stats={st.get('publicStatsViewable')}: https://youtube.com/shorts/{video_id}")
        except Exception as exc:
            print(f"Could not update {video_id}: {exc}")
            raise


if __name__ == "__main__":
    main()
