# diffimg.py RUN SEG LOCALDIR FRAME -> compare/<SEG>_f<FRAME>.jpg (top: remote|local, bottom: |diff|x4 | per-frame stats)
import sys,numpy as np
from PIL import Image
run,seg,L,f=sys.argv[1:5]; f=int(f)
a=np.asarray(Image.open(f'out/{run}/{seg}/f_{f:04d}.png').convert('RGB'),np.float32); b=np.asarray(Image.open(f'{L}/f_{f:04d}.png').convert('RGB'),np.float32)
d=np.abs(a-b); print(seg,f,'mean',d.mean().round(2),'luma remote/local',a.mean().round(2),b.mean().round(2))
dd=np.clip(d.max(2)*4,0,255).astype(np.uint8)
img=np.concatenate([np.concatenate([a,b],1),np.concatenate([np.stack([dd]*3,2),np.zeros_like(a)],1)],0).astype(np.uint8)
Image.fromarray(img).resize((1920,1080)).save(f'compare/{seg}_f{f}.jpg',quality=85)
