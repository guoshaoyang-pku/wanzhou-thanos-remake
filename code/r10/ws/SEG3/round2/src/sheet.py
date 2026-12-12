"""Contact sheet: per frame, source (top) over candidate (bottom). Source only for local review.
python sheet.py OUT.jpg FRAMEDIR f1 f2 ... | python sheet.py OUT.jpg FRAMEDIR range a b step"""
import sys,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
SEG=Path(__file__).resolve().parents[2]
A=np.load(SEG/'reference/source_320.npy')  # index f-1383
out,fd=sys.argv[1],Path(sys.argv[2]);a=sys.argv[3:]
fr=list(range(int(a[1]),int(a[2])+1,int(a[3]))) if a[0]=='range' else [int(x) for x in a]
cols=int(__import__('os').environ.get('COLS',6));tw=256;h=144;font=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',12)
cell=h*2+16
im=Image.new('RGB',(tw*cols,cell*((len(fr)+cols-1)//cols)),(12,15,20));d=ImageDraw.Draw(im)
def cand(f):
  for n in (f'f{f:04d}.png',f'f_{f:04d}.png'):
    p=fd/n
    if p.exists():return Image.open(p).convert('RGB').resize((tw,h))
  return Image.new('RGB',(tw,h),(80,0,0))
for j,f in enumerate(fr):
  x=j%cols*tw;y=j//cols*cell
  im.paste(Image.fromarray(A[f-1383]).resize((tw,h)),(x,y+16));im.paste(cand(f),(x,y+16+h))
  d.text((x+4,y+1),f'f{f}  top=src bottom=cand',font=font,fill='white')
im.save(out,quality=85);print(out,len(fr))
