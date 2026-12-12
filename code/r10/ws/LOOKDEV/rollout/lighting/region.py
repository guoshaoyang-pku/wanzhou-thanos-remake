"""Thanos armour/skin region colour. usage: region.py SEG frame [tag]  (boxes in 1920x1080 px, hand-picked per frame)"""
import sys, numpy as np
from PIL import Image
B = {('src',52): dict(armor=[(570,420,705,600),(1050,450,1230,630)], skin=[(855,225,990,420)]),
     ('src',280): dict(armor=[(480,450,840,720)], skin=[(720,60,975,360)]),
     ('A1',53): dict(armor=[(780,630,1050,750),(540,225,705,390)], skin=[(795,90,990,390)]),
     ('A4',52): dict(armor=[(675,630,1050,900)], skin=[(840,45,1110,435)])}
def meas(path, boxes):
    a = np.asarray(Image.open(path).convert('RGB').resize((1920,1080))).astype(float)/255
    out = {}
    for k, bs in boxes.items():
        px = np.concatenate([a[y0:y1, x0:x1].reshape(-1,3) for x0,y0,x1,y1 in bs])
        m = px.mean(0); out[k] = m
    return out
def fmt(m): return f'{m[0]:.3f}/{m[1]:.3f}/{m[2]:.3f}  ratio 1:{m[1]/m[0]:.2f}:{m[2]/m[0]:.2f}  luma {0.2126*m[0]+0.7152*m[1]+0.0722*m[2]:.3f}'
if __name__ == '__main__':
    seg, f = sys.argv[1], int(sys.argv[2]); tag = sys.argv[3] if len(sys.argv)>3 else ''
    s = f + dict(A1=-1, A4=228)[seg]
    S = meas(f'_src/s_{s:04d}.png', B[('src',s)]); O = meas(f'../preview/{seg}/f_{f:04d}.png', B[(seg,f)])
    for k in ('armor','skin'):
        print(f'{seg} f{f} {tag:4s} {k:5s} src {fmt(S[k])} | ours {fmt(O[k])}')
