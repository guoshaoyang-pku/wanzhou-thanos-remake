# 原片 | look1b | 新版 triptychs with metrics.  usage: sheet.py <new_dir> <out_dir> [frames...]
import sys, os, json, glob
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import metrics as M
nd, od = sys.argv[1], sys.argv[2]; os.makedirs(od, exist_ok=True)
fr = [int(x) for x in sys.argv[3:]] or sorted(int(os.path.basename(p)[2:6]) for p in glob.glob(f'{nd}/f_*.png'))
F = ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc', 22)
W, H = 960, 540
SRC4K = os.path.expanduser('~/Downloads/video-replica-BV1cQCMzXET6-4K.mp4')
for f in fr:
    ref = f'{M.D}/src_full/s_{f:04d}.png'
    if not os.path.exists(ref):
        os.makedirs(os.path.dirname(ref), exist_ok=True)
        os.system(f"/opt/homebrew/bin/ffmpeg -v error -y -ss {f/30:.4f} -i {SRC4K} -vf scale={W}:{H} -frames:v 1 {ref}")
        if not os.path.exists(ref): ref = M.SRC.format(f=f)
    tiles = [(ref, '原片', M.stats(M.load(M.SRC.format(f=f)))), (M.L1B.format(f=f), 'look1b', None), (f'{nd}/f_{f:04d}.png', '新版', None)]
    s = tiles[0][2]
    img = Image.new('RGB', (W * 3, H + 34), (20, 20, 20)); dr = ImageDraw.Draw(img)
    for i, (p, lab, st) in enumerate(tiles):
        if not os.path.exists(p): continue
        img.paste(Image.open(p).convert('RGB').resize((W, H)), (i * W, 34))
        st = st or M.stats(M.load(p)); e = M.err(st, s)
        txt = f"{lab} f{f}  均值{st['mean']:.2f} P5 {st['p5']:.2f} P95 {st['p95']:.2f} 紫{st['purple']:.2f}"
        if i: txt += '  误差 ' + ' '.join(f"{v:+.0%}" for v in e.values())
        dr.text((i * W + 8, 5), txt, font=F, fill=(255, 230, 120))
    img.save(f'{od}/f{f:04d}.jpg', quality=88)
print('sheets', len(fr), od)
