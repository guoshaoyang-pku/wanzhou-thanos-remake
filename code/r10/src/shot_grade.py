"""Per-shot colour grade of a render toward the source's tonal statistics (Reinhard transfer in Lab).
Only per-shot mean/std of the source are used; no source pixels enter the output.
usage: python3 shot_grade.py render.mp4 out.mp4 [strength=0.7]
Shots = render's own hard cuts (scene>0.3) + segment seams; same frame ranges are measured in the 4K source.
"""
import sys, subprocess, re, json, os
import numpy as np

src_path = os.path.expanduser('~/Downloads/video-replica-BV1cQCMzXET6-4K.mp4')
rin, rout = sys.argv[1], sys.argv[2]
k = float(sys.argv[3]) if len(sys.argv) > 3 else 0.7
W, H = 960, 540


def frames(path, n=None):
    cmd = ['ffmpeg', '-v', 'error', '-i', path, '-vf', f'scale={W}:{H}', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    i = 0
    while n is None or i < n:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3); i += 1
    p.stdout.close(); p.wait()


def rgb2lab(x):
    x = x.astype(np.float32) / 255.0
    x = np.where(x > 0.04045, ((x + 0.055) / 1.055) ** 2.4, x / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]], np.float32)
    xyz = x @ M.T / np.array([0.9505, 1.0, 1.089], np.float32)
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def lab2rgb(l):
    fy = (l[..., 0] + 16) / 116; fx = fy + l[..., 1] / 500; fz = fy - l[..., 2] / 200
    f = np.stack([fx, fy, fz], -1)
    xyz = np.where(f > 0.2069, f ** 3, (f - 16 / 116) / 7.787) * np.array([0.9505, 1.0, 1.089], np.float32)
    Mi = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]], np.float32)
    x = np.clip(xyz @ Mi.T, 0, 1)
    x = np.where(x > 0.0031308, 1.055 * x ** (1 / 2.4) - 0.055, 12.92 * x)
    return (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)


# 1) shot boundaries from the render
out = subprocess.run(['ffmpeg', '-v', 'error', '-i', rin, '-vf', "scale=480:-1,select='gte(scene,0)',metadata=print:file=-", '-an', '-f', 'null', '-'], capture_output=True, text=True).stdout
sc = [float(v) for v in re.findall(r'scene_score=([\d.]+)', out)]
N = len(sc)
cuts = [0] + [i for i, v in enumerate(sc) if v > 0.3 and i > 0] + [N]
cuts = sorted(set(cuts))
shots = [(a, b) for a, b in zip(cuts, cuts[1:]) if b > a]

# 2) per-shot stats (subsample every 3rd frame, downsampled)
def stats(path, n):
    acc = {}
    for i, fr in enumerate(frames(path, n)):
        if i % 3: continue
        s = next(j for j, (a, b) in enumerate(shots) if a <= i < b)
        lab = rgb2lab(fr[::4, ::4]).reshape(-1, 3)
        acc.setdefault(s, []).append(lab)
    res = {}
    for s, L in acc.items():
        L = np.concatenate(L); res[s] = (L.mean(0), L.std(0) + 1e-3)
    return res

S_src = stats(src_path, N); S_ren = stats(rin, N)

# 3) apply
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                        '-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p', rout], stdin=subprocess.PIPE)
log = []
for i, fr in enumerate(frames(rin, N)):
    s = next(j for j, (a, b) in enumerate(shots) if a <= i < b)
    if s in S_src and s in S_ren:
        ms, ss = S_src[s]; mr, sr = S_ren[s]
        scale = np.clip(ss / sr, 0.6, 1.6); 
        lab = rgb2lab(fr)
        g = (lab - mr) * scale + ms
        lab = lab + k * (g - lab)
        fr = lab2rgb(lab)
        if i == shots[s][0]: log.append({'shot': s, 'range': shots[s], 'src_mean': ms.round(1).tolist(), 'ren_mean': mr.round(1).tolist()})
    enc.stdin.write(fr.tobytes())
enc.stdin.close(); enc.wait()
json.dump(log, open(rout + '.grade.json', 'w'), indent=1)
print('GRADED', len(shots), 'shots ->', rout)
