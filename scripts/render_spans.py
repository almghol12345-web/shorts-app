"""Render a paper Short with exact line lengths (from splice_voice.py): render_spans.py <module> <topic> <audio> <spans.json> <out.mp4>"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'scripts'))
mod, topic, audio, spans_p, out = sys.argv[1:6]
S = __import__(mod)
from shorts import paper as M
entry = next(e for e in json.load(open(ROOT / 'data' / 'requests.json')) if e['topic'] == topic)
spans = json.load(open(spans_p))['spans']
headers = entry['headers'][:len(spans)]
M.render(S.build(spans, headers), Path(out), Path(audio))
