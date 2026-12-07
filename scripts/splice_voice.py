"""Splice re-voiced lines into an approved narration; optionally drop trailing lines.
usage: splice.py orig.m4a orig.json lines_dir out.m4a out_spans.json keep_lines"""
import json, subprocess, sys, glob, os
import numpy as np
SR = 44100
orig_p, json_p, lines_dir, out_p, spans_p, keep = sys.argv[1:7]
keep = int(keep)
def load(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768
orig = load(orig_p)
nj = json.load(open(json_p))
w, sizes = nj['words'], nj['line_sizes']
starts, ends, i = [], [], 0
for n in sizes:
    starts.append(w[i][1]); ends.append(w[i + n - 1][2]); i += n
N = len(sizes); total = len(orig) / SR
b = [0.0] + [(ends[k - 1] + starts[k]) / 2 for k in range(1, N)] + [total]
new = {}
for f in glob.glob(os.path.join(lines_dir, 'line_*')):
    k = int(os.path.basename(f).split('_')[1].split('.')[0]); a = load(f)
    env = np.abs(a); idx = np.where(env > 0.03 * env.max())[0]
    new[k] = a[max(0, idx[0] - int(0.03 * SR)):idx[-1] + int(0.06 * SR)]
out, spans = [], []
for k in range(keep):
    s0, s1 = int(b[k] * SR), int(b[k + 1] * SR)
    if k == keep - 1:                                   # last kept line: end shortly after its speech
        s1 = min(len(orig), int((ends[k] + 0.6) * SR))
    if k in new:
        lead = max(0.12, starts[k] - b[k]); trail = max(0.18, (s1 / SR) - ends[k])
        seg = np.concatenate([np.zeros(int(lead * SR)), new[k], np.zeros(int(trail * SR))])
        print(f'line {k}: old {(s1 - s0) / SR:.2f}s -> new {len(seg) / SR:.2f}s')
    else:
        seg = orig[s0:s1]
    out.append(seg); spans.append(len(seg) / SR)
y = np.concatenate(out)
pcm = (np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes()
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ac', '1', '-ar', str(SR), '-i', '-', '-c:a', 'aac',
                '-b:a', '192k', out_p], input=pcm, check=True)
json.dump({'spans': spans}, open(spans_p, 'w'))
print('total', round(len(y) / SR, 2), [round(s, 2) for s in spans])
