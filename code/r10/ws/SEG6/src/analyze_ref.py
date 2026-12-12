# per-frame diff stats over ref/ jpgs -> scene.txt (mean abs diff, hist corr, mean luma)
import numpy as np,glob,os
from PIL import Image
fs=sorted(glob.glob('ref/f*.jpg'))
prev=None;out=[]
for f in fs:
    n=int(os.path.basename(f)[1:5])
    im=np.asarray(Image.open(f).convert('RGB').resize((240,135)),float)
    g=im.mean(2)
    if prev is not None:
        d=abs(g-prev[0]).mean()
        h1=np.histogram(g,32,(0,255))[0];h0=np.histogram(prev[0],32,(0,255))[0]
        hc=np.corrcoef(h1,h0)[0,1]
        out.append((n,d,hc,g.mean(),im[...,0].mean(),im[...,2].mean()))
    prev=(g,)
with open('scene.txt','w') as w:
    for r in out: w.write('%d %.2f %.3f %.1f %.1f %.1f\n'%r)
