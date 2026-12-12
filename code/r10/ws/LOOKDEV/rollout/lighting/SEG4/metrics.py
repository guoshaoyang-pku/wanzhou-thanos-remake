# SEG4 lighting metrics: luma mean / p5 / p95 (Rec.709 on display-encoded RGB, 0..1, at 480x270),
# purple share (hue 255-320 deg, sat>0.25, val>0.08), mean RGB.  usage: metrics.py <dir_of_new_pngs> [frames...]
import sys, os, json, glob
import numpy as np
from PIL import Image
D = os.path.dirname(os.path.abspath(__file__)); ROLL = os.path.normpath(os.path.join(D, '..', '..'))
SRC = f'{D}/src_small/s_{{f:04d}}.jpg'; L1B = f'{ROLL}/cloud/out/look1b/SEG4/f_{{f:04d}}.png'


def load(p):
    return np.asarray(Image.open(p).convert('RGB').resize((480, 270), Image.BILINEAR), dtype=np.float32) / 255.0


def stats(a):
    y = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    mx, mn = a.max(2), a.min(2); sat = (mx - mn) / np.maximum(mx, 1e-4)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    h = np.degrees(np.arctan2(np.sqrt(3) * (g - b), 2 * r - g - b)) % 360
    pur = ((h > 255) & (h < 320) & (sat > 0.25) & (mx > 0.08)).mean()
    return dict(mean=float(y.mean()), p5=float(np.percentile(y, 5)), p95=float(np.percentile(y, 95)), purple=float(pur),
                rgb=[round(float(v), 3) for v in a.reshape(-1, 3).mean(0)])


def err(n, s):
    return {k: (n[k] - s[k]) / max(s[k], 0.02) for k in ('mean', 'p5', 'p95')}   # relative; floor 0.02 for near-black p5


if __name__ == '__main__':
    nd = sys.argv[1]
    fr = [int(x) for x in sys.argv[2:]] or sorted(int(os.path.basename(p)[2:6]) for p in glob.glob(f'{nd}/f_*.png'))
    out = {}
    for f in fr:
        s = stats(load(SRC.format(f=f))); o = stats(load(L1B.format(f=f)))
        n = stats(load(f'{nd}/f_{f:04d}.png')) if os.path.exists(f'{nd}/f_{f:04d}.png') else None
        out[f] = dict(src=s, look1b=o, new=n, err_look1b=err(o, s), err_new=err(n, s) if n else None)
        e = out[f]['err_new'] or {}
        ok = n and all(abs(v) <= 0.15 for v in e.values())
        fmt = lambda d: f"{d['mean']:.3f}/{d['p5']:.3f}/{d['p95']:.3f} pur{d['purple']:.2f}"
        print(f, 'SRC', fmt(s), '| L1B', fmt(o), '| NEW', fmt(n) if n else '-',
              ' err', ' '.join(f"{k}{v:+.0%}" for k, v in e.items()), 'OK' if ok else '')
    json.dump(out, open(f'{nd}/metrics.json', 'w'), indent=1)
