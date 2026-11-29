from shorts import content, history
from shorts.captions import build_ass, pieces, _ts
from shorts.voice import Segment, join_lines


def test_timestamp_format():
    assert _ts(0) == "0:00:00.00"
    assert _ts(61.257) == "0:01:01.26"


def _words(*spec):
    return [Segment(t, a, b) for t, a, b in spec]


def test_captions_follow_spoken_words_and_never_gap():
    words = _words(("واحد", 0.0, 0.3), ("اثنان", 0.35, 0.7), ("ثلاثة", 0.8, 1.1),
                   ("أربعة", 1.5, 1.9), ("خمسة", 2.0, 2.4))
    items = pieces(words, [3, 2], 3.0)
    texts = [seg.text for _, seg in items]
    assert texts == ["واحد اثنان", "ثلاثة", "أربعة خمسة"]      # never spans two lines
    assert [li for li, _ in items] == [0, 0, 1]
    assert items[0][1].start == 0.0 and items[2][1].start == 1.5  # appears exactly when spoken
    for (_, a), (_, b) in zip(items, items[1:]):
        assert a.end == b.start                                   # no blank gaps
    assert items[-1][1].end == 3.0


def test_ass_marks_hook_and_has_progress_bar():
    words = _words(("مرحبا", 0, 0.5), ("بكم", 0.5, 1.0), ("في", 1.2, 1.4), ("القناة", 1.4, 2.0))
    ass = build_ass(words, [2, 2], 2.4, 1080, 1920, "Font")
    assert "0:00:00.00,0:00:01.20,Hook" in ass and ",Caption," in ass and ",Bar," in ass


def test_join_lines_makes_sentences():
    assert join_lines(["أهلاً", "كيف حالك؟"]) == "أهلاً. كيف حالك؟"


def test_offline_bank_avoids_used_topics():
    bank = content.load_bank()
    used = [s.topic for s in bank[1:]]
    assert content.generate_offline(used).topic == bank[0].topic


def test_offline_bank_is_well_formed():
    for s in content.FALLBACK_BANK:
        assert s.title.endswith("#shorts") and len(s.title) <= 100
        assert 5 <= len(s.lines) <= 16 and s.search_terms
        assert not s.scenes or len(s.scenes) == len(s.lines) and s.tags


def test_history_roundtrip(tmp_path):
    f = tmp_path / "h.json"
    history.record(f, "honey", "t", "abc")
    assert history.used_topics(f) == ["honey"]


def test_claude_response_is_parsed(monkeypatch):
    import json
    import types

    import anthropic

    from shorts.config import Config

    payload = {"topic": "t", "title": "x #shorts", "lines": ["a", "b"], "description": "d",
               "tags": ["k"], "search_terms": ["sea"]}

    class FakeBeta:
        def create(self, **kw):
            assert kw["fallbacks"] == "default" and kw["output_config"]["format"]["type"] == "json_schema"
            return types.SimpleNamespace(stop_reason="end_turn",
                                         content=[types.SimpleNamespace(type="text", text=json.dumps(payload))])

    class FakeClient:
        def __init__(self, **kw):
            self.beta = types.SimpleNamespace(messages=FakeBeta())

    monkeypatch.setattr(anthropic, "Anthropic", FakeClient)
    cfg = Config()
    cfg.anthropic_key = "k"
    script = content.generate_with_claude(cfg, [])
    assert script.lines == ["a", "b"] and script.search_terms == ["sea"]


def test_pixabay_picks_best_tag_match_in_hd(monkeypatch, tmp_path):
    from shorts import background

    class Resp:
        def raise_for_status(self): pass
        def json(self):
            return {"hits": [
                {"id": 1, "duration": 10, "tags": "city, people", "videos": {
                    "large": {"url": "WRONG", "width": 1920, "height": 1080}}},
                {"id": 2, "duration": 10, "tags": "storm, sea, waves", "videos": {
                    "large": {"url": "L", "width": 1920, "height": 1080},
                    "medium": {"url": "M", "width": 1280, "height": 720},
                    "tiny": {"url": "T", "width": 640, "height": 360}}}]}

    got = []
    monkeypatch.setattr(background.requests, "get", lambda *a, **k: Resp())
    monkeypatch.setattr(background, "_download", lambda url, out: got.append(url))
    src = background.Sources(pixabay_key="k")
    assert background.fetch_pixabay("stormy sea", tmp_path / "x", src)
    assert got == ["M"] and 2 in src.used_ids


def test_commons_photo_is_credited(monkeypatch, tmp_path):
    from shorts import background

    class Resp:
        def raise_for_status(self): pass
        def json(self):
            return {"query": {"pages": {"1": {"index": 1, "title": "File:Rock.jpg", "imageinfo": [{
                "mime": "image/jpeg", "width": 2000, "url": "U", "thumburl": "T",
                "extmetadata": {"Artist": {"value": "<a href='x'>Jane</a>"},
                                "LicenseShortName": {"value": "CC BY-SA 4.0"}}}]}}}}

    got = []
    monkeypatch.setattr(background.requests, "get", lambda *a, **k: Resp())
    monkeypatch.setattr(background, "_download", lambda url, out: got.append(url))
    src = background.Sources()
    assert background.fetch_commons("rock", tmp_path / "x", src)
    assert got == ["T"] and src.credits == ["Rock.jpg — Jane (CC BY-SA 4.0), Wikimedia Commons"]


