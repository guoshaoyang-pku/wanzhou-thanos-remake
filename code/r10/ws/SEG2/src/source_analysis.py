import subprocess,json,re,math,statistics
from pathlib import Path
import numpy as np
W=Path.cwd();F=Path.home()/'Downloads/video-replica-BV1cQCMzXET6-4K.mp4'
raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(F),'-an','-vf',"select='between(round(t*30),729,990)',scale=256:144:flags=area",'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1'])
a=np.frombuffer(raw,np.uint8).reshape(-1,144,256,3);assert len(a)==262
g=a.mean(3).astype(np.float32);win=np.outer(np.hanning(144),np.hanning(256))
def phase(x,y):
 x=np.fft.fft2((x-x.mean())*win);y=np.fft.fft2((y-y.mean())*win);z=x*y.conj();z/=np.abs(z)+1e-6
 b=np.fft.ifft2(z).real;v,u=np.unravel_index(b.argmax(),b.shape);return [int(u-256 if u>128 else u),int(v-144 if v>72 else v),float(b.max())]
sc={round(float(t)*30):float(v) for t,v in re.findall(r'pts_time:([\d.]+).*?lavfi.scene_score=([\d.]+)',(W/'reference/scene_scores.txt').read_text(),re.S)}
M={int(x['file'][2:6]):x for x in map(json.loads,(W/'witness/source_masks.jsonl').read_text().splitlines())}
rows=[]
for i,x in enumerate(a):
 f=i+729;R,G,B=x.transpose(2,0,1).astype(float)
 r={'f':f,'scene':sc.get(f),'mean':x.mean((0,1)).tolist(),'white':float(np.mean(x.min(2)>235)),'dark':float(np.mean(x.max(2)<30)),'blue':float(np.mean((B>R+30)&(B>G+12))),'purple':float(np.mean((B>G+15)&(R>G+10))),'pink':float(np.mean((R>G+30)&(B>G+15))),'mae':float(np.abs(g[i]-g[i-1]).mean()) if i else None,'shift':phase(g[i],g[i-1]) if i else None,'mask':M[f]}
 rows.append(r)
 if f in range(756,781) or f in range(830,857) or f in [730,735,743,753,779,786,795,796,805,820,850,852,868,884,900,928,948,954,955,970,982,989,990]:
  print(f,'score',round(r['scene'] or 0,3),'RGB',list(map(lambda z:round(z),r['mean'])),'w/b/pink',*[round(r[k],2) for k in ['white','blue','pink']],'shift',r['shift'],'mae',round(r['mae'] or 0,2))
# cut/fx candidates from measured scene changes and color: f761 remains uncertain.
cuts=[730,761,779,796,852,955,990]
print('PER SHOT',[(x,y,float(np.median([np.linalg.norm(rows[f-729]['shift'][:2]) for f in range(x+1,y)]))*30/256*100) for x,y in zip(cuts,cuts[1:])])
(W/'reference/source_analysis.json').write_text(json.dumps(rows,indent=2))
