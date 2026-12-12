"""Per-shot global image motion (phase correlation, 256x144 gray, Hann window).
python3 speed.py <dir_with_f_%04d.png> [label]  -> prints JSON {shot: median |v| %W/s, dx, dy}
Pairs that straddle a cut are excluded."""
import sys, json, os
import numpy as np
from PIL import Image
CUTS = [730, 761, 779, 796, 836, 852, 955, 990]
NAMES = ['S20', 'S21', 'S22', 'S23', 'S24', 'S25', 'B00']
W, H = 256, 144
win = np.outer(np.hanning(H), np.hanning(W))
def load(d, f):
    p = os.path.join(d, f'f_{f:04d}.png')
    return np.asarray(Image.open(p).convert('L').resize((W, H), Image.BILINEAR), dtype=np.float64)
def shift(a, b):
    A = np.fft.fft2((a - a.mean()) * win); B = np.fft.fft2((b - b.mean()) * win)
    R = A * np.conj(B); R /= np.abs(R) + 1e-9
    r = np.fft.ifft2(R).real; y, x = np.unravel_index(np.argmax(r), r.shape)
    if y > H // 2: y -= H
    if x > W // 2: x -= W
    return x, y
def measure(d):
    out = {}; rows = {}
    for n, a, b in zip(NAMES, CUTS, CUTS[1:]):
        v = []; xs = []; ys = []
        prev = load(d, a)
        for f in range(a + 1, b):
            cur = load(d, f); x, y = shift(cur, prev); prev = cur
            sx = x / W * 100 * 30; sy = y / W * 100 * 30
            v.append(float(np.hypot(sx, sy))); xs.append(sx); ys.append(sy); rows[f] = (sx, sy)
        out[n] = {'median_speed_pctW_s': float(np.median(v)), 'median_dx': float(np.median(xs)), 'median_dy': float(np.median(ys)), 'mean_speed': float(np.mean(v)), 'pairs': len(v)}
    return out, rows
if __name__ == '__main__':
    o, rows = measure(sys.argv[1])
    print(json.dumps(o, indent=1))
    if len(sys.argv) > 2:
        json.dump({'shots': o, 'per_frame': rows}, open(sys.argv[2], 'w'), indent=1)