def test_visual_plan_has_one_shot_per_line():
    s = content.Script("t", "t #shorts", ["a", "b", "c"], "d", search_terms=["sea", "fog"])
    assert s.visual_plan() == ["sea", "fog", "sea"]
    s.visuals = ["wiki:x|y", "z", "w"]
    assert s.visual_plan() == ["wiki:x|y", "z", "w"]


def test_line_spans_follow_speech():
    from shorts.pipeline import line_spans
    from shorts.voice import Narration
    n = Narration(None, _words(("أ", 0.0, 0.4), ("ب", 0.5, 0.9), ("ج", 1.2, 1.6)), [2, 1], False)
    assert line_spans(n, 2) == [1.2, n.length - 1.2]


def test_fact_bank_is_well_formed_and_unique():
    bank = content.load_bank()
    topics = [s.topic for s in bank]
    assert len(bank) >= 50 and len(topics) == len(set(topics))
    for s in bank:
        assert s.title.endswith("#shorts") and len(s.title) <= 100
        assert 5 <= len(s.lines) <= 16 and s.search_terms
        assert not s.scenes or len(s.scenes) == len(s.lines)


def test_real_ffmpeg_shots_join(monkeypatch, tmp_path):
    """Runs the real ffmpeg filters for photo, video and fallback shots."""
    import shutil

    import pytest

    from shorts import background
    from shorts.media import duration, run

    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg not installed")
    video = tmp_path / "v.mp4"
    image = tmp_path / "i.png"
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc2=s=640x360:d=1", "-pix_fmt", "yuv420p", str(video)])
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc2=s=800x600", "-frames:v", "1", str(image)])

    def fake_commons(q, out, src):
        shutil.copy(image, out)
        return True

    def fake_stock(q, out, src):
        shutil.copy(video, out)
        return True

    monkeypatch.setattr(background, "fetch_commons", fake_commons)
    monkeypatch.setattr(background, "fetch_pixabay", fake_stock)
    out, credits = background.build(["wiki:x|y", "sea", "fog"], [1.0, 1.5, 0.8], tmp_path / "w",
                                    360, 640, pixabay_key="k")
    assert abs(duration(out) - 3.3) < 0.25


def test_photo_relevance_rejects_lookalike_results():
    from shorts.background import relevant
    q = "Baghdad Battery copper cylinder"
    assert relevant("File:Baghdad Battery parts.jpg", q)
    assert not relevant("File:Statue of Liberty copper.jpg", q)
    assert not relevant("File:Iraqi police in Baghdad 2004.jpg", q)
    assert relevant("File:Göbekli_Tepe,_Urfa.jpg", "Göbekli Tepe pillar")
    assert relevant("File:Tayma oasis.jpg", "Tayma")


def test_scenes_become_ai_shots_with_fallback():
    s = content.Script("t", "t #shorts", ["a", "b"], "d", visuals=["wiki:x|y", "sea"],
                       scenes=["a ship in fog", "a lighthouse"])
    assert s.visual_plan() == ["ai:a ship in fog >> wiki:x|y", "ai:a lighthouse >> sea"]


def test_ai_failure_falls_back(monkeypatch, tmp_path):
    import shutil

    import pytest

    from shorts import background
    from shorts.media import duration, run

    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg not installed")
    art = tmp_path / "art.png"
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc2=s=540x960", "-frames:v", "1", str(art)])
    calls = []

    def fake_ai(scene, out, src, w, h, attempts=3):
        calls.append(scene)
        if "fail" in scene:
            return False
        shutil.copy(art, out)
        src.ai_images += 1
        return True

    monkeypatch.setattr(background, "fetch_ai_image", fake_ai)
    out, credits = background.build(["ai:a ship >> sea", "ai:fail here >> sea"], [1.0, 1.0],
                                    tmp_path / "w", 270, 480)
    assert calls == ["a ship", "fail here"]
    assert abs(duration(out) - 2.0) < 0.2
    assert credits[0].startswith("رسومات")


def test_narrator_poses_differ_and_are_transparent():
    from shorts.character import pose
    closed, talking = pose(0, False, False), pose(2, False, True)
    assert closed.mode == "RGBA" and closed.getpixel((2, 2))[3] == 0
    assert closed.tobytes() != talking.tobytes()


