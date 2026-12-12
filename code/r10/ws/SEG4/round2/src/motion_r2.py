"""Per-shot camera speed (phase correlation, %frame-width/s) on rendered frames vs source (same method as round 1
reference/motion.json: 256x144 gray, Hann window). python motion_r2.py FRAMEDIR SEG(3|4) OUT.json"""
import sys,json,numpy as np,subprocess
from pathlib import Path
from PIL import Image
fd=Path(sys.argv[1]);seg=sys.argv[2];out=Path(sys.argv[3])
CUTS={'3':[1384,1433,1457,1584,1596,1617,1883],'4':[1883,1923,1929,1961,2004,2041,2042,2105,2126,2159,2231,2269,2302,2403,2448,2460,2492]}
cuts=json.loads(sys.argv[4]) if len(sys.argv)>4 else CUTS[seg]
win=np.outer(np.hanning(144),np.hanning(256))
def shift(a,b):
    A=np.fft.fft2((a-a.mean())*win);B=np.fft.fft2((b-b.mean())*win);q=A*B.conj();q/=np.abs(q)+1e-6
    y,x=np.unravel_index(np.fft.ifft2(q).real.argmax(),a.shape);return [x-256 if x>128 else x,y-144 if y>72 else y]
def load(f):
    for n in (f'f_{f:04d}.png',f'f{f:04d}.png'):
        p=fd/n
        if p.exists():return np.asarray(Image.open(p).convert('L').resize((256,144),Image.BILINEAR),np.float32)
    raise FileNotFoundError(f)
def src_gray(a,b):
    FF='/opt/homebrew/bin/ffmpeg';SRC=Path.home()/'Downloads/video-replica-BV1cQCMzXET6-4K.mp4'
    t0=(a-0.5)/30;t1=(b-0.5)/30
    c=[FF,'-v','error','-nostdin','-ss',f'{max(0,t0-1):.3f}','-copyts','-i',str(SRC),'-an','-vf',f"select='gte(t,{t0:.4f})*lt(t,{t1:.4f})',scale=256:144,format=gray",'-fps_mode','passthrough','-f','rawvideo','-pix_fmt','gray','pipe:1']
    g=np.frombuffer(subprocess.check_output(c),np.uint8).reshape(-1,144,256).astype(np.float32);assert len(g)==b-a,(len(g),a,b);return g
res={}
G={f:load(f) for f in range(cuts[0],cuts[-1])}
S=src_gray(cuts[0],cuts[-1])
for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
    if b-a<3:continue
    def m(get):
        d=np.array([shift(get(f),get(f-1)) for f in range(a+1,b)]);v=np.linalg.norm(d,axis=1)*30/256*100
        return dict(median=float(np.median(v)),p90=float(np.percentile(v,90)),mean=float(v.mean()))
    c=m(lambda f:G[f]);s=m(lambda f:S[f-cuts[0]])
    t=s['median'];ok=(c['median']<=3 if t<=3 else .5*t<=c['median']<=1.5*t)
    res[f'S{i}_{a}-{b-1}']=dict(source=s,candidate=c,ratio=(c['median']/t if t>0 else None),pass50=bool(ok))
    print(f'S{i} {a}-{b-1} src {s["median"]:.1f} cand {c["median"]:.1f} pass {ok}')
out.write_text(json.dumps(res,indent=1))
