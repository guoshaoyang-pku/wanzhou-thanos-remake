# 2x2 sheets: 原片(local reference only) | 上一轮 A+B | 新着色 | 新着色+epic_light+epic_grade ; + luminance stats.
# usage: ~/miniconda3/bin/python3 compare2.py [prefix=F_]
import os, sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
pre = sys.argv[1] if len(sys.argv) > 1 else 'F_'
F = ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc', 30)
shots = [('A3_f200', 'src_f200'), ('SHIELD_f1052', 'src_f1052'), ('SEG3_f1535', 'src_f1535')]
stats = {}
for tag, ref in shots:
    tiles = [(f'{D}/../refs/{ref}.png', '原片（仅对照）'), (f'{D}/renders/{pre}{tag}_r1AB.png', '上一轮 A+B'),
             (f'{D}/renders/{pre}{tag}_N.png', '新着色（三渲二）'), (f'{D}/renders/{pre}{tag}_NLG.png', '新着色+光影+后期')]
    if not all(os.path.exists(p) for p, _ in tiles):
        print('missing', tag, [p for p, _ in tiles if not os.path.exists(p)]); continue
    sheet = Image.new('RGB', (1920, 1080))
    for i, (p, lab) in enumerate(tiles):
        im = Image.open(p).convert('RGB')
        a = np.asarray(im.resize((480, 270)), np.float32) / 255
        lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        stats.setdefault(tag, {})[lab] = dict(mean=round(float(lum.mean()), 3), p5=round(float(np.percentile(lum, 5)), 3),
                                              p99=round(float(np.percentile(lum, 99)), 3), std=round(float(lum.std()), 3),
                                              sat=round(float((a.max(-1) - a.min(-1)).mean()), 3))
        t = im.resize((960, 540), Image.LANCZOS)
        d = ImageDraw.Draw(t); w = int(d.textlength(lab, font=F)) + 20
        d.rectangle((0, 0, w, 44), fill=(0, 0, 0)); d.text((10, 5), lab, font=F, fill=(255, 220, 120))
        sheet.paste(t, ((i % 2) * 960, (i // 2) * 540))
    sheet.save(f'{D}/compare2_{tag}.jpg', quality=92)
json.dump(stats, open(f'{D}/logs/compare2_stats.json', 'w'), ensure_ascii=False, indent=1)
for t, v in stats.items():
    for k, x in v.items(): print(t, k, x)
