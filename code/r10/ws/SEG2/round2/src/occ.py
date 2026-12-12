"""Occupancy table: source boxes are MANUAL estimates read off 480x270 frames with a 10x10 grid
(reference/grid_sheet.png, +-0.03); candidate boxes are mesh projections from witness/verify_r2.json (clipped to frame)."""
import json, sys
from pathlib import Path
R2 = Path(__file__).resolve().parents[1]
rows = {r['f']: r for r in json.load(open(R2 / 'witness/verify_r2.json'))['rows']}
SRC = [(731, 'hero', (.21, .18, .14, .36)), (736, 'hero', (.32, .48, .20, .95)), (741, 'hero', (.40, .48, .40, .95)), (746, 'hero', (.42, .50, .45, .70)),
       (765, 'hero', (.45, .50, .40, 1.0)), (772, 'hero', (.45, .50, .70, 1.0)), (783, 'hero', (.45, .50, .55, 1.0)), (790, 'hero', (.68, .50, .65, 1.0)),
       (798, 'titan', (.52, .50, .65, 1.0)), (810, 'titan', (.55, .50, .50, 1.0)), (820, 'titan', (.50, .50, .60, 1.0)), (834, 'titan', (.50, .50, 1.0, 1.0)),
       (870, 'drac', (.21, .61, .18, .72)), (870, 'titan', (.81, .55, .38, .90)), (900, 'drac', (.22, .62, .15, .70)), (900, 'titan', (.78, .55, .45, .90)),
       (930, 'drac', (.24, .61, .12, .72)), (930, 'titan', (.78, .55, .45, .90)), (970, 'titan', (.509, .517, .394, .796))]
out = []
print('| f | subject | source u/v/w/h (manual) | R2 u/v/w/h | w err | h err | <=20% |')
print('|---:|---|---|---|---:|---:|---|')
for f, who, s in SRC:
    c = rows[f].get(who + '_box')
    if c is None:
        print(f'| {f} | {who} | {s} | — | | | n/a |'); continue
    ew = abs(c[2] - s[2]) / s[2]; eh = abs(c[3] - s[3]) / s[3]; ok = ew <= .2 and eh <= .2
    out.append((f, who, s, c, ew, eh, ok))
    print(f"| {f} | {who} | {'/'.join(f'{x:.2f}' for x in s)} | {'/'.join(f'{x:.2f}' for x in c)} | {ew*100:.0f}% | {eh*100:.0f}% | {'过' if ok else '未过'} |")
print(f'pass {sum(x[6] for x in out)}/{len(out)}')
json.dump([dict(f=f, who=w, src=s, r2=c, w_err=ew, h_err=eh, ok=ok) for f, w, s, c, ew, eh, ok in out], open(R2 / 'witness/occupancy.json', 'w'), indent=1)
