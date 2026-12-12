#!/usr/bin/env python3
# usage: compare.py SEG f1,f2,... [--new DIR] [--tag NAME]
# triptych 原片 | look1b | 新版 -> lighting/<SEG>/cmp_fNNNN.jpg ; metrics table -> lighting/<SEG>/metrics[_TAG].md/.json
# metrics on Rec.709 luma of the display-referred PNG (0..1): mean, p5, p95; err = (new-src)/max(src, 0.02)
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
L = os.path.dirname(os.path.abspath(__file__)) + '/..'
R = L + '/..'
seg = sys.argv[1]; fr = [int(x) for x in sys.argv[2].split(',')]
newdir = f'{R}/preview/{seg}'; tag = ''
if '--new' in sys.argv: newdir = sys.argv[sys.argv.index('--new') + 1]
if '--tag' in sys.argv: tag = '_' + sys.argv[sys.argv.index('--tag') + 1]
F = ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc', 26)


def stats(p):
    a = np.asarray(Image.open(p).convert('RGB').resize((480, 270), Image.BILINEAR), dtype=np.float32) / 255
    y = a @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    m = a.reshape(-1, 3).mean(0)
    return dict(mean=float(y.mean()), p5=float(np.percentile(y, 5)), p95=float(np.percentile(y, 95)),
                rgb=[round(float(v), 3) for v in m], bt=round(float(m[2] / max(m[0], 1e-3)), 3))


rows = []; os.makedirs(f'{L}/{seg}', exist_ok=True)
for f in fr:
    tiles = [(f'{L}/src/src_{f:04d}.png', f'原片 f{f}'), (f'{R}/cloud/out/look1b/{seg}/f_{f:04d}.png', 'look1b'),
             (f'{newdir}/f_{f:04d}.png', '新版' + tag)]
    st = {}
    sheet = Image.new('RGB', (960 * 3, 540))
    for i, (p, lab) in enumerate(tiles):
        if not os.path.exists(p): continue
        s = stats(p); st[lab.split()[0]] = s
        t = Image.open(p).convert('RGB').resize((960, 540), Image.LANCZOS); dr = ImageDraw.Draw(t)
        txt = f"{lab}  μ{s['mean']:.2f} p5 {s['p5']:.2f} p95 {s['p95']:.2f} B/R {s['bt']:.2f}"
        dr.rectangle((0, 0, int(dr.textlength(txt, font=F)) + 20, 36), fill=(0, 0, 0)); dr.text((10, 3), txt, font=F, fill=(255, 220, 120))
        sheet.paste(t, (960 * i, 0))
    sheet.save(f'{L}/{seg}/cmp_f{f:04d}.jpg', quality=88)
    rows.append((f, st))
out = []
hdr = '| 帧 | 原片 μ/p5/p95 | look1b μ/p5/p95 | 新版 μ/p5/p95 | 新版误差 μ/p5/p95 | B/R 原/新 | 达标 |'
out += [hdr, '|' + '---|' * 7]
def e(n, s, k): return (n[k] - s[k]) / max(s[k], 0.02)
for f, st in rows:
    s = st.get('原片'); o = st.get('look1b'); n = st.get('新版' + tag) or st.get('新版')
    fm = lambda d: f"{d['mean']:.3f}/{d['p5']:.3f}/{d['p95']:.3f}" if d else '—'
    if s and n:
        es = [e(n, s, k) for k in ('mean', 'p5', 'p95')]
        ok = '✓' if all(abs(x) <= 0.15 for x in es) else '✗'
        er = '/'.join(f'{x*100:+.0f}%' for x in es)
    else: er, ok = '—', '—'
    out.append(f"| {f} | {fm(s)} | {fm(o)} | {fm(n)} | {er} | {s['bt'] if s else '—'}/{n['bt'] if n else '—'} | {ok} |")
open(f'{L}/{seg}/metrics{tag}.md', 'w').write('\n'.join(out) + '\n')
json.dump({str(f): st for f, st in rows}, open(f'{L}/{seg}/metrics{tag}.json', 'w'), indent=1, ensure_ascii=False)
print('\n'.join(out))