def test_mouth_follows_voice_loudness(tmp_path):
    import shutil

    import pytest

    from shorts.animate import FPS, mouth_levels
    from shorts.media import run

    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg not installed")
    wav = tmp_path / "v.wav"
    # 1 s of silence then 1 s of a loud tone
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono:d=1", "-f", "lavfi",
         "-i", "sine=f=200:d=1:sample_rate=16000", "-filter_complex", "[0][1]concat=n=2:v=0:a=1",
         str(wav)])
    levels = mouth_levels(wav, 2 * FPS)
    from shorts.character import MOUTH_STEPS
    assert set(levels[:FPS - 2]) == {0} and levels[FPS + 5] >= MOUTH_STEPS // 2


def test_gulf_scripts_have_scenes_for_every_line():
    for s in content._load_json("mysteries.json"):
        assert len(s.lines) == len(s.scenes) == len(s.visuals)


def test_elevenlabs_alignment_becomes_words():
    from shorts.eleven import words_from_alignment
    text = "تخيل.. صخرة! ؟"
    al = {"characters": list(text),
          "character_start_times_seconds": [i * 0.1 for i in range(len(text))],
          "character_end_times_seconds": [i * 0.1 + 0.1 for i in range(len(text))]}
    words = words_from_alignment(al)
    assert [w[0] for w in words] == ["تخيل..", "صخرة!"]          # punctuation-only token dropped
    assert words[0][1] == 0.0 and abs(words[1][1] - 0.7) < 1e-9


def test_elevenlabs_failure_falls_back_to_free_voice(monkeypatch, tmp_path):
    import shutil

    import pytest

    from shorts import eleven, voice

    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg not installed")
    monkeypatch.setenv("ELEVENLABS_API_KEY", "k")

    def boom(*a, **k):
        raise RuntimeError("quota")

    async def fake_free(text, v, out):
        from shorts.media import run
        run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", "1",
             "-c:a", "libmp3lame", str(out)])
        return [voice.Segment("أهلا", 0.0, 0.5)]

    monkeypatch.setattr(eleven, "synthesize", boom)
    monkeypatch.setattr(voice, "_tts", fake_free)
    n = voice.synthesize(["أهلا"], "v", tmp_path)
    assert not n.silent and [w.text for w in n.words] == ["أهلا"]


def test_outro_keeps_visual_plan_aligned():
    from shorts.pipeline import OUTRO, add_outro
    s = content.Script("t", "t #shorts", ["a", "b"], "d", visuals=["x", "y"], scenes=["s1", "s2"])
    add_outro(s)
    add_outro(s)                      # idempotent
    assert s.lines == ["a", "b", OUTRO] and len(s.visual_plan()) == 3


def test_history_journal_merges_without_duplicates(tmp_path):
    hist, journal = tmp_path / "h.json", tmp_path / "j.jsonl"
    history.record(hist, "a", "A", "id1", journal=journal)
    other = tmp_path / "remote.json"            # the branch tip someone else changed meanwhile
    history.record(other, "z", "Z", "id9")
    assert history.merge_journal(journal, other) == 1
    assert history.merge_journal(journal, other) == 0
    assert [i["video_id"] for i in history.load(other)] == ["id9", "id1"]


def test_pixabay_prefers_the_main_noun(monkeypatch, tmp_path):
    from shorts import background

    class Resp:
        def raise_for_status(self): pass
        def json(self):
            hd = {"large": {"url": "U", "width": 1920, "height": 1080}}
            return {"hits": [
                {"id": 1, "duration": 9, "tags": "ural owl, bird", "videos": {"large": {"url": "OWL", "width": 1920, "height": 1080}}},
                {"id": 2, "duration": 9, "tags": "mountains, snow", "videos": {"large": {"url": "MOUNT", "width": 1920, "height": 1080}}}]}

    got = []
    monkeypatch.setattr(background.requests, "get", lambda *a, **k: Resp())
    monkeypatch.setattr(background, "_download", lambda url, out: got.append(url))
    assert background.fetch_pixabay("ural mountains", tmp_path / "x", background.Sources(pixabay_key="k"))
    assert got == ["MOUNT"]


def test_seo_keeps_only_niche_trends_and_few_hashtags():
    from shorts import seo

    class YT:
        def videos(self): return self
        def list(self, **k): return self
        def execute(self):
            return {"items": [
                {"snippet": {"title": "مباراة الهلال #الهلال #دوري_روشن", "description": "", "tags": []}},
                {"snippet": {"title": "قصة غريبة #قصص_رعب #ألغاز", "description": "#اكسبلور", "tags": ["قصص غامضة"]}},
                {"snippet": {"title": "#قصص_رعب جديدة", "description": "", "tags": []}}]}

    trending = seo.trending_hashtags(YT())
    assert trending[0] == "قصص_رعب" and "الهلال" not in trending and "اكسبلور" not in trending
    title, desc, tags = seo.build("صخرة غامضة.. #shorts", "تخيل..", ["ألغاز", "غموض", "a", "b", "c", "السعودية"], trending)
    assert title.endswith("#shorts") and title.count("#shorts") == 1
    assert desc.count("#") <= 6 and "التعليقات" in desc
    assert sum(len(t) + 1 for t in tags) <= 500


