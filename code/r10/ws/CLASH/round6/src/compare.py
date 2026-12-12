# python3 src/compare.py : shot C every 6 frames, source (top) vs R5 env render (bottom); plus rendered cut MAE
from PIL import Image,ImageDraw
import numpy as np,json
fs=list(range(598,631,2));w,h=480,270;cols=4
for page in range(0,len(fs),8):
 sub=fs[page:page+8];rows=(len(sub)+cols-1)//cols;im=Image.new('RGB',(w*cols,2*h*rows))
 for i,f in enumerate(sub):
  x=(i%cols)*w;y=(i//cols)*2*h
  im.paste(Image.open(f'reference/src/s_{f:04d}.png').convert('RGB').resize((w,h)),(x,y));im.paste(Image.open(f'render/f_{f:04d}.png').convert('RGB').resize((w,h)),(x,y+h))
  d=ImageDraw.Draw(im);d.text((x+6,y+4),f'SOURCE f{f}',fill=(255,255,0));d.text((x+6,y+h+4),f'R6 f{f}',fill=(255,255,0))
 im.save(f'compare/impact_f598-630_every2_p{page//8+1}.jpg',quality=85)
def g(f):return np.asarray(Image.open(f'render/f_{f:04d}.png').convert('RGB').resize((160,90)),float)
cuts={c:{'mae_cut':abs(g(c)-g(c-1)).mean(),'mae_next':abs(g(c+1)-g(c)).mean()} for c in (563,588,702,707)}
json.dump(cuts,open('witness/render_cuts.json','w'),indent=1);print(cuts)
