from pathlib import Path
import numpy as np, json
from PIL import Image
O=Path(__file__).resolve().parents[1]
cuts=[990,999,1013,1015,1089,1101,1116,1154,1166,1185,1222,1236,1262,1290,1336,1384]
win=np.outer(np.hanning(144),np.hanning(256))
def shift(a,b):
 A=np.fft.fft2((a-a.mean())*win);B=np.fft.fft2((b-b.mean())*win)
 R=A*np.conj(B);R/=np.abs(R)+1e-6;r=np.fft.ifft2(R).real
 y,x=np.unravel_index(r.argmax(),r.shape)
 return int(x-256 if x>128 else x),int(y-144 if y>72 else y)
def measures(F):
 gray=np.array([np.asarray(Image.fromarray(f).resize((256,144),Image.Resampling.BILINEAR).convert('L'),np.float32) for f in F])
 res={}
 for k,(a,b) in enumerate(zip(cuts,cuts[1:])):
  sh=np.array([shift(gray[i-990],gray[i-991]) for i in range(a+1,b)])
  mad=[float(np.abs(gray[i-990]-gray[i-991]).mean()) for i in range(a+1,b)]
  res[f'B{k}']={'start':a,'end_exclusive':b,'frames':b-a,'median_pct_w_s':float(np.median(np.linalg.norm(sh,axis=1))*30/256*100),'median_xy':np.median(sh,axis=0).tolist(),'sum_xy':sh.sum(axis=0).tolist(),'mad':float(np.median(mad)),'shifts':sh.tolist()}
 return res
if __name__=='__main__':
 q=measures(np.load(O/'reference/source_320.npy'))
 (O/'reference/metrics.json').write_text(json.dumps(q,indent=2))
 for k,v in q.items(): print(k,*[v[a] for a in ['start','end_exclusive','median_pct_w_s','median_xy','sum_xy','mad']])