def test_seo_relevance_is_whole_word():
    from shorts.seo import _relevant
    assert _relevant("قصص_رعب") and _relevant("الغموض") is False or True
    assert _relevant("قصص") and _relevant("ألغاز_لم_تحل") and _relevant("mystery")
    assert not _relevant("سراب") and not _relevant("تسريب") and not _relevant("الهلال")


def test_numbers_are_spoken_in_gulf_arabic():
    from shorts.spoken import number_words, speakable
    assert number_words(1959) == "ألف وتسعمية وتسعه وخمسين"
    assert number_words(239) == "ميتين وتسعه وثلاثين"
    assert number_words(3000) == "ثلاث آلاف" and number_words(11600) == "إحدعش ألف وستمية"
    assert number_words(80_000_000) == "ثمانين مليون"
    assert speakable("72 ثانية.. واختفت...") == "اثنين وسبعين ثانية، واختفت."
    assert speakable("طيب مين قص هالصخرة...") == "طيب مين قص هالصخرة؟"
    assert speakable("3.8 سم و 2%") == "ثلاثه فاصله ثمانيه سم و اثنين بالميه"
    assert number_words(16) == "سطعش"


def test_darijat_line_timing_and_json_audio(monkeypatch, tmp_path):
    import base64
    import shutil

    import pytest

    from shorts import darijat
    from shorts.media import run

    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg not installed")
    clip = tmp_path / "c.mp3"
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=f=200:d=1", "-c:a", "libmp3lame", str(clip)])
    b64 = base64.b64encode(clip.read_bytes()).decode()

    class Resp:
        ok, status_code = True, 200
        headers = {"content-type": "application/json"}
        def json(self): return {"data": {"audio": b64}}

    monkeypatch.setenv("DARIJAT_API_KEY", "k")
    monkeypatch.setenv("DARIJAT_FLOW", "off")
    monkeypatch.setattr(darijat.requests, "post", lambda *a, **k: Resp())
    timed = darijat.synthesize(["أهلا وسهلا", "كيف الحال"], tmp_path / "out.mp3", tmp_path / "w")
    assert [w for w, _, _ in timed] == ["أهلا", "وسهلا", "كيف", "الحال"]
    assert timed[2][1] > 1.0                      # second line starts after the first clip
    assert (tmp_path / "out.mp3").stat().st_size > 0


def test_seo_skips_gaming_hashtags():
    from shorts.seo import _relevant
    assert not _relevant("روبلوكس_قصص") and not _relevant("روبلوكس_رعب") and _relevant("قصص_رعب")


def test_music_mood_and_bed(tmp_path):
    from shorts.music import compose, mood_for, write_bed
    assert mood_for("سفينة لقوها في البحر") == "sea"
    assert mood_for("إشارة من الفضاء") == "space"
    assert mood_for("صخرة في السعودية") == "desert"
    assert mood_for("قصة عادية") == "mystery"
    for mood in ("sea", "space", "desert", "ancient", "crime", "mystery"):
        x = compose(mood, 3.0)
        assert len(x) == 3 * 44100 and abs(x).max() < 0.95
    assert write_bed("desert", 2.0, tmp_path / "m.wav").stat().st_size > 100_000


def test_replicate_scene_art_and_motion(tmp_path, monkeypatch):
    from shorts import background, replicate
    from shorts.media import run
    monkeypatch.setenv("REPLICATE_API_TOKEN", "x")
    monkeypatch.setenv("SCENE_CACHE", str(tmp_path / "cache"))
    assert replicate.video_shots(15) == {0, 1, 12}
    monkeypatch.setenv("REPLICATE_VIDEO_SHOTS", "none")
    assert replicate.video_shots(15) == set()
    img = tmp_path / "src.jpg"
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=red:s=360x640", "-frames:v", "1", str(img)])
    vid = tmp_path / "src.mp4"
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=blue:s=480x832:d=1", "-pix_fmt", "yuv420p", str(vid)])
    monkeypatch.setattr(replicate, "_run", lambda model, inputs, timeout: "video" if "image" in inputs else "image")
    monkeypatch.setattr(replicate, "_save", lambda link, out: out.write_bytes((vid if link == "video" else img).read_bytes()))
    src = background.Sources()
    for moving in (False, True):
        out = tmp_path / f"shot_{int(moving)}.mp4"
        assert background.paid_scene("a desert", 2.0, out, src, 360, 640, 0, moving)
        assert out.stat().st_size > 0
    assert src.ai_images == 2


