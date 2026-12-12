from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np, re, json
O=Path(__file__).resolve().parents[1];F=O/'ref'
s=(F/'scene.txt').read_text();scores={}
for n,p,t,v in re.findall(r'frame:(\d+)\s+pts:(\d+)\s+pts_time:([\d.]+)\s*\nlavfi.scene_score=([\d.]+)',s):
 n=int(n)+2492;assert round(int(p)*30/16000)==n;(scores.setdefault(n,dict(pts=int(p),score=float(v))))
assert len(scores)==488
cuts=[2492,2536,2605,2685,2799,2888,2919,2980]
a=np.stack([np.asarray(Image.open(F/f'f{n:04}.jpg').convert('L').resize((256,144)),dtype=np.float32) for n in range(2492,2980)])
win=np.outer(np.hanning(144),np.hanning(256))
def pc(a,b):
 A=np.fft.fft2((a-a.mean())*win);B=np.fft.fft2((b-b.mean())*win);q=A*B.conj();q/=np.abs(q)+1e-6;y,x=np.unravel_index(np.fft.ifft2(q).real.argmax(),a.shape)
 return [int(x-256 if x>128 else x),int(y-144 if y>72 else y)]
motion=[]
for n in range(2492,2980):
 i=n-2492;motion.append(dict(f=n,shift=pc(a[i],a[i-1]) if i else [0,0],mad=float(np.abs(a[i]-a[i-1]).mean()) if i else 0.,**scores[n]))
def stats(l,h):
 d=[r for r in motion if l<r['f']<h];xy=np.array([r['shift'] for r in d]);return dict(speed=float(np.median(np.linalg.norm(xy,axis=1))*30/256*100),p90=float(np.percentile(np.linalg.norm(xy,axis=1),90)*30/256*100),median_mad=float(np.median([r['mad'] for r in d])),net=xy.sum(0).tolist())
out={'cuts':cuts,'shots':[dict(start=l,end=h-1,**stats(l,h)) for l,h in zip(cuts,cuts[1:])],'frames':motion}
(O/'ref-metrics.json').write_text(json.dumps(out,indent=2));print(json.dumps(out['shots'],indent=2))
# Every source frame retained with PTS verification, and per-frame contact sheets for local review.
for page,start in enumerate(range(2492,2980,64)):
 fs=list(range(start,min(start+64,2980)));im=Image.new('RGB',(8*160,8*106),'black');d=ImageDraw.Draw(im)
 for i,n in enumerate(fs):
  x=i%8*160;y=i//8*106;im.paste(Image.open(F/f'f{n:04}.jpg').resize((160,90)),(x,y));d.text((x+2,y+90),f'{n} {scores[n]["score"]:.2f}',fill='white')
 im.save(F/f'all-{page+1:02}.jpg',quality=82)
