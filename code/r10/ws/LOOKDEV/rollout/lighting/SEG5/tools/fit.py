# Estimate per-frame exposure shift (stops) and log-contrast factor that bring a rendered PNG's luma mean/P5/P95
# to the source's, assuming AgX-like display curve (log2 domain, Troy's polynomial approx). First guess only.
# usage: python fit.py RUN_DIR frames...
import sys, os, numpy as np
from PIL import Image
L = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
run = sys.argv[1]; frames = [int(x) for x in sys.argv[2:]]
lo, hi = -12.47393, 4.026069
def f(Lg):
    x = np.clip((Lg - lo) / (hi - lo), 0, 1)
    return np.clip(15.5*x**6 - 40.14*x**5 + 31.96*x**4 - 6.868*x**3 + 0.4298*x**2 + 0.1191*x - 0.00232, 0, 1)
grid = np.linspace(lo, hi, 4000); fg = np.maximum.accumulate(f(grid))
finv = lambda y: np.interp(y, fg, grid)
def lum(p):
    a = np.asarray(Image.open(p).convert('RGB').resize((480, 270)), np.float32) / 255
    return a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
def st(y): return np.array([y.mean(), np.percentile(y, 5), np.percentile(y, 95)]) * 255
for fr in frames:
    ys = lum(f'{L}/src/f_{fr}.png'); yr = lum(f'{run}/f_{fr:04d}.png')
    t = st(ys); Lr = finv(yr); Lm = np.median(Lr)
    best = None
    for d in np.arange(-3, 1.51, 0.05):
        for c in np.arange(0.8, 2.01, 0.025):
            s = st(f(c * (Lr - Lm) + Lm + d))
            e = np.abs(s - t) / np.maximum(t, 8)
            sc = e.max() + 0.2 * e.mean()
            if best is None or sc < best[0]: best = (sc, d, c, s, e)
    sc, d, c, s, e = best
    print(f'{fr}: src {t.round(0)} now {st(yr).round(0)} -> exposure {d:+.2f} stops, logcontrast x{c:.3f} -> {s.round(0)} err {np.round(e*100)}')
