# python3 src/sheet.py renderdir out.jpg f1,f2,...  -> source (top) vs render (bottom) pairs, 2 pairs per row
import sys
from PIL import Image,ImageDraw
d,out,fs=sys.argv[1],sys.argv[2],[int(x) for x in sys.argv[3].split(',')]
w,h=480,270;cols=3;rows=(len(fs)+cols-1)//cols
im=Image.new('RGB',(w*cols,2*h*rows),(0,0,0))
for i,f in enumerate(fs):
 x=(i%cols)*w;y=(i//cols)*2*h
 a=Image.open(f'reference/src/s_{f:04d}.png').convert('RGB').resize((w,h));b=Image.open(f'{d}/f_{f:04d}.png').convert('RGB').resize((w,h))
 im.paste(a,(x,y));im.paste(b,(x,y+h));dr=ImageDraw.Draw(im);dr.text((x+6,y+4),f'SRC {f}',fill=(255,255,0));dr.text((x+6,y+h+4),f'R5 {f}',fill=(255,255,0))
im.save(out,quality=82)
