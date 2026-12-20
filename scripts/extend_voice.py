"""Keep the first lines of an approved narration and append freshly voiced lines after them, when a script
grows or its ending is rewritten (the approved part stays exactly as it was).
usage: extend_voice.py orig.m4a orig.json keep_lines lines_dir out.m4a out_spans.json
lines_dir holds line_<n>.<ext> for every line from keep_lines on (0-based over the new script); a file for a
line before keep_lines replaces that one line in place, with the same pauses around it."""
import glob
import json
import os
import subprocess
import sys

import numpy as np

SR = 44100


def load(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def trim(a):
    env = np.abs(a)
    idx = np.where(env > 0.03 * env.max())[0]
    return a[max(0, idx[0] - int(0.03 * SR)):idx[-1] + int(0.06 * SR)]


def main():
    orig_p, json_p, keep, lines_dir, out_p, spans_p = sys.argv[1:7]
    keep = int(keep)
    orig = load(orig_p)
    nj = json.load(open(json_p))
    w, sizes = nj['words'], nj['line_sizes']
    starts, ends, i = [], [], 0
    for n in sizes:
        starts.append(w[i][1]); ends.append(w[i + n - 1][2]); i += n
    b = [0.0] + [(ends[k - 1] + starts[k]) / 2 for k in range(1, len(sizes))]
    files = {int(os.path.basename(f).split('_')[1].split('.')[0]): f for f in glob.glob(os.path.join(lines_dir, 'line_*'))}
    out, spans = [], []
    for k in range(keep):                                  # the approved lines, untouched unless re-voiced
        if k in files:
            lead, trail = starts[k] - b[k], b[k + 1] - ends[k]
            seg = np.concatenate([np.zeros(int(lead * SR)), trim(load(files[k])), np.zeros(int(trail * SR))])
            print(f'line {k}: re-voiced in place')
        else:
            seg = orig[int(b[k] * SR):int(b[k + 1] * SR)]
        out.append(seg); spans.append(len(seg) / SR)
    gap = (starts[keep] - ends[keep - 1]) / 2              # the same pause the voice used there
    new = [files[k] for k in sorted(files) if k >= keep]
    for j, f in enumerate(new):
        a = trim(load(f))
        tail = 0.6 if j == len(new) - 1 else gap
        seg = np.concatenate([np.zeros(int(gap * SR)), a, np.zeros(int(tail * SR))])
        out.append(seg); spans.append(len(seg) / SR)
    y = np.concatenate(out)
    pcm = (np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes()
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ac', '1', '-ar', str(SR), '-i', '-', '-c:a', 'aac',
                    '-b:a', '192k', out_p], input=pcm, check=True)
    json.dump({'spans': spans}, open(spans_p, 'w'))
    print('total', round(len(y) / SR, 2), [round(s, 2) for s in spans])


if __name__ == '__main__':
    main()
