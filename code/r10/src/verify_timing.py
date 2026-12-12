"""Measure a 0-11s cut against audit/LOR-TIMING.md section 4. Same metrics are run on the 4K source.
usage: python3 verify_timing.py video.mp4 [label] -> prints JSON
"""
import json, subprocess, sys, re
import numpy as np

path = sys.argv[1]; label = sys.argv[2] if len(sys.argv) > 2 else path
N = 332  # 4K f0-f331


def gray(path):
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', path, '-frames:v', str(N),
                                   '-vf', 'scale=256:144,format=gray', '-f', 'rawvideo', '-'])
    return np.frombuffer(raw, np.uint8).reshape(-1, 144, 256).astype(np.float32)


def scene_scores(path):
    out = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-frames:v', str(N), '-vf',
                          "scale=480:-1,select='gte(scene,0)',metadata=print:file=-", '-an', '-f', 'null', '-'],
                         capture_output=True, text=True).stdout
    return [float(m) for m in re.findall(r'scene_score=([\d.]+)', out)]


win = np.outer(np.hanning(144), np.hanning(256))


def shift(a, b):
    A = np.fft.fft2((a - a.mean()) * win); B = np.fft.fft2((b - b.mean()) * win)
    R = A * np.conj(B); R /= np.abs(R) + 1e-6; r = np.fft.ifft2(R).real
    y, x = np.unravel_index(r.argmax(), r.shape)
    if y > 72: y -= 144
    if x > 128: x -= 256
    return int(x), int(y)


F = gray(path); sc = scene_scores(path)
n = min(len(F), N)
res = {'label': label, 'frames': n}
cuts = [i for i, v in enumerate(sc[:240]) if v > 0.3]
res['cuts_gt0.3_f0_239'] = cuts
res['other_gt0.2'] = [i for i, v in enumerate(sc[:240]) if v > 0.2 and i not in (106, 154, 229) and not (168 <= i <= 192)]
res['E1_pass'] = all(i in cuts for i in (106, 154, 229)) and not res['other_gt0.2'] and set(cuts) <= {106, 154, 229}
sh = [shift(F[i], F[i - 1]) for i in range(1, n)]
mad = [float(np.abs(F[i] - F[i - 1]).mean()) for i in range(1, n)]
a1 = [abs(sh[i - 1][0]) + abs(sh[i - 1][1]) for i in range(1, 106)]
res['A1_locked_frac'] = round(float(np.mean([v <= 1 for v in a1])), 3)
res['A1_mad_median'] = round(float(np.median(mad[0:105])), 2)
ref = F[155][:, :90]
cur = [float(np.abs(F[i][:, :90] - ref).mean()) for i in range(155, 229)]
first = next((155 + k for k, v in enumerate(cur) if v > 4), None)
half = next((155 + k for k, v in enumerate(cur) if v > 20), None)
pk = max(cur); settle = next((155 + k for k, v in enumerate(cur) if v >= 0.95 * pk), None)
res['A3_first_edge'] = first; res['A3_half'] = half; res['A3_settle95'] = settle
res['A3_bg_shift_after188_px'] = int(sum(sh[i - 1][0] for i in range(189, 229)))
if n > 239:
    res['A4_dx_first10'] = int(sum(sh[i - 1][0] for i in range(230, 240)))
if n >= 332:
    res['A4_dx_total'] = int(sum(sh[i - 1][0] for i in range(230, 332)))
    res['A4_mad_median'] = round(float(np.median(mad[229:331])), 2)
print(json.dumps(res, ensure_ascii=False))
