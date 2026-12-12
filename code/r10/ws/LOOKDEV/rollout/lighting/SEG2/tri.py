# usage: python3 tri.py SEG f1,f2,... [tag]  -> lighting/<SEG>/tri_fNNNN.jpg + metrics_<SEG>.md/.json
# 原片 | look1b | 新版(preview/<SEG>/f_NNNN.png). metrics on luma (Rec.709, display-referred 0-1) at 480x270.
import os, sys, json, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
D = os.path.dirname(os.path.abspath(__file__)); RO = os.path.dirname(D)
SRC = os.path.expanduser('~/Downloads/video-replica-BV1cQCMzXET6-4K.mp4')
seg = sys.argv[1]; frames = [int(x) for x in sys.argv[2].split(',')]; tag = sys.argv[3] if len(sys.argv) > 3 else 'new'
od = f'{D}/{seg}'; os.makedirs(f'{D}/src', exist_ok=True); os.makedirs(od, exist_ok=True)
F = ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc', 26)


def src(f):
    p = f'{D}/src/src_{f:04d}.png'
    if not os.path.exists(p):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', SRC, '-vf', f"select='eq(n,{f})',scale=960:540", '-vsync', '0', '-frames:v', '1', p])
    return p


def met(p):
    a = np.asarray(Image.open(p).convert('RGB').resize((480, 270), Image.BILINEAR), dtype=np.float32) / 255
    y = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    m = a.reshape(-1, 3).mean(0)
    # purple share: pixels where b and r both exceed g notably
    pur = ((a[..., 2] > a[..., 1] * 1.25) & (a[..., 0] > a[..., 1] * 1.1) & (y > 0.08)).mean()
    return dict(mean=float(y.mean()), p5=float(np.percentile(y, 5)), p95=float(np.percentile(y, 95)),
                rgb=[round(float(v), 3) for v in m], purple=float(pur))


jf = f'{od}/metrics.json'; M = json.load(open(jf)) if os.path.exists(jf) else {}
for f in frames:
    tiles = [(src(f), f'原片 f{f}'), (f'{RO}/cloud/out/look1b/{seg}/f_{f:04d}.png', 'look1b'),
             (f'{RO}/preview/{seg}/f_{f:04d}.png', f'新版 {tag}')]
    sheet = Image.new('RGB', (960 * 3, 540)); r = {}
    for i, (p, lab) in enumerate(tiles):
        if not os.path.exists(p): continue
        r[['src', 'look1b', 'new'][i]] = met(p)
        t = Image.open(p).convert('RGB').resize((960, 540), Image.LANCZOS); dr = ImageDraw.Draw(t)
        dr.rectangle((0, 0, int(dr.textlength(lab, font=F)) + 20, 36), fill=(0, 0, 0)); dr.text((10, 3), lab, font=F, fill=(255, 220, 120))
        sheet.paste(t, (960 * i, 0))
    sheet.save(f'{od}/tri_f{f:04d}.jpg', quality=88)
    r['tag'] = tag; M[str(f)] = r
json.dump(M, open(jf, 'w'), indent=1)


def err(a, b): return (b - a) / max(a, 0.02) * 100


L = [f'# {seg} 指标（亮度 Y，0–1；误差 = (新−原)/原；p5 原值<0.02 时按 0.02 计）', '',
     '| 帧 | 版本 | 原 mean/p5/p95 | look1b mean/p5/p95 | 新 mean/p5/p95 | 误差 mean/p5/p95 % | 紫像素% 原/1b/新 | 达标 |', '|---|---|---|---|---|---|---|---|']
for k in sorted(M, key=int):
    r = M[k]; s, b, n = r.get('src'), r.get('look1b'), r.get('new')
    if not (s and n): continue
    e = [err(s[x], n[x]) for x in ('mean', 'p5', 'p95')]
    ok = all(abs(x) <= 15 for x in e)
    fm = lambda d: '/'.join(f"{d[x]:.3f}" for x in ('mean', 'p5', 'p95')) if d else '-'
    L.append(f"| {k} | {r['tag']} | {fm(s)} | {fm(b)} | {fm(n)} | {'/'.join(f'{x:+.0f}' for x in e)} | "
             f"{s['purple']*100:.1f}/{(b or {'purple': 0})['purple']*100:.1f}/{n['purple']*100:.1f} | {'✓' if ok else '✗'} |")
open(f'{od}/metrics.md', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))