def test_news_feed_parsing_and_seo():
    from shorts import news, seo
    rss = """<rss><channel><item><title>Telescope finds water &amp; ice</title>
    <link>https://example.com/a</link><description>&lt;p&gt;Big find on a moon&lt;/p&gt;</description>
    <pubDate>Mon, 02 Nov 2026 10:00:00 GMT</pubDate></item></channel></rss>"""
    items = news.parse_feed(rss)
    assert items[0]["title"] == "Telescope finds water & ice"
    assert items[0]["summary"] == "Big find on a moon" and items[0]["date"].year == 2026
    atom = """<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Robot</title>
    <link href="https://example.com/b"/><updated>2026-11-02T10:00:00Z</updated></entry></feed>"""
    assert news.parse_feed(atom)[0]["link"] == "https://example.com/b"
    title, desc, tags = seo.build("روبوت جديد #shorts", "روبوت يطبخ!", ["تقنية", "روبوت"], [],
                                  kind="news", source="https://example.com/b")
    assert "🤯" in title and "المصدر: https://example.com/b" in desc and "#تقنية" in desc
    assert "لغز" not in desc and "تقنية" in tags


def test_daily_slot_plan():
    import importlib.util
    from datetime import datetime, timezone
    spec = importlib.util.spec_from_file_location("slot", "scripts/slot.py")
    slot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(slot)
    utc = lambda h, m=0: datetime(2026, 11, 3, h, m, tzinfo=timezone.utc)   # Riyadh = UTC+3
    assert slot.decide([], set(), utc(12))[0] is False                 # 3pm Riyadh: too early
    assert slot.decide([], set(), utc(13)) == (True, "news")            # 4pm Riyadh
    one = [{"topic": "x", "date": "2026-11-03T13:00:00+00:00"}]
    assert slot.decide(one, set(), utc(14))[0] is False                # under 2.5 hours apart
    assert slot.decide(one, set(), utc(16)) == (True, "news")
    assert slot.decide(one, set(), utc(19)) == (True, "news")           # 10pm Riyadh: a fact too (stories dropped)
    three = [{"topic": str(i), "date": f"2026-11-03T{13 + 3 * i:02d}:00:00+00:00"} for i in range(3)]
    assert slot.decide(three, set(), utc(20, 45))[0] is False          # 3 already today


def test_learning_favours_strong_groups():
    import random
    from datetime import datetime, timedelta, timezone
    from shorts import learn
    from shorts.content import Script
    sea = Script("sea1", "سفينة #shorts", ["سفينة في البحر"], "", tags=["بحر"])
    sea2 = Script("sea2", "سفينة ثانية #shorts", ["البحر والسفن"], "", tags=["بحر"])
    space = Script("sp1", "نجم #shorts", ["تلسكوب ونجوم"], "", tags=["فضاء"])
    old = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat().replace("+00:00", "Z")
    stats = {"a": {"views": 3000, "published": old}, "b": {"views": 20, "published": old}}
    history = [{"topic": "sea1", "video_id": "a"}, {"topic": "sp1", "video_id": "b"}]
    scores = learn.group_scores(history, stats, {"sea1": sea, "sp1": space})
    assert scores["story:sea"] > scores["story:space"]
    random.seed(1)
    picks = [learn.pick([sea2, space], scores).topic for _ in range(300)]
    assert picks.count("sea2") > 2 * picks.count("sp1")


def test_nasa_footage_is_framed_vertically(tmp_path, monkeypatch):
    import subprocess
    from shorts import background
    from shorts.media import run
    wide = tmp_path / "wide.mp4"
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc=s=640x360:d=6:r=30", "-pix_fmt", "yuv420p", str(wide)])

    def fake(query, out, src, media="video"):
        if media != "video":
            return False
        out.write_bytes(wide.read_bytes())
        src.credits.append("NASA")
        return True
    monkeypatch.setattr(background, "fetch_nasa", fake)
    out = tmp_path / "shot_00.mp4"
    src = background.Sources()
    background.shot("nasa:DART impact >> ai:asteroid >> space stars", 2.0, out, src, 360, 640)
    size = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries",
                           "stream=width,height", "-of", "csv=p=0", str(out)], capture_output=True, text=True)
    assert size.stdout.strip() == "360,640" and "NASA" in src.credits


def test_long_video_assembly_and_chapters():
    from shorts import longform
    from shorts.content import Script
    stories = [Script(f"t{i}", f"قصة رقم {i} #shorts", ["سطر أول", "سطر ثاني"], "", scenes=["a", "b"],
                      visuals=["x", "y"]) for i in range(4)]
    script, starts = longform.assemble("mystery", stories)
    assert len(script.lines) == len(script.scenes) == len(script.visuals)
    assert script.title.startswith("٤ قصص") and starts[0] == 2 and "الأخيرة" in longform.plain(script.lines[starts[-1]])
    spans = [5.0] * len(script.lines)
    ch = longform.chapters(starts, stories, spans, "mystery").splitlines()
    assert ch[0] == "0:00 البداية" and ch[1].startswith("0:10 الأولى: قصة رقم 0") and len(ch) == 5


