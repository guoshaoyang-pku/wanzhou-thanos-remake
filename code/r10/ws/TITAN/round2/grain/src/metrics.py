import subprocess, pathlib,json,numpy as np
W=pathlib.Path(__file__).resolve().parents[1]
# interior patches: screen-left collar-facing upper plate, screen-right upper plate, central breastplate, separate cuff
rois={'left':(315,127,350,208),'right':(548,136,581,200),'chest':(406,315,474,352),'cuff':(702,347,728,385)}
def read(p):return np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-f','rawvideo','-pix_fmt','rgb24','-']),np.uint8).reshape(540,960,3).astype(float)
def hp(p):
 y=p@np.array([.2126,.7152,.0722])
 # 3x3 Laplacian residual, median absolute high-frequency / luminance
 r=y[1:-1,1:-1]-(y[:-2,1:-1]+y[2:,1:-1]+y[1:-1,:-2]+y[1:-1,2:])/4
 return dict(mean=round(y.mean(),2),std=round(r.std(),3),mad=round(float(np.median(abs(r-np.median(r)))),3),p95=round(float(np.quantile(abs(r),.95)),3),rel=round(float(r.std()/max(y.mean(),1)),4))
data={}
for p in sorted((W/'renders').glob('*.png')):
 try:a=read(p)
 except:continue
 data[p.stem]={k:hp(a[y:Y,x:X]) for k,(x,y,X,Y) in rois.items()}
 print(p.stem,[(k,v['std'],v['mean']) for k,v in data[p.stem].items()])
(W/'qa/metrics.json').write_text(json.dumps({'rois':rois,'metrics':data},indent=2))
