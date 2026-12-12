"""python3 cmpdump.py old.json new.json [out.json] -> which objects differ, on which frames"""
import json, sys
A = json.load(open(sys.argv[1])); Bj = json.load(open(sys.argv[2])); f0 = A['f0']
a, b = A['h'], Bj['h']
only_a = sorted(set(a) - set(b)); only_b = sorted(set(b) - set(a))
diff = {}
for k in sorted(set(a) & set(b)):
    fr = [f0 + i for i, (x, y) in enumerate(zip(a[k], b[k])) if x != y]
    if fr: diff[k] = fr
def rng(fr):
    out = []; st = pv = fr[0]
    for f in fr[1:]:
        if f != pv + 1: out.append(f'{st}-{pv}' if st != pv else f'{st}'); st = f
        pv = f
    out.append(f'{st}-{pv}' if st != pv else f'{st}'); return ','.join(out)
res = {'old': A['file'], 'new': Bj['file'], 'frames': [A['f0'], A['f1']], 'objects_compared': len(set(a) & set(b)),
       'camera_diff_frames': len(diff.get('__camera__', [])), 'only_old': only_a, 'only_new': only_b,
       'diff': {k: {'n': len(v), 'frames': rng(v)} for k, v in diff.items()}}
print(json.dumps(res, ensure_ascii=False, indent=1)[:6000])
if len(sys.argv) > 3: json.dump(res, open(sys.argv[3], 'w'), ensure_ascii=False, indent=1)
