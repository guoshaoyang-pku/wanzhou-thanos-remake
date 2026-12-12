from pathlib import Path
import numpy as np, subprocess,json,re,hashlib
from PIL import Image,ImageDraw,ImageFont
from source_metrics import shift,cuts
O=Path(__file__).resolve().parents[1]
FF='/opt/homebrew/bin/ffmpeg';FP='/opt/homebrew/bin/ffprobe'
SRC=Path.home()/'Downloads/video-replica-BV1cQCMzXET6-4K.mp4'
video=O/'SHIELD-preview.mp4'
def gray(p,source=False):
 c=[FF,'-v','error','-nostdin']
 if source:c+=['-ss','32.9','-copyts']
 c+=['-i',str(p),'-an','-vf',("select='gte(t,32.9999)*lt(t,46.1332)'," if source else '')+'scale=256:144,format=gray','-frames:v','394','-fps_mode','passthrough','-f','rawvideo','pipe:1']
 return np.frombuffer(subprocess.check_output(c),np.uint8).reshape(-1,144,256).astype(np.float32)
def metric(F,a,b):
 sh=np.array([shift(F[i-990],F[i-991]) for i in range(a+1,b)])
 mad=[float(np.abs(F[i-990]-F[i-991]).mean()) for i in range(a+1,b)]
 return {'median_pct_w_s':float(np.median(np.linalg.norm(sh,axis=1))*30/256*100),'sum_xy':sh.sum(axis=0).tolist(),'mad':float(np.median(mad))}
def scene_score(p):
 out=subprocess.run([FF,'-v','error','-nostdin','-i',str(p),'-vf',"scale=480:-1,select='gte(scene,0)',metadata=print:file=-",'-an','-f','null','-'],capture_output=True,text=True,check=True).stdout
 return [float(v) for v in re.findall(r'scene_score=([\d.]+)',out)]
src=gray(SRC,True);ours=gray(video)
assert len(src)==len(ours)==394
scores=scene_score(video);assert len(scores)==394,len(scores)
lor=[11.7,35,None,11.7,33,124,42,11.7,63,84,228,95,0,11.7,11.7]
out={}
for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
 x,y=metric(src,a,b),metric(ours,a,b);target=lor[i]
 # B0 compare the exact clipped span, not Lor's full B0 median; B2 no reliable metric.
 if i==0:target=x['median_pct_w_s']
 med=y['median_pct_w_s']
 ok=None if target is None else (med==0 if target==0 else .5*target<=med<=1.5*target)
 out[f'B{i}']={'start':a,'end_exclusive':b,'source':x,'candidate':y,'lor_target':target,'speed_within_50pct':ok,'cut_scene_score':scores[a-990] if i else None}
 print(f'B{i:02d}',a,b,'src',round(x['median_pct_w_s'],2),'ours',round(med,2),'target',target,'pass',ok,'cut',scores[a-990])
p=json.loads(subprocess.check_output([FP,'-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=width,height,avg_frame_rate,nb_read_frames,duration:format=duration','-of','json',str(video)]))
p['sha256']=hashlib.sha256(video.read_bytes()).hexdigest()
p['shots']=out;p['cut_frames']=cuts[1:-1];p['frame_count_verified']=len(ours)
(O/'preview_receipt.json').write_text(json.dumps(p,indent=2))
# All 15 shots visual comparison from rendered frames, local only.
ref=np.load(O/'reference/source_320.npy');W=480;H=270
keys=[(a+b)//2 for a,b in zip(cuts,cuts[1:])]
for j in range(3):
 fs=keys[5*j:5*j+5]
 im=Image.new('RGB',(2*W,len(fs)*(H+17)),(10,13,17));d=ImageDraw.Draw(im)
 for k,f in enumerate(fs):
  yy=k*(H+17);d.text((6,yy+1),f'SOURCE f{f}',fill='white');d.text((W+6,yy+1),f'BLOCKING f{f}',fill='white')
  im.paste(Image.fromarray(ref[f-990]).resize((W,H)),(0,yy+17))
  im.paste(Image.open(O/'frames'/f'f{f:04d}.png').resize((W,H)),(W,yy+17))
 im.save(O/'samples'/f'full_AB_{j}.jpg',quality=88)
