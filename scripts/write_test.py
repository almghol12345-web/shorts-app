"""Which way of WRITING makes جسار say the words right? The same three lines three ways,
made exactly like a real video (line by line through darijat.synthesize) unless noted:

    1.mp3  the current writing: Saudi tashkeel on every word
    2.mp3  the same words with no tashkeel at all
    3.mp3  no tashkeel, and the whole text sent as ONE request (natural flow between lines)

Published on the 'voice' branch by voice-sample.yml (input script=write_test.py).
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from shorts import darijat  # noqa: E402
from shorts.spoken import plain, speakable  # noqa: E402

LINES = [
    "تِدْرِي كَم مُصَلِّي يِجِي الحَرَم كِل ثَانْيَه؟",
    "حَوَالِي سِتَّعْش.. يَعْنِي فِي ثَلَاث شُهُور بَس.. ثَمَانْيَه وْسِتِّين مِلْيُون!",
    "طَيِّب.. وِش السِّر؟ وِالمُويَه مِن وَيْن تِجِيهُم؟",
]


def main() -> None:
    out = ROOT / "output" / "voice"
    out.mkdir(parents=True, exist_ok=True)
    full = [speakable(line) for line in LINES]
    bare = [speakable(plain(line)) for line in LINES]
    darijat.synthesize(full, out / "1.mp3", out / "w1")
    print("[test] 1 =", " | ".join(full))
    darijat.synthesize(bare, out / "2.mp3", out / "w2")
    print("[test] 2 =", " | ".join(bare))
    darijat.generate(" ".join(bare), out / "3.mp3")
    print("[test] 3 = one request:", " ".join(bare))
    for f in ("w1", "w2"):
        subprocess.run(["rm", "-rf", str(out / f)])


if __name__ == "__main__":
    main()
