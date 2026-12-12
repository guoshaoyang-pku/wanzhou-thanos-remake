# usage: ~/miniconda3/bin/python3 tri.py VERSION_DIR f1 f2 ...   -> tri_fNNNN.jpg (原片 | look1b | 新版) + metrics.md/json
# metrics: Rec.709 luma of sRGB pixels (0-1), mean / P5 / P95; subtitle box (x .3-.7, y > .82) masked in all three.
# error = (new - src) / src; when src < 0.05 also shows absolute diff (P5 near black is unstable relatively).
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__)); RO = os.path.normpath(os.path.join(H, '../..'))
vdir = sys.argv[1]; frames = [int(x) for x in sys.argv[2:]]
F = ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc', 26)


def load(p): return Image.open(p).convert('RGB').resize((960, 540), Image.LANCZOS)


def stats(im):
    a = np.asarray(im).astype(np.float32) / 255.0
    y = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    m = np.ones(y.shape, bool); m[int(.82 * 540):, int(.3 * 960):int(.7 * 960)] = False
    v = y[m]
    rgb = a[m].mean(0)
    return dict(mean=float(v.mean()), p5=float(np.percentile(v, 5)), p95=float(np.percentile(v, 95)), rgb=[round(float(c), 3) for c in rgb])


rows = []
for f in frames:
    P = [(f'{H}/src/src_{f}.png', f'原片 f{f}'), (f'{RO}/cloud/out/look1b/SEG6/f_{f:04d}.png', 'look1b'),
         (f'{RO}/preview/SEG6/f_{f:04d}.png' if vdir == 'preview' else f'{vdir}/f_{f:04d}.png', '新版')]
    ims = [load(p) for p, _ in P]
    st = [stats(im) for im in ims]
    sheet = Image.new('RGB', (960 * 3, 540 + 60), (20, 20, 20))
    for i, (im, (p, lab)) in enumerate(zip(ims, P)):
        d = ImageDraw.Draw(im); d.rectangle((0, 0, int(d.textlength(lab, font=F)) + 20, 36), fill=(0, 0, 0)); d.text((10, 4), lab, font=F, fill=(255, 220, 120))
        sheet.paste(im, (960 * i, 0))
        s = st[i]; ImageDraw.Draw(sheet).text((960 * i + 10, 548), f"mean {s['mean']:.3f}  P5 {s['p5']:.3f}  P95 {s['p95']:.3f}  RGB {s['rgb']}", font=F, fill=(230, 230, 230))
    sheet.save(f'{H}/tri_f{f}.jpg', quality=88)
    r = dict(frame=f, src=st[0], look1b=st[1], new=st[2])
    r['err'] = {k: (st[2][k] - st[0][k]) / max(st[0][k], 1e-4) for k in ('mean', 'p5', 'p95')}
    r['abs'] = {k: st[2][k] - st[0][k] for k in ('mean', 'p5', 'p95')}
    rows.append(r)
json.dump(rows, open(f'{H}/metrics.json', 'w'), indent=1)
L = ['| 帧 | 原片 mean/P5/P95 | look1b mean/P5/P95 | 新版 mean/P5/P95 | 误差 mean / P5 / P95 | 达标(≤15%) |', '|---|---|---|---|---|---|']
for r in rows:
    def t(s): return f"{s['mean']:.3f} / {s['p5']:.3f} / {s['p95']:.3f}"
    ok = []
    for k in ('mean', 'p5', 'p95'):
        e = r['err'][k]; small = r['src'][k] < 0.05
        ok.append(abs(e) <= 0.15 or (small and abs(r['abs'][k]) <= 0.0075))
    es = ' / '.join(f"{r['err'][k]*100:+.0f}%" + (f" (Δ{r['abs'][k]:+.3f})" if r['src'][k] < 0.05 else '') for k in ('mean', 'p5', 'p95'))
    L.append(f"| {r['frame']} | {t(r['src'])} | {t(r['look1b'])} | {t(r['new'])} | {es} | {'✅' if all(ok) else '❌ ' + ','.join(k for k, o in zip(('mean','P5','P95'), ok) if not o)} |")
open(f'{H}/metrics.md', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
