# usage: python metrics.py OUTDIR newdir frame,frame,...   -> triptychs + metrics table (md) per frame
import sys, os, json, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROLL = '/Users/guoshaoyang/Desktop/workdir/Ideas/wanzhou-thanos-remake/r10/ws/LOOKDEV/rollout'
SRC = os.path.expanduser('~/Downloads/video-replica-BV1cQCMzXET6-4K.mp4')
out, newd, frames = sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3].split(',')]
os.makedirs(out, exist_ok=True)
F = ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc', 24)


def src(f):
    p = f'/tmp/s3/src_{f}.png'
    if not os.path.exists(p):
        subprocess.run(['/opt/homebrew/bin/ffmpeg', '-v', 'error', '-y', '-i', SRC, '-vf', f"select='eq(n,{f})',scale=960:540",
                        '-vsync', '0', '-frames:v', '1', p])
    return p


def stats(im):
    a = np.asarray(im.convert('RGB').resize((480, 270)), np.float32) / 255.0
    l = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    rgb = a.reshape(-1, 3).mean(0)
    return dict(mean=float(l.mean()), p5=float(np.percentile(l, 5)), p95=float(np.percentile(l, 95)),
                bg=float(rgb[2] / max(rgb[0], 1e-3)))   # blue/red ratio: >1 cool, <1 warm


rows = []
for f in frames:
    tiles = [(src(f), f'原片 f{f}'), (f'{ROLL}/cloud/out/look1b/SEG3/f_{f:04d}.png', 'look1b'), (f'{newd}/f_{f:04d}.png', '新版')]
    sheet = Image.new('RGB', (960 * 3, 540)); st = []
    for i, (p, lab) in enumerate(tiles):
        if not os.path.exists(p): st.append(None); continue
        im = Image.open(p).convert('RGB').resize((960, 540), Image.LANCZOS); st.append(stats(im))
        d = ImageDraw.Draw(im); d.rectangle((0, 0, int(d.textlength(lab, font=F)) + 16, 34), fill=(0, 0, 0)); d.text((8, 4), lab, font=F, fill=(255, 220, 120))
        sheet.paste(im, (960 * i, 0))
    sheet.save(f'{out}/f{f:04d}_triptych.jpg', quality=88)
    rows.append(dict(f=f, src=st[0], l1b=st[1], new=st[2]))
json.dump(rows, open(f'{out}/metrics.json', 'w'), indent=1)


def e(a, b): return (b - a) / max(a, 0.02) * 100   # relative error, floor 0.02 to avoid blow-up on near-black p5


L = ['| 帧 | 原片 均值/p5/p95/B÷R | look1b 均值/p5/p95/B÷R | 新版 均值/p5/p95/B÷R | 新版误差 均值/p5/p95 (%) | 达标 |', '|---|---|---|---|---|---|']
for r in rows:
    s, a, n = r['src'], r['l1b'], r['new']
    fmt = lambda x: '—' if x is None else f"{x['mean']:.3f}/{x['p5']:.3f}/{x['p95']:.3f}/{x['bg']:.2f}"
    if n:
        er = [e(s[k], n[k]) for k in ('mean', 'p5', 'p95')]; ok = '✓' if all(abs(x) <= 15 for x in er) else '✗'
        es = '/'.join(f'{x:+.0f}' for x in er)
    else: es, ok = '—', ''
    L.append(f"| {r['f']} | {fmt(s)} | {fmt(a)} | {fmt(n)} | {es} | {ok} |")
open(f'{out}/metrics.md', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