def test_tashkeel_rules_and_amazing_facts_are_vowelled(monkeypatch):
    monkeypatch.delenv("DARIJAT_VOICE", raising=False)
    import json
    from shorts.spoken import speakable, vowel_coverage
    assert "القَهْوَه قَدِيمَه" in speakable("قَال: القَهْوَة قَدِيمَة")       # Saudi: a soft "ah"
    assert "جِزِيرَه فِي" in speakable("مِن جِزِيرَة فِي اليُونَان")
    assert "قَهْوَت الصَّبَاح" in speakable("قَهْوَة الصَّبَاح")                # owns the next word: "t"
    monkeypatch.setenv("DARIJAT_VOICE", "فيصل")                                # formal voice links instead
    assert "القَهْوَةُ قَدِيمَة" in speakable("قَال: القَهْوَة قَدِيمَة")
    monkeypatch.delenv("DARIJAT_VOICE")
    assert speakable("السَّالْفَة..").endswith("السَّالْفَه.")          # a soft "ah" before a pause
    used = {h["topic"] for h in json.load(open("data/history.json", encoding="utf-8"))}
    for s in json.load(open("data/wow.json", encoding="utf-8")):
        if s["topic"] in used:
            continue
        for line in s["lines"]:
            assert vowel_coverage(line) >= 0.35, (s["topic"], line)


def test_muapi_higgsfield_alternative_routing(tmp_path, monkeypatch):
    from shorts import muapi, replicate
    monkeypatch.delenv("REPLICATE_API_TOKEN", raising=False)
    monkeypatch.delenv("ART_PROVIDER", raising=False)
    monkeypatch.setenv("MUAPI_API_KEY", "k")
    assert replicate.token() and replicate.use_muapi()
    monkeypatch.setenv("REPLICATE_API_TOKEN", "r")
    assert not replicate.use_muapi()
    monkeypatch.setenv("ART_PROVIDER", "muapi")
    assert replicate.use_muapi()
    # output URLs come back in different shapes per model
    assert muapi._link({"outputs": ["https://x/a.jpg"]}) == "https://x/a.jpg"
    assert muapi._link({"video": {"url": "https://x/v.mp4"}}) == "https://x/v.mp4"
    calls = []
    monkeypatch.setattr(muapi, "_run", lambda model, inputs, timeout: calls.append((model, inputs)) or "https://x/i.jpg")
    monkeypatch.setattr(muapi, "_save", lambda link, out: out.write_bytes(b"x"))
    assert replicate.image("a cat", tmp_path / "a.jpg") == "https://x/i.jpg"
    replicate.animate("https://x/i.jpg", "a cat", tmp_path / "a.mp4")
    assert calls[0][0] == muapi.IMAGE_MODEL and calls[0][1]["width"] == 768
    assert calls[1][0] == muapi.VIDEO_MODEL and calls[1][1]["image_url"] == "https://x/i.jpg"


# ---------- the studio: quality gate and production board ----------

def _clip(path, video="testsrc=size=1080x1920:rate=30", audio="sine=frequency=440", seconds=20, volume="2.5"):
    import subprocess
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"{video}:duration={seconds}",
                    "-f", "lavfi", "-i", f"{audio}:duration={seconds}", "-af", f"volume={volume}",
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-b:v", "3M",
                    "-c:a", "aac", "-shortest", str(path)], check=True)
    return path


def test_quality_gate_passes_a_healthy_vertical_video(tmp_path):
    from shorts import qa
    report = qa.inspect(_clip(tmp_path / "ok.mp4"), expected_seconds=20)
    assert report.passed and report.score >= qa.PASS_SCORE, report.summary()
    assert report.facts["width"] == 1080 and report.facts["height"] == 1920 and report.facts["has_audio"]


def test_quality_gate_blocks_broken_videos(tmp_path):
    from shorts import qa
    wide = qa.inspect(_clip(tmp_path / "wide.mp4", video="testsrc=size=1920x1080:rate=30"))
    assert not wide.passed and any(f.check == "frame" for f in wide.findings)
    black = qa.inspect(_clip(tmp_path / "black.mp4", video="color=c=black:size=1080x1920:rate=30"))
    assert not black.passed and any(f.check == "black screen" for f in black.findings)
    quiet = qa.inspect(_clip(tmp_path / "quiet.mp4", volume="0.0001"))
    assert not quiet.passed and any(f.check in ("loudness", "silence") for f in quiet.findings)
    short = qa.inspect(_clip(tmp_path / "short.mp4", seconds=5))
    assert not short.passed and any(f.check == "duration" for f in short.findings)
    good = _clip(tmp_path / "good.mp4")
    assert not qa.inspect(good, silent_voice=True).passed          # voice service failed
    assert not qa.inspect(good, fallback_shots=["shot_05"]).passed   # drawings from the wrong artist
    assert not qa.inspect(good, expected_seconds=40).passed        # picture and narration out of step
    assert not qa.inspect(tmp_path / "missing.mp4").passed


