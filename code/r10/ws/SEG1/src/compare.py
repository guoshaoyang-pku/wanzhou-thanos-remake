import json,statistics,math,subprocess
from pathlib import Path
import numpy as np
W=Path(__file__).resolve().parents[1]
def raw(path):
 a=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-vf','scale=256:144:flags=area,format=gray','-an','-f','rawvideo','pipe:1'])
 return np.frombuffer(a,dtype=np.uint8).reshape(-1,144,256).astype(float)
A=raw(W/'SEG1-R10-960x540.mp4');assert len(A)==155
R=[];win=np.outer(np.hanning(144),np.hanning(256))
for n,(x,y) in enumerate(zip(A[:-1],A[1:]),333):
 a=np.fft.fft2((x-x.mean())*win);b=np.fft.fft2((y-y.mean())*win);c=b*a.conj();z=np.fft.ifft2(c/np.maximum(np.abs(c),1e-9)).real
 j,i=np.unravel_index(z.argmax(),z.shape);dx=i if i<=128 else i-256;dy=j if j<=72 else j-144
 R.append(dict(f=n,dx=int(dx),dy=int(dy),speed=float(np.hypot(dx,dy)*30/256*100),peak=float(z.max()),mad=float(np.abs(x-y).mean())))
(W/'witness/candidate_phase.json').write_text(json.dumps(R,indent=2))
src=json.loads((W/'witness/source_phase.json').read_text())
def med(rows,a,b,key):
 return statistics.median(x[key] for x in rows if a<x['f']<=b)
def masks(p):
 return {int(Path(x['file']).stem.split('_')[-1]):x for x in map(json.loads,(W/p).read_text().splitlines())}
a=masks('witness/source_masks.jsonl');b=masks('witness/candidate_masks.jsonl')
rows=[]
for f in range(332,487):
 aa=sorted(a[f]['instances'],key=lambda i:i['n'],reverse=True);bb=sorted(b[f]['instances'],key=lambda i:i['n'],reverse=True)
 # largest detected instance; two-person shot can merge both masks;
 # report all raw boxes for review and avoid interpreting as per-bone geometry.
 r=dict(f=f,source_boxes=[i['bbox'] for i in aa],candidate_boxes=[i['bbox'] for i in bb])
 if aa and bb:
  x,y=aa[0]['bbox'],bb[0]['bbox'];p=x[2]-x[0];q=x[3]-x[1]
  r.update(width_rel=(y[2]-y[0])/p-1,height_rel=(y[3]-y[1])/q-1,source_uv=[(x[0]+x[2])/2,(x[1]+x[3])/2],candidate_uv=[(y[0]+y[2])/2,(y[1]+y[3])/2])
  r['pass_size']=abs(r['width_rel'])<=.2 and abs(r['height_rel'])<=.2
 rows.append(r)
shots=[]
for l,h in [(332,362),(363,404),(405,486)]:
 v=[r for r in rows if l<=r['f']<=h];ok=[r for r in v if 'width_rel' in r]
 ss=med(src,l,h,'speed');cs=med(R,l,h,'speed')
 shots.append(dict(frames=[l,h],source_speed=ss,candidate_speed=cs,source_peak=med(src,l,h,'peak'),candidate_peak=med(R,l,h,'peak'),speed_pass=abs(cs-ss)<=.5*ss,source_mad=med(src,l,h,'mad'),candidate_mad=med(R,l,h,'mad'),mask_pairs=len(ok),size_pass=sum(r['pass_size'] for r in ok),width_median_abs_rel=statistics.median(abs(r['width_rel']) for r in ok) if ok else None,height_median_abs_rel=statistics.median(abs(r['height_rel']) for r in ok) if ok else None))
out={'shots':shots,'rows':rows}
(W/'witness/compare.json').write_text(json.dumps(out,indent=2));print(json.dumps(shots,indent=2))
for r in rows:
 if r['f'] in [332,347,362,363,376,404,405,427,457,486]:print(r)
