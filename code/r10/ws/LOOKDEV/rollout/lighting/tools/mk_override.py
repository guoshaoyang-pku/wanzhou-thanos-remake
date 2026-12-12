#!/usr/bin/env python3
# Build overrides/<SEG>.json from a compact per-shot spec (gain/tint/contrast in terms of the v0 baseline).
# usage: mk_override.py SPEC.json  -> writes rollout/overrides/<SEG>.json
#   spec: {"seg": "SEG1", "look": {...}, "lights": [...],
#          "shots": {"0": {"k": 0.8, "c0": 1.15, "gain": 1.2, "pw": 0.9, "br": 1.3, "sunglow": 1.5,
#                          "grade": {...extra}, "light": {...}, "npr": {...}}}}
# EPIC_cool multiply = cool_rgb (cool=1): base (0.93,0.98,1.08) * gain * (1/sqrt(br), 1, sqrt(br)).
# contrast: pw = pw_ratio * (1 + (c0-1)k)  ->  contrast = 1 + (pw - 1)/k.  sunglow scaled by gain (added after cool).
import sys, os, json, math
R = os.path.dirname(os.path.abspath(__file__)) + '/../..'
sp = json.load(open(sys.argv[1]))
out = {}
if sp.get('look'): out['look'] = sp['look']
shots = {}
for key, s in sp['shots'].items():
    g = s.get('gain', 1.0); br = s.get('br', 1.0); k = s.get('k', 1.0); c0 = s.get('c0', 1.15)
    base = (0.93, 0.98, 1.08)
    rgb = [round(base[0] * g / math.sqrt(br), 4), round(base[1] * g, 4), round(base[2] * g * math.sqrt(br), 4)]
    pw = s.get('pw', 1.0) * (1 + (c0 - 1) * k)
    gr = dict(cool=1.0, cool_rgb=rgb, contrast=round(1 + (pw - 1) / k, 3), sunglow=round(s.get('sunglow', 1.5) * g, 3))
    gr.update(s.get('grade', {}))
    o = {'grade': gr}
    if s.get('light'): o['light'] = s['light']
    if s.get('npr'): o['npr'] = s['npr']
    shots[key] = o
out['shots'] = shots
if sp.get('lights'): out['lights'] = sp['lights']
if sp.get('scale'): out['scale'] = sp['scale']
if sp.get('gain_keys'): out['gain_keys'] = sp['gain_keys']
if sp.get('grade_bypass'): out['grade_bypass'] = sp['grade_bypass']
p = f"{R}/overrides/{sp['seg']}.json"
json.dump(out, open(p, 'w'), indent=1, ensure_ascii=False)
print(p); print(json.dumps(out, ensure_ascii=False)[:3000])
