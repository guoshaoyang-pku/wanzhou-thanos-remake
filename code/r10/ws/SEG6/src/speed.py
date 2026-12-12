"""Per-shot global image motion (phase correlation, %W/s, median of adjacent-frame shift magnitudes).
python3 speed.py framesdir out.json  (ref read from ref/f####.jpg; render from framesdir/f####.png)"""
import sys, json, numpy as np
from PIL import Image
SHOTS = {'S1': (2980, 3027), 'S2': (3033, 3089), 'S3': (3090, 3122), 'S4': (3127, 3243), 'S5': (3244, 3342)}
def load(p):
    im = np.asarray(Image.open(p).convert('L').resize((256, 144)), float)
    return (im - im.mean()) * np.outer(np.hanning(144), np.hanning(256))
def shift(a, b):
    F = np.fft.fft2(a) * np.conj(np.fft.fft2(b)); F /= np.abs(F) + 1e-9
    r = np.abs(np.fft.ifft2(F)); y, x = np.unravel_index(r.argmax(), r.shape)
    def sub(c, m, n):  # parabolic sub-pixel peak
        return 0.5 * (m - n) / (m - 2 * c + n) if (m - 2 * c + n) != 0 else 0
    sy = sub(r[y, x], r[(y - 1) % 144, x], r[(y + 1) % 144, x]); sx = sub(r[y, x], r[y, (x - 1) % 256], r[y, (x + 1) % 256])
    y = y + sy; x = x + sx
    if y > 72: y -= 144
    if x > 128: x -= 256
    return x / 256 * 100, y / 144 * 100
def series(fmt, a, b):
    out = []; prev = load(fmt % a)
    for f in range(a + 1, b + 1):
        cur = load(fmt % f); dx, dy = shift(cur, prev); out.append(np.hypot(dx, dy) * 30); prev = cur
    return out
fd, o = sys.argv[1], sys.argv[2]; res = {}
for k, (a, b) in SHOTS.items():
    r = series('ref/f%04d.jpg', a, b)
    try: m = series(fd + '/f%04d.png', a, b)
    except FileNotFoundError: m = None
    rm = float(np.median(r)); mm = float(np.median(m)) if m else None
    ok = (mm is not None) and (.5 * rm <= mm <= 1.5 * rm)   # strict ±50%
    res[k] = {'ref_median_pctW_s': round(rm, 2), 'seg6_median_pctW_s': None if mm is None else round(mm, 2), 'pass_50pct': ok}
json.dump(res, open(o, 'w'), indent=1); print(json.dumps(res, indent=1))
