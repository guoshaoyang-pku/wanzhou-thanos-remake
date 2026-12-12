#!/usr/bin/env python3
# usage: sheet.py SEG f1,f2,... OUT.jpg [cols=0,1,2]  -> stacks cmp_fNNNN.jpg rows (selected tiles) at small size
import sys, os
from PIL import Image
L = os.path.dirname(os.path.abspath(__file__)) + '/..'
seg, fr, out = sys.argv[1], [int(x) for x in sys.argv[2].split(',')], sys.argv[3]
cols = [int(c) for c in sys.argv[4].split(',')] if len(sys.argv) > 4 else [0, 1, 2]
w, h = 427, 240
im = Image.new('RGB', (w * len(cols), h * len(fr)))
for i, f in enumerate(fr):
    t = Image.open(f'{L}/{seg}/cmp_f{f:04d}.jpg')
    for j, c in enumerate(cols):
        im.paste(t.crop((960 * c, 0, 960 * c + 960, 540)).resize((w, h), Image.LANCZOS), (w * j, h * i))
im.save(out, quality=82)
print(out)