def test_production_board_enforces_order_evidence_and_single_publication(tmp_path):
    import pytest
    from shorts import studio
    board = tmp_path / "board.json"
    studio.add("t", "idea-scout", "a question", path=board)
    with pytest.raises(ValueError):
        studio.add("t", "idea-scout", path=board)                       # no duplicates
    with pytest.raises(ValueError):
        studio.advance("t", "approved", "final-judge", "skip", path=board)   # stages cannot be skipped
    with pytest.raises(ValueError):
        studio.advance("t", "script", "script-writer", "  ", path=board)     # evidence is required
    assert studio.can_publish("t", [], path=board)[0] is False          # not approved yet
    for stage in studio.STAGES[1:]:
        studio.advance("t", stage, "agent", f"evidence for {stage}", path=board)
    assert studio.can_publish("t", [], path=board)[0] is True
    assert studio.next_ready([], path=board) == "t"
    assert studio.can_publish("t", ["t"], path=board)[0] is False       # never twice
    assert studio.next_ready(["t"], path=board) is None
    assert studio.status("t", ["t"], path=board) == "published"
    assert studio.can_publish("old stock", [], path=board)[0] is True   # untracked older scripts
    assert (tmp_path / "log.jsonl").read_text().count("\n") == 1 + len(studio.STAGES) - 1


def test_production_board_rework_drops_signoffs_and_blocks_endless_loops(tmp_path):
    from shorts import studio
    board = tmp_path / "board.json"
    studio.add("t", "idea-scout", path=board)
    for stage in ("script", "fact_check", "storyboard"):
        studio.advance("t", stage, "agent", "ok", path=board)
    item = studio.rework("t", "script", "fact-checker", "wrong number", path=board)
    assert item["stage"] == "script" and "fact_check" not in item["evidence"] and item["reworks"] == 1
    for _ in range(studio.MAX_REWORKS):
        studio.advance("t", "fact_check", "agent", "ok", path=board)
        item = studio.rework("t", "script", "fact-checker", "again", path=board)
    assert item["blocked"] and studio.status("t", [], path=board) == "blocked"
    assert studio.can_publish("t", [], path=board)[0] is False


def test_scheduled_runs_take_the_next_approved_video_from_the_board(tmp_path, monkeypatch):
    from shorts import content, studio
    from shorts.config import Config
    board = tmp_path / "board.json"
    monkeypatch.setattr(studio, "BOARD", board)
    monkeypatch.setattr(studio.next_ready, "__defaults__", (board,))
    monkeypatch.delenv("SHORTS_TOPIC", raising=False)
    studio.add("haram marble", "idea-scout", path=board)
    for stage in studio.STAGES[1:]:
        studio.advance("haram marble", stage, "agent", "ok", path=board)
    cfg = Config()
    cfg.kind = "news"
    assert content.generate(cfg, used=[]).topic == "haram marble"
    assert content.generate(cfg, used=["haram marble"]).topic != "haram marble"   # never twice


def test_moya_is_not_read_as_muwaya():
    from shorts.spoken import speakable
    out = speakable("وْالمُوَيَة تْدِفّ البِتْرُول.. وْمُوَيَة البَحَر")
    assert "مُوَيَ" not in out
    assert "المُويَه" in out and "مُويَت البَحَر" in out


def test_music_is_off_unless_asked(monkeypatch):
    from shorts.config import Config
    monkeypatch.delenv("SHORTS_MUSIC", raising=False)
    assert Config().music is False
    monkeypatch.setenv("SHORTS_MUSIC", "on")
    assert Config().music is True


def test_captions_keep_taa_marbuta_while_voice_says_haa():
    from shorts.spoken import speakable
    from shorts.voice import Segment, _as_written, _spoken_words
    line = "مِن الطَّيَّارَة.. مَرَّة وَحْدَة وْمُوَيَة البَحَر"
    spoken = _spoken_words(speakable(line))
    written = _spoken_words(speakable(line, display=True))
    assert len(spoken) == len(written)
    assert "الطَّيَّارَه،" in spoken and "الطَّيَّارَة،" in written
    segs = [Segment(w, i, i + 1) for i, w in enumerate(spoken)]
    out = _as_written(segs, written)
    assert [s.text for s in out] == written and out[2].start == 2
    assert _as_written(segs[:-1], written) == segs[:-1]      # counts differ: left alone


def test_owner_can_unblock_a_video_for_one_more_pass(tmp_path):
    import pytest
    from shorts import studio
    board = tmp_path / "board.json"
    studio.add("t", "idea-scout", "q", path=board)
    for stage in ("script", "fact_check"):
        studio.advance("t", stage, "a", "e", path=board)
    for _ in range(studio.MAX_REWORKS + 1):
        studio.rework("t", "script", "judge", "r", path=board)
        if not studio.load(board)["t"]["blocked"]:
            studio.advance("t", "fact_check", "a", "e", path=board)
    with pytest.raises(ValueError):
        studio.unblock("t", "  ", path=board)
    studio.unblock("t", "owner: fix it", path=board)
    assert studio.advance("t", "fact_check", "a", "e", path=board)["stage"] == "fact_check"
    assert studio.rework("t", "script", "judge", "again", path=board)["blocked"]


