# Sky (top 30 %) / ground (bottom 30 %) mean sRGB of the source frame vs look runs at the keyframes.
# usage: ~/miniconda3/bin/python3 color_table.py RUN_A [RUN_B ...]   -> markdown table on stdout + logs/color_table.json
# (stats only: no source pixels enter any render)
import os, sys, json
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keyframes import pick, SEGS, OPEN_OFF, D
runs = sys.argv[1:]


def stats(p):
    a = np.asarray(Image.open(p).convert('RGB').resize((320, 180)), np.float32)
    top, bot = a[:54].reshape(-1, 3).mean(0), a[-54:].reshape(-1, 3).mean(0)
    return [int(round(v)) for v in top], [int(round(v)) for v in bot]


rows, out = [], {}
for s in SEGS:
    if not os.path.exists(f'{D}/{s}_look.json'): continue
    for f in pick(s):
        f4k = f + OPEN_OFF.get(s, 0); ref = f'{D}/keyframes/src_{f4k:04d}.png'
        if not os.path.exists(ref): continue
        r = dict(src=stats(ref))
        for run in runs:
            p = f'{D}/cloud/out/{run}/{s}/f_{f:04d}.png'
            if os.path.exists(p): r[run] = stats(p)
        out[f'{s}:{f}'] = r
        def fmt(v): return f"{tuple(v[0])} / {tuple(v[1])}" if v else '-'
        def bt(v): return f"{v[0][2] - v[0][0]:+d} / {v[1][2] - v[1][0]:+d}" if v else '-'
        rows.append(f"| {s} f{f} | {fmt(r['src'])} | {bt(r['src'])} | " + ' | '.join(f"{fmt(r.get(run))} | {bt(r.get(run))}" for run in runs) + ' |')
hdr = '| 段/帧 | 原片 天空/地面 RGB | 原片 B−R 天/地 | ' + ' | '.join(f'{r} 天空/地面 RGB | {r} B−R 天/地' for r in runs) + ' |'
print(hdr); print('|' + '---|' * (3 + 2 * len(runs))); print('\n'.join(rows))
json.dump(out, open(f'{D}/logs/color_table.json', 'w'), indent=1)
