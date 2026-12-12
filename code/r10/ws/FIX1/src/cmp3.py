"""python3 cmp3.py out.jpg refdir olddir newdir f1,f2,... [title]
Columns: original (local reference only) | previous render | FIX1 render; one row per frame. Also prints mean abs diff old->new per frame."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
out, ref, old, new, fs = sys.argv[1:6]; fs = [int(x) for x in fs.split(',')]
W, H = 480, 270
img = Image.new('RGB', (W * 3, H * len(fs))); d = ImageDraw.Draw(img)
def ld(p):
    p = Path(p)
    return Image.open(p).convert('RGB').resize((W, H)) if p.exists() else Image.new('RGB', (W, H))
for i, f in enumerate(fs):
    a = ld(f'{ref}/s_{f:04d}.png'); b = ld(f'{old}/f_{f:04d}.png'); c = ld(f'{new}/f_{f:04d}.png')
    for j, (im, t) in enumerate([(a, 'SOURCE'), (b, 'BEFORE (v5)'), (c, 'FIX1')]):
        img.paste(im, (j * W, i * H)); d.text((j * W + 6, i * H + 4), f'{t} f{f}', fill=(255, 255, 0))
    print(f, 'mean|new-old| =', round(float(np.abs(np.asarray(b, float) - np.asarray(c, float)).mean()), 2))
img.save(out, quality=88)
