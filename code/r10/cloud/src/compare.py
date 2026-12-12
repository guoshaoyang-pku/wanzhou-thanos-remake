#!/usr/bin/env python3
"""compare.py RUN REMOTE_SEG:LOCAL_DIR ... -> per-segment stats of remote vs local PNGs (same frame numbers).
Metrics on 0-255 RGB: mean |diff|, 99.9th-pct |diff|, PSNR, mean-luma diff (remote-local), % pixels with |diff|>32."""
import sys, os, glob, numpy as np
from PIL import Image
C = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
run = sys.argv[1]
print('| remote | local | frames | mean abs | p99.9 abs | min PSNR dB | mean PSNR dB | luma diff | max %px>32 | worst frame |')
print('|---|---|---|---|---|---|---|---|---|---|')
for arg in sys.argv[2:]:
    seg, ldir = arg.split(':', 1)
    rows = []
    for p in sorted(glob.glob(f'{C}/out/{run}/{seg}/f_*.png')):
        q = f'{ldir}/{os.path.basename(p)}'
        if not os.path.exists(q): continue
        a = np.asarray(Image.open(p).convert('RGB'), np.float32); b = np.asarray(Image.open(q).convert('RGB'), np.float32)
        d = np.abs(a - b); mse = (d ** 2).mean()
        psnr = 99.0 if mse == 0 else 10 * np.log10(255 ** 2 / mse)
        w = np.array([.2126, .7152, .0722], np.float32)
        rows.append((os.path.basename(p), d.mean(), np.percentile(d, 99.9), psnr, float((a * w).sum(2).mean() - (b * w).sum(2).mean()), (d.max(2) > 32).mean() * 100))
    if not rows: print(f'| {seg} | {ldir} | 0 | | | | | | | |'); continue
    r = np.array([x[1:] for x in rows]); worst = rows[int(r[:, 2].argmin())][0]
    print(f'| {seg} | {os.path.relpath(ldir, os.path.dirname(C))} | {len(rows)} | {r[:,0].mean():.3f} | {r[:,1].max():.1f} | {r[:,2].min():.1f} | {r[:,2].mean():.1f} | {r[:,3].mean():+.3f} | {r[:,4].max():.3f} | {worst} |')
