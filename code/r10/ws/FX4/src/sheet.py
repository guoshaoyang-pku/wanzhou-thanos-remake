# python3 sheet.py dir prefix a b step cols out [w]
import sys
from PIL import Image, ImageDraw
d, pre, a, b, st, cols, out = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:7]), sys.argv[7]
w = int(sys.argv[8]) if len(sys.argv) > 8 else 320
fr = list(range(a, b + 1, st))
h = w * 9 // 16
rows = (len(fr) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * h), 'black')
for k, f in enumerate(fr):
    try:
        im = Image.open(f'{d}/{pre}{f:04d}.' + ('png' if pre.startswith('f_') else 'jpg')).convert('RGB').resize((w, h))
    except FileNotFoundError:
        continue
    dr = ImageDraw.Draw(im); dr.rectangle([0, 0, 44, 14], fill='black'); dr.text((2, 1), str(f), fill='yellow')
    S.paste(im, ((k % cols) * w, (k // cols) * h))
S.save(out, quality=88)
