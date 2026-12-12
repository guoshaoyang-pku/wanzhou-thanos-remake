# python3 cmp.py refdir renderdir out.jpg f1,f2,... [cols] [w] [label]
# each cell: source frame (top) over our render (bottom); source frames are for local review only.
import sys
from PIL import Image, ImageDraw
ref, ren, out, fr = sys.argv[1], sys.argv[2], sys.argv[3], [int(x) for x in sys.argv[4].split(',')]
cols = int(sys.argv[5]) if len(sys.argv) > 5 else 4; w = int(sys.argv[6]) if len(sys.argv) > 6 else 400
label = sys.argv[7] if len(sys.argv) > 7 else ''
h = w * 9 // 16; top = 18 if label else 0
rows = (len(fr) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * 2 * h + top), (20, 20, 20))
d0 = ImageDraw.Draw(S)
if label: d0.text((4, 3), label, fill='white')
for k, f in enumerate(fr):
    x, y = (k % cols) * w, top + (k // cols) * 2 * h
    for j, p in enumerate([f'{ref}/s_{f:04d}.jpg', f'{ren}/f_{f:04d}.png']):
        try: im = Image.open(p).convert('RGB').resize((w, h))
        except FileNotFoundError: im = Image.new('RGB', (w, h))
        dr = ImageDraw.Draw(im); dr.rectangle([0, 0, 90, 13], fill='black'); dr.text((2, 1), f"{f} {'SRC' if j == 0 else 'FX3'}", fill='yellow')
        S.paste(im, (x, y + j * h))
S.save(out, quality=88)