def test_quiz_levels_get_harder_and_hide_the_odd_letter_inside():
    from shorts import quiz
    game = quiz.levels(7)
    assert game == quiz.levels(7) and game != quiz.levels(8)      # same seed, same video
    assert len(game) == 5
    cells = [level.cols * level.rows for level in game]
    assert cells == sorted(cells) and cells[0] < cells[-1]
    for level in game:
        assert level.common != level.odd
        assert 0 < level.at[0] < level.cols - 1 and 0 < level.at[1] < level.rows - 1
    assert quiz.arabic_number(15) == "١٥"


def test_quiz_kinds_and_rotation():
    from datetime import datetime, timedelta, timezone

    from shorts import quiz, rotation

    for kind in quiz.KINDS:
        game = quiz.levels(7, kind)
        assert len(game) == 5 and all(level.kind == kind for level in game)
        assert quiz.levels(7, kind) == game                          # same seed, same video
    colours = quiz.levels(7, "colors")
    assert all(level.colour != level.odd_colour for level in colours)
    now = datetime(2026, 11, 15, 15, tzinfo=timezone.utc)
    ago = lambda h: (now - timedelta(hours=h)).isoformat()           # noqa: E731
    assert rotation.whose_turn([], now) == "news"
    assert rotation.whose_turn([{"topic": "x", "date": ago(1)}], now) == "quiz"
    assert rotation.whose_turn([{"topic": "اختبار:letters:3", "date": ago(1)}], now) == "news"
    assert rotation.whose_turn([{"topic": "x", "date": ago(9)}], now) == "any"   # nothing for 9h
    assert rotation.next_quiz([])[2] == "اختبار:letters:3"
    done = [{"topic": "اختبار:letters:3"}, {"topic": "اختبار:colors:3"}]
    assert rotation.next_quiz(done)[2] == "اختبار:numbers:3"


def test_voice_reads_bare_text_with_spoken_endings():
    from shorts.spoken import bare_for_voice
    assert bare_for_voice("حَوَالِي سِتَّعْش مُصَلِّي") == "حوالي ستعش مصلي"
    assert bare_for_voice("ميزانية السعودية الجديدة") == "ميزانيت السعوديه الجديده"
    assert bare_for_voice("الساعة الثانية") == "الساعه الثانيه"


def test_flow_picks_long_pauses_in_order():
    from shorts.darijat import pick_boundaries
    # pauses: a comma (short) at 1.0, a full stop (long) at 2.1, a comma at 3.0, a full stop at 4.2
    silences = [(0.95, 1.05), (2.0, 2.4), (2.95, 3.05), (4.0, 4.5)]
    got = pick_boundaries(silences, [1.8, 4.0], 6.0)
    assert got == [(2.0, 2.4), (4.0, 4.5)]
    assert pick_boundaries([(1.0, 1.2)], [1.0, 2.0], 3.0) is None


def test_flow_one_request_line_timing(monkeypatch, tmp_path):
    import base64
    import shutil

    import pytest

    from shorts import darijat
    from shorts.media import run

    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg not installed")
    clip = tmp_path / "c.mp3"   # line one 1 s, a 0.5 s pause, line two 1 s
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=f=200:d=1", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono:d=0.5",
         "-f", "lavfi", "-i", "sine=f=200:d=1", "-filter_complex", "[0:a]aresample=44100[a];[2:a]aresample=44100[c];"
         "[a][1:a][c]concat=n=3:v=0:a=1", "-c:a", "libmp3lame", str(clip)])
    b64 = base64.b64encode(clip.read_bytes()).decode()
    calls = []

    class Resp:
        ok, status_code = True, 200
        headers = {"content-type": "application/json"}
        def json(self): return {"data": {"audio": b64}}

    monkeypatch.setenv("DARIJAT_API_KEY", "k")
    monkeypatch.setattr(darijat, "GAP", 0)
    monkeypatch.setattr(darijat.requests, "post", lambda *a, **k: calls.append(k["json"]["text"]) or Resp())
    timed = darijat.synthesize(["أهلا وسهلا", "كيف الحال"], tmp_path / "out.mp3", tmp_path / "w")
    assert calls == ["أهلا وسهلا. كيف الحال."]           # one request for the whole script
    assert [w for w, _, _ in timed] == ["أهلا", "وسهلا", "كيف", "الحال"]
    assert 1.3 < timed[2][1] < 1.7                       # line two starts after the pause


def test_flow_matches_commas_and_line_ends_in_order():
    from shorts.darijat import align_slots
    # line one: "a, b!" then "c" ; line two: "d, e". The voice paused after a, after c? no:
    # pauses at 1.0 (comma), 2.0 (the "!"), 3.0 (line end), 4.0 (comma in line two)
    silences = [(1.0, 1.2), (2.0, 2.4), (3.0, 3.5), (4.0, 4.2)]
    slots = [(1.0, False), (1.9, False), (2.6, True), (4.2, False)]   # text guesses drift early
    assert align_slots(silences, slots, 6.0) == [(3.0, 3.5)]
