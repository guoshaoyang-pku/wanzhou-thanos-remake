#!/usr/bin/env python3
# usage: grab_src.py f1 f2 ... -> lighting/src/src_NNNN.png (1920x1080, source 4K frame index n)
import sys, os, subprocess, glob
D = os.path.dirname(os.path.abspath(__file__)) + '/../src'
SRC = os.path.expanduser('~/Downloads/video-replica-BV1cQCMzXET6-4K.mp4')
fr = sorted({int(x) for a in sys.argv[1:] for x in a.split(',')})
fr = [f for f in fr if not os.path.exists(f'{D}/src_{f:04d}.png')]
if not fr: sys.exit(0)
for p in glob.glob(f'{D}/tmp_*.png'): os.remove(p)
sel = '+'.join(f'eq(n\\,{f})' for f in fr)
subprocess.run(['/opt/homebrew/bin/ffmpeg', '-v', 'error', '-y', '-i', SRC, '-vf', f"select='{sel}',scale=1920:1080",
                '-vsync', '0', f'{D}/tmp_%03d.png'], check=True)
for i, f in enumerate(fr, 1):
    os.rename(f'{D}/tmp_{i:03d}.png', f'{D}/src_{f:04d}.png')
print('grabbed', fr)
