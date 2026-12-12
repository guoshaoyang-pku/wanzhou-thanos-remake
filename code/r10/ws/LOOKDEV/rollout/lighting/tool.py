#!/usr/bin/env python
"""OPEN (A1-A4) lighting QA: metrics vs source + triptychs.
usage: python tool.py SEG f1,f2 [tag]     (local frame numbers; source 4K frame = local + OFF)
 -> lighting/<SEG>/tri_fNNNN.jpg (原片 | look1b | new) and appends metrics to lighting/<SEG>/metrics_<tag>.tsv
"""
import sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFont
OFF = dict(A1=-1, A2=105, A3=153, A4=228)
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H)

def load(p):
    return np.asarray(Image.open(p).convert('RGB').resize((1920, 1080), Image.LANCZOS)).astype(np.float32) / 255

def stats(a):
    m = np.ones(a.shape[:2], bool); m[820:920, 350:1570] = False   # drop subtitle band (source only has it; same mask for all)
    y = (0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2])[m]
    rgb = a[m].mean(0)
    return y.mean(), np.percentile(y, 5), np.percentile(y, 95), rgb

def main():
    seg, frs = sys.argv[1], [int(x) for x in sys.argv[2].split(',')]
    tag = sys.argv[3] if len(sys.argv) > 3 else 'new'
    font = ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc', 36)
    rows = []
    for f in frs:
        s = f + OFF[seg]
        P = [(f'原片 4K f{s}', f'{H}/_src/s_{s:04d}.png'), (f'look1b {seg} f{f}', f'{R}/cloud/out/look1b/{seg}/f_{f:04d}.png'),
             (f'{tag} {seg} f{f}', f'{R}/preview/{seg}/f_{f:04d}.png')]
        ims, st = [], []
        for lab, p in P:
            a = load(p); st.append(stats(a))
            im = Image.fromarray((a * 255).astype(np.uint8)).resize((960, 540))
            d = ImageDraw.Draw(im); d.rectangle([0, 0, 420, 46], fill=(0, 0, 0)); d.text((8, 2), lab, font=font, fill=(255, 230, 120))
            y0, y5, y95, c = st[-1]
            d.rectangle([0, 494, 960, 540], fill=(0, 0, 0))
            d.text((8, 498), f'mean {y0:.3f}  p5 {y5:.3f}  p95 {y95:.3f}  rgb {c[0]:.2f}/{c[1]:.2f}/{c[2]:.2f}', font=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc', 24), fill=(255, 255, 255))
            ims.append(im)
        out = Image.new('RGB', (2880, 540)); [out.paste(im, (960 * i, 0)) for i, im in enumerate(ims)]
        out.save(f'{H}/{seg}/tri_f{f:04d}_{tag}.jpg', quality=88)
        src = st[0]
        for name, x in zip(['look1b', tag], st[1:]):
            err = [(x[k] - src[k]) / max(src[k], 1e-3) * 100 for k in range(3)]
            rows.append(f'{seg}\t{f}\t{s}\t{name}\t' + '\t'.join(f'{v:.3f}' for v in x[:3]) + '\t' + '\t'.join(f'{e:+.0f}%' for e in err)
                        + f'\t{x[3][0]:.3f}/{x[3][1]:.3f}/{x[3][2]:.3f}\tsrc\t' + '\t'.join(f'{v:.3f}' for v in src[:3]) + f'\t{src[3][0]:.3f}/{src[3][1]:.3f}/{src[3][2]:.3f}')
    with open(f'{H}/{seg}/metrics_{tag}.tsv', 'a') as fh:
        fh.write('\n'.join(rows) + '\n')
    print('seg\tf\tsrc4k\tver\tmean\tp5\tp95\tΔmean\tΔp5\tΔp95\trgb\t\tsrc_mean\tsrc_p5\tsrc_p95\tsrc_rgb')
    print('\n'.join(rows))

main()
