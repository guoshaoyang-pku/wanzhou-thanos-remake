# SEG5 lighting compare: metrics (luma mean, P5, P95 on Rec.709 luma 0-255) + triptychs  src | look1b | new
# usage: ~/miniconda3/bin/python3 cmp.py [--sheet NAME] [--tri] frames...   (new = preview/SEG5/f_NNNN.png)
import os, sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
D = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
L = f'{D}/lighting/SEG5'
args = sys.argv[1:]
tri = '--tri' in args; args = [a for a in args if a != '--tri']
sheet = None
if '--sheet' in args:
    i = args.index('--sheet'); sheet = args[i + 1]; del args[i:i + 2]
frames = [int(a) for a in args]
SHOT = [(2492, 2535), (2536, 2547), (2548, 2604), (2605, 2607), (2608, 2610), (2611, 2684), (2685, 2798),
        (2799, 2887), (2888, 2918), (2919, 2979)]
shot_of = lambda f: next(i for i, (a, b) in enumerate(SHOT) if a <= f <= b)


def load(p):
    return np.asarray(Image.open(p).convert('RGB').resize((480, 270), Image.BILINEAR), np.float32) if os.path.exists(p) else None


def met(a):
    if a is None: return None
    y = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    top = a[:81].reshape(-1, 3).mean(0)
    return dict(mean=float(y.mean()), p5=float(np.percentile(y, 5)), p95=float(np.percentile(y, 95)),
                sky_b_r=float(top[2] - top[0]), sat=float((a.max(2) - a.min(2)).mean()),
                purple=float(((a[..., 2] > a[..., 1] + 25) & (a[..., 0] > a[..., 1] + 10)).mean()))


def err(m, r, k):
    return (m[k] - r[k]) / max(r[k], 8.0)


try: font = ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc', 22)
except Exception: font = ImageFont.load_default()
rows = []; res = {}
for f in frames:
    P = dict(src=f'{L}/src/f_{f}.png', look1b=f'{D}/cloud/out/look1b/SEG5/f_{f:04d}.png', new=f'{D}/preview/SEG5/f_{f:04d}.png')
    A = {k: load(p) for k, p in P.items()}
    M = {k: met(a) for k, a in A.items()}
    res[f] = M; r = M['src']
    line = f'| {shot_of(f)} | {f} | {r["mean"]:.0f} / {r["p5"]:.0f} / {r["p95"]:.0f} |'
    for k in ('look1b', 'new'):
        m = M[k]
        if m is None: line += ' - | - |'; continue
        e = [err(m, r, q) for q in ('mean', 'p5', 'p95')]
        ok = 'OK' if max(abs(x) for x in e) <= 0.15 else 'X'
        line += f' {m["mean"]:.0f} / {m["p5"]:.0f} / {m["p95"]:.0f} | {e[0]:+.0%} / {e[1]:+.0%} / {e[2]:+.0%} {ok} |'
    line += f' {r["sky_b_r"]:+.0f}/{(M["new"] or M["look1b"])["sky_b_r"]:+.0f} | {r["purple"]:.2f}/{(M["new"] or M["look1b"])["purple"]:.2f} |'
    rows.append(line)
    if tri:
        W, H = 640, 360
        im = Image.new('RGB', (W * 3, H + 30), (20, 20, 20)); dr = ImageDraw.Draw(im)
        for i, k in enumerate(('src', 'look1b', 'new')):
            if os.path.exists(P[k]): im.paste(Image.open(P[k]).convert('RGB').resize((W, H), Image.LANCZOS), (i * W, 30))
            m = M[k]; t = {'src': '原片', 'look1b': 'look1b', 'new': '新版'}[k]
            if m: t += f'  均值{m["mean"]:.0f} P5 {m["p5"]:.0f} P95 {m["p95"]:.0f}'
            dr.text((i * W + 8, 3), t, fill=(255, 255, 255), font=font)
        dr.text((W * 3 - 200, 3), f'SEG5 镜{shot_of(f)} f{f}', fill=(255, 220, 120), font=font)
        im.save(f'{L}/tri_f{f}.jpg', quality=88)
print('| 镜 | 帧 | 原片 均值/P5/P95 | look1b | look1b 误差 | 新版 | 新版 误差 | 天空B-R 原/新 | 紫占比 原/新 |')
print('|---|---|---|---|---|---|---|---|---|')
print('\n'.join(rows))
json.dump(res, open(f'{L}/metrics.json', 'w'), indent=1)
if sheet:
    ims = [Image.open(f'{L}/tri_f{f}.jpg') for f in frames if os.path.exists(f'{L}/tri_f{f}.jpg')]
    w = ims[0].width // 2; h = ims[0].height // 2
    S = Image.new('RGB', (w, h * len(ims)))
    for i, x in enumerate(ims): S.paste(x.resize((w, h)), (0, i * h))
    S.save(f'{L}/{sheet}.jpg', quality=85)
