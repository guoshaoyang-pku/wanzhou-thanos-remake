# usage: ~/miniconda3/bin/python3 keyframes.py pick            -> prints dispatch --frames spec (2 frames per segment)
#        ~/miniconda3/bin/python3 keyframes.py sheet RUN        -> keyframes/<SEG>_fNNNN.jpg  (原片 | look render, plus baseline if any)
import os, sys, json, subprocess
from PIL import Image, ImageDraw, ImageFont
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
R10 = os.path.normpath(os.path.join(D, '../../..'))
SEGS = 'A1 A2 A3 A4 SEG1 CLASH SEG2 SHIELD SEG3 SEG4 SEG5 SEG6'.split()
OPEN_OFF = dict(A1=-1, A2=105, A3=153, A4=228)        # local frame -> 4K frame
SRC = os.path.expanduser('~/Downloads/video-replica-BV1cQCMzXET6-4K.mp4')


def pick(seg):
    m = json.load(open(f'{D}/{seg}_look.json'))
    sh = sorted(m['shots'], key=lambda x: x['end'] - x['start'], reverse=True)
    light = {x['start']: x for x in m['light']}
    f1 = (sh[0]['start'] + sh[0]['end']) // 2
    rest = [x for x in sh[1:] if light.get(x['start'], {}).get('closeup')] or \
           [x for x in sh[1:] if 'TITAN' in light.get(x['start'], {}).get('focus', '')] or sh[1:]
    f2 = (rest[0]['start'] + rest[0]['end']) // 2 if rest else min(m['range'][1], f1 + 30)
    return sorted({f1, f2})


if sys.argv[1] == 'pick':
    print(' '.join(f"{s}:{','.join(map(str, pick(s)))}" for s in SEGS if os.path.exists(f'{D}/{s}_look.json')))
else:
    RUN = sys.argv[2]; os.makedirs(f'{D}/keyframes', exist_ok=True)
    F = ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc', 28)
    for s in SEGS:
        d = f'{D}/cloud/out/{RUN}/{s}'
        if not os.path.isdir(d): continue
        names = sorted(os.listdir(d)) if len(os.listdir(d)) < 20 else [f'f_{f:04d}.png' for f in pick(s)]   # full run: 2 picked frames
        for fn in names:
            if not fn.endswith('.png') or not os.path.exists(f'{d}/{fn}'): continue
            f = int(fn[2:6]); f4k = f + OPEN_OFF.get(s, 0)
            ref = f'{D}/keyframes/src_{f4k:04d}.png'
            if not os.path.exists(ref):
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', SRC, '-vf', f"select='eq(n,{f4k})',scale=960:540", '-vsync', '0',
                                '-frames:v', '1', ref])
            tiles = [(ref, f'原片 f{f4k}')]
            base = f'{R10}/cloud/out/full1080/{s}/f_{f:04d}.png'
            if os.path.exists(base): tiles.append((base, '定版前（full1080）'))
            tiles.append((f'{d}/{fn}', f'look1 {s} f{f}'))
            sheet = Image.new('RGB', (960 * len(tiles), 540))
            for i, (p, lab) in enumerate(tiles):
                if not os.path.exists(p): continue
                t = Image.open(p).convert('RGB').resize((960, 540), Image.LANCZOS); dr = ImageDraw.Draw(t)
                dr.rectangle((0, 0, int(dr.textlength(lab, font=F)) + 20, 40), fill=(0, 0, 0)); dr.text((10, 4), lab, font=F, fill=(255, 220, 120))
                sheet.paste(t, (960 * i, 0))
            sheet.save(f'{D}/keyframes/{s}_f{f:04d}.jpg', quality=88)
            print('sheet', s, f)
