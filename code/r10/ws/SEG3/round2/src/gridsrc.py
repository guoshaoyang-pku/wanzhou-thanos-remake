"""Source frames with a 10% grid for reading subject u/v (local review only).
python gridsrc.py OUT.jpg f1 f2 ...  (optional env CAND=framedir to overlay candidate below)"""
import sys,os,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
SEG=Path(__file__).resolve().parents[2];A=np.load(SEG/'reference/source_320.npy')
out=sys.argv[1];fr=[int(x) for x in sys.argv[2:]];W,H=480,270;cols=int(os.environ.get('COLS',3))
cand=os.environ.get('CAND');rows_per=2 if cand else 1
font=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',11)
def grid(im,label):
  d=ImageDraw.Draw(im)
  for i in range(1,10):
    c=(255,255,0) if i==5 else (255,60,60)
    d.line([(W*i/10,0),(W*i/10,H)],fill=c,width=1);d.line([(0,H*i/10),(W,H*i/10)],fill=c,width=1)
    d.text((W*i/10+2,2),f'.{i}',font=font,fill=(255,255,0));d.text((2,H*i/10+1),f'.{i}',font=font,fill=(255,255,0))
  d.text((W-90,H-14),label,font=font,fill='white');return im
cells=[]
for f in fr:
  a=grid(Image.fromarray(A[f-1383]).resize((W,H)),f'src {f}')
  if cand:
    p=Path(cand)/f'f{f:04d}.png'
    if not p.exists():p=Path(cand)/f'f_{f:04d}.png'
    b=Image.open(p).convert('RGB').resize((W,H)) if p.exists() else Image.new('RGB',(W,H),(60,0,0))
    c=Image.new('RGB',(W,2*H));c.paste(a,(0,0));c.paste(grid(b,f'cand {f}'),(0,H));a=c
  cells.append(a)
ch=cells[0].height;im=Image.new('RGB',(W*cols,ch*((len(cells)+cols-1)//cols)),(0,0,0))
for j,c in enumerate(cells):im.paste(c,(j%cols*W,j//cols*ch))
im.save(out,quality=88);print(out)
