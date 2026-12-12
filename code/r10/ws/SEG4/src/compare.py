import json,sys,subprocess as sp,re
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
W=Path(__file__).resolve().parents[1]
A=np.load(W/'reference/source_480.npy',mmap_mode='r');shots=json.loads((W/'src/shots.json').read_text())
font=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',16)
def compare(f,path,out):
 a=Image.fromarray(A[f-1882]).resize((960,540),Image.Resampling.LANCZOS)
 b=Image.open(path).convert('RGB');assert b.size==(960,540)
 im=Image.new('RGB',(960,1124),(12,14,20));d=ImageDraw.Draw(im)
 d.text((8,2),'SOURCE 4K PTS frame '+str(f),font=font,fill='white');im.paste(a,(0,22))
 d.text((8,563),'SEG4 generated 960x540 frame '+str(f),font=font,fill='white');im.paste(b,(0,584));im.save(out,quality=86)
def phase(a,b):
 # Hann window, FFT normalized cross-power, integer-pixel shift on 256x144.
 def g(x):return np.asarray(Image.fromarray(x).convert('L').resize((256,144),Image.Resampling.BILINEAR),dtype=np.float32)
 a,b=g(a),g(b);w=np.outer(np.hanning(144),np.hanning(256));a=(a-a.mean())*w;b=(b-b.mean())*w
 F=np.fft.rfft2(b)*np.conj(np.fft.rfft2(a));F/=np.maximum(1e-8,np.abs(F))
 c=np.fft.irfft2(F,s=(144,256));y,x=np.unravel_index(np.argmax(c),c.shape)
 if x>128:x-=256
 if y>72:y-=144
 return [float(x),float(y),float(c.max())]
def summary(A,B=None):
 out=[]
 for s in shots:
  a,b=s['a'],s['b'];row={'id':s['id'],'in':a,'out_exclusive':b}
  for k,arr,start in [('source',A,1882),('native',B,1883)]:
   if arr is None:continue
   ds=[phase(arr[f-1-start],arr[f-start]) for f in range(a+1,b)]
   vel=[np.hypot(x,y)*30*100/256 for x,y,c in ds]
   row[k+'_median_pct_width_s']=float(np.median(vel)) if vel else None
   row[k+'_p90_pct_width_s']=float(np.percentile(vel,90)) if vel else None
   row[k+'_dx_sum']=float(sum(x for x,y,c in ds));row[k+'_dy_sum']=float(sum(y for x,y,c in ds))
   row[k+'_median_peak']=float(np.median([c for x,y,c in ds])) if ds else None
  if B is not None:
   a0=row['source_median_pct_width_s'];b0=row['native_median_pct_width_s']
   row['speed_pass']=None if a0 is None else (b0==0 if a0==0 else .5*a0<=b0<=1.5*a0)
  out.append(row)
 return out
if '--full' not in sys.argv:
 for p in sorted((W/'samples').glob('f_*.png')):
  f=int(p.stem.split('_')[-1]);compare(f,p,W/'compare'/('sample_'+str(f)+'.jpg'))
 (W/'reference/motion.json').write_text(json.dumps(summary(A),indent=2))
else:
 fs=list(range(1883,2492));paths=[W/'frames'/f'f_{f:04d}.png' for f in fs]
 assert all(p.is_file() for p in paths)
 B=np.stack([np.asarray(Image.open(p).convert('RGB').resize((480,270),Image.Resampling.LANCZOS)) for p in paths])
 keys=sorted({*range(1883,2492,15),2491,*[f for s in shots for f in [s['a'],s['b']-1,*s['keys']]]})
 for f in keys:compare(f,paths[f-1883],W/'compare'/f'f_{f:04d}.jpg')
 out=summary(A,B)
 (W/'motion_metrics.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
