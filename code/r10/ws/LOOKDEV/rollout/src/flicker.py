# Per-segment temporal flicker check of a rendered look run vs the pre-look baseline.
# usage: ~/miniconda3/bin/python3 flicker.py [RUN=look1]
# For every frame f (not a shot start from <SEG>_look.json) it measures the luma change f-1 -> f, globally and on a 6x4 grid,
# in the look render AND in the baseline (cloud/out/full1080 PNGs; OPEN shots: decoded from OPEN_v6 video).
# A frame is flagged when the look jump is large and clearly larger than the baseline jump (i.e. introduced by the look).
import os, sys, json, glob, subprocess
import numpy as np
from PIL import Image
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
R10 = os.path.normpath(os.path.join(D, '../../..'))
RUN = sys.argv[1] if len(sys.argv) > 1 else 'look1'
W, H, GX, GY = 240, 136, 12, 8
SEGS = 'A1 A2 A3 A4 SEG1 CLASH SEG2 SHIELD SEG3 SEG4 SEG5 SEG6'.split()
OPEN_OFF = dict(A1=(1, 0), A2=(1, 106), A3=(1, 154), A4=(1, 229))   # local first frame, offset in OPEN video


def luma(img):
    a = np.asarray(img.convert('RGB').resize((W, H), Image.BILINEAR), np.float32) / 255
    return a @ np.array([0.2126, 0.7152, 0.0722], np.float32)


def grid(l):
    return l.reshape(GY, H // GY, GX, W // GX).mean((1, 3))


def open_video_frames(n0, n):
    p = f'{R10}/merge/open_v3/OPEN_v6_1080p_video.mp4'
    cmd = ['ffmpeg', '-v', 'error', '-i', p, '-vf', f"select='between(n,{n0},{n0 + n - 1})',scale={W}:{H}", '-vsync', '0',
           '-pix_fmt', 'gray', '-f', 'rawvideo', '-']
    raw = subprocess.run(cmd, capture_output=True).stdout
    # gray is BT.601 luma; good enough for a jump comparison
    return [np.frombuffer(raw[i * W * H:(i + 1) * W * H], np.uint8).reshape(H, W).astype(np.float32) / 255 for i in range(len(raw) // (W * H))]


out = {}
for seg in SEGS:
    js = f'{D}/{seg}_look.json'
    if not os.path.exists(js): continue
    meta = json.load(open(js)); a, b = meta['range']; cuts = {x['start'] for x in meta['shots']}
    files = {f: f'{D}/cloud/out/{RUN}/{seg}/f_{f:04d}.png' for f in range(a, b + 1)}
    if not all(os.path.exists(p) for p in files.values()):
        out[seg] = 'incomplete'; continue
    L = [luma(Image.open(files[f])) for f in range(a, b + 1)]
    if seg in OPEN_OFF:
        Bf = open_video_frames(OPEN_OFF[seg][1], b - a + 1)
    else:
        bd = f'{R10}/cloud/out/full1080/{seg}'
        Bf = [luma(Image.open(f'{bd}/f_{f:04d}.png')) if os.path.exists(f'{bd}/f_{f:04d}.png') else None for f in range(a, b + 1)]
    # single-frame pops: spike(f) = |x(f) - (x(f-1)+x(f+1))/2| per grid cell; flicker shows as a spike, smooth motion does not
    G = [grid(x) for x in L]; GB = [grid(x) if x is not None else None for x in Bf]
    spikes = []
    for i in range(1, len(L) - 1):
        f = a + i
        if f in cuts or (f + 1) in cuts: continue
        sp = float(np.abs(G[i] - (G[i - 1] + G[i + 1]) / 2).max())
        sb = float(np.abs(GB[i] - (GB[i - 1] + GB[i + 1]) / 2).max()) if i + 1 < len(GB) and all(GB[j] is not None for j in (i - 1, i, i + 1)) else 0.0
        if sp > max(0.08, 1.6 * sb + 0.04): spikes.append(dict(frame=f, spike=round(sp, 3), spike_base=round(sb, 3)))
    flags, series = [], []
    for i in range(1, len(L)):
        f = a + i
        dl = float(L[i].mean() - L[i - 1].mean()); gl = np.abs(grid(L[i]) - grid(L[i - 1])).max()
        if i < len(Bf) and Bf[i] is not None and Bf[i - 1] is not None:
            db = float(Bf[i].mean() - Bf[i - 1].mean()); gb = np.abs(grid(Bf[i]) - grid(Bf[i - 1])).max()
        else:
            db, gb = 0.0, 0.0
        series.append((f, round(dl, 4), round(db, 4), round(float(gl), 4), round(float(gb), 4)))
        if f in cuts: continue
        if (abs(dl) > 0.025 and abs(dl) - abs(db) > 0.015) or (gl > 0.08 and gl - gb > 0.05):
            flags.append(dict(frame=f, d_mean=round(dl, 3), d_mean_base=round(db, 3), d_cell=round(float(gl), 3), d_cell_base=round(float(gb), 3)))
    out[seg] = dict(frames=b - a + 1, cuts=sorted(cuts), flagged=flags, spikes=spikes,
                    max_abs_d_mean=max(abs(x[1]) for x in series if x[0] not in cuts) if series else 0)
    print(seg, len(flags), 'jumps', len(spikes), 'spikes', [(x['frame'], x['spike']) for x in spikes][:40])
json.dump(out, open(f'{D}/logs/flicker_{RUN}.json', 'w'), indent=1)
