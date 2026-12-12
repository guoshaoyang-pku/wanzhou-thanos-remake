import numpy as np,subprocess,json,sys
from pathlib import Path
O=Path(__file__).resolve().parents[1];FF='/opt/homebrew/bin/ffmpeg';SRC=Path.home()/'Downloads/video-replica-BV1cQCMzXET6-4K.mp4'
cuts=[990,999,1013,1015,1089,1101,1116,1154,1166,1185,1222,1236,1262,1290,1336,1384]
def gray(p,source=False):
 c=[FF,'-v','error','-nostdin']
 if source:c+=['-ss','32.9','-copyts']
 c+=['-i',str(p),'-an','-vf',("select='gte(t,32.9999)*lt(t,46.1332)'," if source else '')+'scale=256:144,format=gray','-frames:v','394','-fps_mode','passthrough','-f','rawvideo','pipe:1']
 return np.frombuffer(subprocess.check_output(c),np.uint8).reshape(-1,144,256).astype(np.float32)
win=np.outer(np.hanning(144),np.hanning(256))
def shift(a,b):
 A=np.fft.fft2((a-a.mean())*win);B=np.fft.fft2((b-b.mean())*win);q=A*B.conj();q/=np.abs(q)+1e-6
 y,x=np.unravel_index(np.fft.ifft2(q).real.argmax(),a.shape);return [x-256 if x>128 else x,y-144 if y>72 else y]
def speed(F,a,b):
 d=np.array([shift(F[f-990],F[f-991]) for f in range(a+1,b)])
 return float(np.median(np.linalg.norm(d,axis=1))*30/256*100)
if __name__=='__main__':
 a,b=gray(SRC,True),gray(O/'SHIELD-preview-r4.mp4');assert len(a)==len(b)==394
 targets=[None,35,None,11.7,33,124,42,11.7,63,84,228,95,0,11.7,11.7];metrics={}
 for i,(x,y) in enumerate(zip(cuts,cuts[1:])):
  p=speed(a,x,y);v=speed(b,x,y);t=p if i==0 else targets[i];ok=None if t is None else (v==0 if t==0 else t*.5<=v<=t*1.5)
  metrics[f'B{i:02d}']={'source':p,'candidate':v,'target':t,'pass':ok}
  print(i,round(p,2),round(v,2),ok)
 (O/'motion_receipt.json').write_text(json.dumps(metrics,indent=2))
