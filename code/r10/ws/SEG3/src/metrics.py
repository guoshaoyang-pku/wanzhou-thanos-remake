from pathlib import Path
import numpy as np, subprocess,json,re
from PIL import Image,ImageDraw,ImageFont
O=Path(__file__).resolve().parents[1];R=O/'reference';FF='/opt/homebrew/bin/ffmpeg';SRC=Path.home()/'Downloads/video-replica-BV1cQCMzXET6-4K.mp4'
p=subprocess.run([FF,'-hide_banner','-v','info','-ss','46.0','-copyts','-i',str(SRC),'-an','-vf',"select='gte(t,46.0999)*lt(t,62.8000)',scale=480:-1,select='gte(scene,0)',metadata=print:file=-",'-frames:v','501','-fps_mode','passthrough','-f','null','-'],capture_output=True,text=True,check=True).stdout
score={};f=None
for l in p.splitlines():
 if 'pts_time:' in l:f=round(float(l.split('pts_time:')[-1].split()[0])*30)
 if 'scene_score=' in l and f is not None:score[f]=float(l.split('scene_score=')[-1])
print('scores',len(score),[(f,round(v,3)) for f,v in score.items() if v>.075])
(R/'scene_scores.json').write_text(json.dumps(score,indent=1))
def gray(path,source=False):
 c=[FF,'-v','error','-nostdin']
 if source:c+=['-ss','46.0','-copyts']
 c+=['-i',str(path),'-an','-vf',("select='gte(t,46.1332)*lt(t,62.7666)'," if source else '')+'scale=256:144,format=gray','-frames:v','499','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','gray','pipe:1']
 return np.frombuffer(subprocess.check_output(c),np.uint8).reshape(-1,144,256).astype(np.float32)
win=np.outer(np.hanning(144),np.hanning(256))
def shift(a,b):
 A=np.fft.fft2((a-a.mean())*win);B=np.fft.fft2((b-b.mean())*win);q=A*B.conj();q/=np.abs(q)+1e-6;y,x=np.unravel_index(np.fft.ifft2(q).real.argmax(),a.shape);return [x-256 if x>128 else x,y-144 if y>72 else y]
cuts=[1384,1433,1457,1584,1596,1617,1883]
def measure(G,a,b):
 x=np.array([shift(G[f-1384],G[f-1385]) for f in range(a+1,b)])
 v=np.linalg.norm(x,axis=1)*30/256*100
 return {'median_speed':float(np.median(v)),'p90_speed':float(np.percentile(v,90)),'sum_xy':x.sum(axis=0).tolist(),'median_xy':np.median(x,axis=0).tolist(),'mad':float(np.median([np.abs(G[f-1384]-G[f-1385]).mean() for f in range(a+1,b)]))}
if __name__=='__main__':
 g=gray(SRC,True);assert len(g)==499
 out={f'C{i}':measure(g,a,b) for i,(a,b) in enumerate(zip(cuts,cuts[1:]))}
 (R/'motion.json').write_text(json.dumps(out,indent=1));print(out)
