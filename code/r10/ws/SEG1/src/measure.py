import numpy as np, subprocess,json,statistics
from pathlib import Path
W=Path.cwd()
def raw(path,select):
 a=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-vf',select+',scale=256:144:flags=area,format=gray','-fps_mode','passthrough','-an','-f','rawvideo','pipe:1'])
 return np.frombuffer(a,dtype=np.uint8).reshape(-1,144,256).astype(float)
def calc(A,start):
 R=[];win=np.outer(np.hanning(144),np.hanning(256))
 for n,(x,y) in enumerate(zip(A[:-1],A[1:]),start+1):
  a=np.fft.fft2((x-x.mean())*win);b=np.fft.fft2((y-y.mean())*win)
  c=b*a.conj();z=np.fft.ifft2(c/np.maximum(np.abs(c),1e-9)).real
  j,i=np.unravel_index(z.argmax(),z.shape);dx=i if i<=128 else i-256;dy=j if j<=72 else j-144
  R.append(dict(f=n,dx=int(dx),dy=int(dy),speed=float(np.hypot(dx,dy)*30/256*100),peak=float(z.max()),mad=float(np.abs(x-y).mean()),mean=float(y.mean())))
 return R
src=Path.home()/'Downloads/video-replica-BV1cQCMzXET6-4K.mp4'
A=raw(src,"select='between(round(t*30),331,487)'");assert len(A)==157
R=calc(A,331);(W/'witness/source_phase.json').write_text(json.dumps(R,indent=2))
for x in R:
 if x['f'] in list(range(356,366))+list(range(401,409))+list(range(440,458))+list(range(480,488)):print(x)
for a,b in [(332,362),(363,404),(405,452),(453,486),(405,486)]:
 v=[r for r in R if a<r['f']<=b];print('SHOT',a,b,'median',statistics.median(r['speed'] for r in v),'peak',statistics.median(r['peak'] for r in v),'MAD',statistics.median(r['mad'] for r in v))
