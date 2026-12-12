#!/usr/bin/env python3
# Predict the effect of a per-shot scene-linear gain/tint (EPIC_cool multiply) and CDL power change on a rendered
# PNG, by inverting an AgX-like sigmoid per channel (approximation; ignores bloom/glare which are additive).
# usage: fit_grade.py SEG REF_DIR "shot:f1,f2;shot:f3" -> best (gain, pw_ratio, r, b) per shot, matching 原片 stats
import sys, os, json, itertools
import numpy as np
from PIL import Image
L = os.path.dirname(os.path.abspath(__file__)) + '/..'
MIN_EV, MAX_EV = -12.47393, 4.026069
def sig(x):
    x = np.clip(x, 0, 1)
    return np.clip(15.5*x**6 - 40.14*x**5 + 31.96*x**4 - 6.868*x**3 + 0.4298*x**2 + 0.1191*x - 0.00232, 0, 1)
_t = np.linspace(0, 1, 4097); _s = sig(_t); _s = np.maximum.accumulate(_s)
def inv(d): return np.interp(d, _s, _t)          # display -> encoded log
def load(p):
    return np.asarray(Image.open(p).convert('RGB').resize((160, 90), Image.BILINEAR), np.float32) / 255
def stats(a):
    y = a @ np.array([0.2126, 0.7152, 0.0722], np.float32); m = a.reshape(-1, 3).mean(0)
    return np.array([y.mean(), np.percentile(y, 5), np.percentile(y, 95)]), m[2] / max(m[0], 1e-3)
def apply(e, med_e, g, pw, rgb):
    # encoded e is log2(x/0.18) normalised over 16.5 stops: gain/tint shift, power scales around the median
    sh = np.log2(np.array(rgb) * g) / (MAX_EV - MIN_EV)
    return sig(med_e + pw * (e - med_e) + sh)
if __name__ == '__main__':
    seg, ref = sys.argv[1], sys.argv[2]
    res = {}
    for grp in sys.argv[3].split(';'):
        shot, fr = grp.split(':'); fr = [int(x) for x in fr.split(',')]
        data = []
        for f in fr:
            s, sbr = stats(load(f'{L}/src/src_{f:04d}.png'))
            e = inv(load(f'{ref}/f_{f:04d}.png'))
            data.append((f, s, sbr, e, np.median(e)))
        best = None
        for g, pw, rb in itertools.product(np.exp2(np.arange(-2.6, 1.01, 0.2)), np.arange(0.7, 1.81, 0.1), np.arange(0.8, 1.7, 0.08)):
            rgb = (1 / np.sqrt(rb), 1.0, np.sqrt(rb))
            cost = 0; out = []
            for f, s, sbr, e, me in data:
                n, nbr = stats(apply(e, me, g, pw, rgb))
                err = (n - s) / np.maximum(s, 0.02)
                cost += (np.abs(err) ** 2).sum() + 0.5 * np.log(nbr / sbr) ** 2
                out.append((f, [round(float(x), 3) for x in n], [f'{x*100:+.0f}%' for x in err], round(float(nbr), 3), round(float(sbr), 3)))
            if best is None or cost < best[0]: best = (cost, float(g), float(pw), float(rb), out)
        c, g, pw, rb, out = best
        res[shot] = dict(gain=round(g, 3), pw_ratio=round(pw, 2), blue_red=round(rb, 2), pred=out)
        print(shot, f'gain {g:.3f} pw x{pw:.2f} B/R tint x{rb:.2f} cost {c:.3f}')
        for o in out: print('   ', o)
    json.dump(res, open(f'{L}/{seg}/fit_{os.path.basename(ref.rstrip("/"))}.json', 'w'), indent=1)
