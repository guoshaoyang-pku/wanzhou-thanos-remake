"""Print measured tables for REPORT.md from witness JSON (speed, own-blade, cuts, contacts)."""
import json
from pathlib import Path
R2 = Path(__file__).resolve().parents[1]
v = json.load(open(R2 / 'witness/verify_r2.json'))['summary']
src = json.load(open(R2 / 'witness/speed_source.json'))['shots']; r2 = json.load(open(R2 / 'witness/speed_r2.json'))['shots']
r1 = json.load(open(R2 / 'witness/speed_r1.json'))['shots']
print('| 镜 | 帧 | 源速度 | R1 | R2 | ±50% | 灭霸自剑插身帧 | 占比 | ≤10% |')
print('|---|---|---:|---:|---:|---|---:|---:|---|')
rng = {'S20': '730–760', 'S21': '761–778', 'S22': '779–795', 'S23': '796–835', 'S24': '836–851', 'S25': '852–954', 'B00': '955–989'}
for k in rng:
    s = src[k]['median_speed_pctW_s']; c = r2[k]['median_speed_pctW_s']
    ok = (s == 0 and c < 12) or (s > 0 and .5 * s <= c <= 1.5 * s)
    print(f"| {k} | {rng[k]} | {s:.1f} | {r1[k]['median_speed_pctW_s']:.1f} | {c:.1f} | {'过' if ok else '未过'} | {v[k]['own_frames']}/{v[k]['frames']} | {v[k]['own_pct']}% | {'过' if v[k]['own_pct'] <= 10 else '未过'} |")
print('\ncuts', v['cuts_observed'], 'contacts', v['contacts'])
for k in rng:
    x = v[k]; print(k, {a: b for a, b in x.items() if isinstance(b, list) and a != 'own_list'}, 'max arm abduction', x['max_arm_abduction_deg'])
