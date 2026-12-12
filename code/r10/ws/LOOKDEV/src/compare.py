# 2x2 comparison sheets: source (local reference only) | original / +A | +A+B ; plus simple per-image stats.
import os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
D = os.path.join(os.path.dirname(__file__), '..')
F = ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc', 30)
shots = [('A3_f200', 'src_f200'), ('SHIELD_f1052', 'src_f1052'), ('SEG3_f1535', 'src_f1535')]
stats = {}
for tag, ref in shots:
    tiles = [(f'{D}/refs/{ref}.png', '原片（仅对照）'), (f'{D}/renders/{tag}_orig.png', '原版'),
             (f'{D}/renders/{tag}_A.png', '+A 角色NPR'), (f'{D}/renders/{tag}_AB.png', '+A+B 史诗后期')]
    sheet = Image.new('RGB', (1920, 1080))
    for i, (p, lab) in enumerate(tiles):
        im = Image.open(p).convert('RGB')
        a = np.asarray(im.resize((480, 270)), np.float32) / 255
        lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        stats.setdefault(tag, {})[lab] = dict(mean=round(float(lum.mean()), 3), p5=round(float(np.percentile(lum, 5)), 3),
                                              p99=round(float(np.percentile(lum, 99)), 3), contrast_std=round(float(lum.std()), 3),
                                              sat=round(float((a.max(-1) - a.min(-1)).mean()), 3))
        t = im.resize((960, 540), Image.LANCZOS)
        d = ImageDraw.Draw(t); d.rectangle((0, 0, 330, 44), fill=(0, 0, 0)); d.text((10, 5), lab, font=F, fill=(255, 220, 120))
        sheet.paste(t, ((i % 2) * 960, (i // 2) * 540))
    sheet.save(f'{D}/compare_{tag}.jpg', quality=92)
    # full-res A vs AB detail crops of the character centre for close inspection
json.dump(stats, open(f'{D}/logs/compare_stats.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(stats, ensure_ascii=False, indent=1))
