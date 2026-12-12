# python3 grid.py out.jpg dir prefix cols f1 f2...
import sys
from PIL import Image,ImageDraw
out,d,pre,cols=sys.argv[1:5];cols=int(cols);fs=[int(x) for x in sys.argv[5:]]
W,H=320,180;rows=(len(fs)+cols-1)//cols;img=Image.new('RGB',(W*cols,H*rows))
for i,f in enumerate(fs):
  try:a=Image.open(f'{d}/{pre}{f:04d}.png').convert('RGB').resize((W,H))
  except Exception: continue
  img.paste(a,((i%cols)*W,(i//cols)*H));ImageDraw.Draw(img).text(((i%cols)*W+4,(i//cols)*H+3),str(f),fill=(255,255,0))
img.save(out,quality=85)
