"""Local source and adjacent native frames only. Never include source frames in generated reel."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
W=Path(__file__).resolve().parents[1]
a=np.load(W/'reference/source_480.npy',mmap_mode='r')
font=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',17)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
out=[]
for f,g,p,q in [(1882,1883,W/'../SEG3/frames/f1882.png',W/'frames/f_1883.png'),(2491,2492,W/'frames/f_2491.png',W/'../SEG5/frames/f2492.png')]:
 if not (p.exists() and q.exists()):continue
 x,y=[Image.open(t).convert('RGB').resize((480,270)) for t in (p,q)]
 im=Image.new('RGB',(960,584),(12,12,12));d=ImageDraw.Draw(im)
 for i,(n,v) in enumerate([(f,x),(g,y)]):
  xx=i*480;d.text((xx+8,2),f'SOURCE {n}',font=font,fill='white');im.paste(Image.fromarray(a[n-1882]),(xx,22))
  d.text((xx+8,294),f'NATIVE {n}',font=font,fill='white');im.paste(v,(xx,314))
 im.save(W/'compare'/f'seam_{f}_{g}.jpg',quality=90)
 def mae(i,j):return float(np.abs(np.asarray(i).astype(np.float32)-np.asarray(j)).mean())
 out.append({'frames':[f,g],'source_RGB_MAE':mae(a[f-1882],a[g-1882]),'native_RGB_MAE':mae(x,y),'paths':[str(p.resolve()),str(q.resolve())],'sha256':[digest(p),digest(q)]})
(W/'seam_receipt.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
