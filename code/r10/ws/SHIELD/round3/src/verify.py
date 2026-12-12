"""Compare final decoded R2 frames to original exact PTS; local-only evidence."""
from pathlib import Path
import numpy as np,json,hashlib,subprocess,re
from PIL import Image,ImageDraw,ImageFont
O=Path(__file__).resolve().parents[1];BASE=O.parent
FF='/opt/homebrew/bin/ffmpeg';FP='/opt/homebrew/bin/ffprobe'
SRC=Path.home()/'Downloads/video-replica-BV1cQCMzXET6-4K.mp4';VID=O/'SHIELD-preview-r3.mp4'
spec=json.loads((O/'camera_receipt-initial.json').read_text())
shots=list(spec);cuts=[990,999,1013,1015,1089,1101,1116,1154,1166,1185,1222,1236,1262,1290,1336,1384]
occ={}
for k,d in spec.items():
 a=np.asarray(Image.open(O/'samples'/f'mask_{k}.png').convert('L'));Y,X=np.where(a>127)
 if not len(X):raise RuntimeError('empty mask '+k)
 b=np.array([X.min()/a.shape[1],Y.min()/a.shape[0],(X.max()+1)/a.shape[1],(Y.max()+1)/a.shape[0]])
 src=np.array(d['source_bbox_est']);w=b[2:]-b[:2];sw=src[2:]-src[:2];err=np.abs(w-sw)/sw
 occ[k]={'key':d['key'],'subject':d['subject'],'source_bbox_est':src.tolist(),'visible_bbox':b.tolist(),'relative_extent_error':err.tolist(),'pass20':bool(max(err)<=.20)}
(O/'visible_occupancy.json').write_text(json.dumps(occ,indent=2))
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
a,b=gray(SRC,True),gray(VID);assert len(a)==len(b)==394
metrics={}
targets=[None,35,None,11.7,33,124,42,11.7,63,84,228,95,0,11.7,11.7]
for i,(x,y) in enumerate(zip(cuts,cuts[1:])):
 p=speed(a,x,y);v=speed(b,x,y);t=p if i==0 else targets[i]
 ok=None if t is None else (v==0 if t==0 else t*.5<=v<=t*1.5)
 metrics[f'B{i:02d}']={'source':p,'candidate':v,'target':t,'pass':ok}
# Exact PTS selected source and final video frames at 15-frame step plus per-shot keyframes.
step=list(range(990,1384,15));step.append(1383)
keys=[d['key'] for d in spec.values()]
F=sorted(set(step+keys))
def extract(path,source):
 ids=F if source else [f-990 for f in F];expr='+'.join(f'eq(round(t*30),{f})' for f in ids)
 c=[FF,'-hide_banner','-loglevel','info','-nostdin']
 if source:c+=['-ss','32.9','-copyts']
 c+=['-i',str(path),'-an','-vf',f"select='{expr}',scale=960:540,showinfo",'-fps_mode','passthrough','-frames:v',str(len(F)),'-f','rawvideo','-pix_fmt','rgb24','pipe:1']
 r=subprocess.run(c,capture_output=True,check=True);pts=[float(x) for x in re.findall(rb'pts_time:([\d.]+)',r.stderr)]
 mapped=[round(x*30)+(0 if source else 990) for x in pts]
 assert mapped==F,(mapped,F)
 return dict(zip(F,np.frombuffer(r.stdout,np.uint8).reshape(-1,540,960,3)))
src,ren=extract(SRC,True),extract(VID,False)
out=O/'compare';out.mkdir(exist_ok=True)
font=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',15)
def pair(f,w=960):
 h=round(w*9/16);im=Image.new('RGB',(w,2*(h+22)),(13,17,23));d=ImageDraw.Draw(im)
 for j,(label,frames) in enumerate([('SOURCE',src),('R3',ren)]):
  y=j*(h+22);d.text((7,y+2),f'{label} | 4K f{f:04} | {f/30:.3f}s',font=font,fill='white')
  im.paste(Image.fromarray(frames[f]).resize((w,h),Image.Resampling.LANCZOS),(0,y+22))
 return im
for f in step:pair(f).save(out/f'step15_f{f:04}.jpg',quality=91)
for k,f in zip(shots,keys):pair(f).save(out/f'key_{k}_f{f:04}.jpg',quality=91)
def pages(fs,prefix):
 for j in range(0,len(fs),6):
  subset=fs[j:j+6];W=384;H=2*(216+22)
  im=Image.new('RGB',(3*W,((len(subset)+2)//3)*H),(8,11,16))
  for i,f in enumerate(subset):im.paste(pair(f,W),((i%3)*W,(i//3)*H))
  im.save(out/f'{prefix}_page{j//6+1:02}.jpg',quality=88)
pages(step,'step15');pages(keys,'keys')
p=json.loads(subprocess.check_output([FP,'-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=width,height,avg_frame_rate,nb_read_frames,duration:format=duration','-of','json',str(VID)]))
p['sha256']=hashlib.sha256(VID.read_bytes()).hexdigest();p['blend_sha256']=hashlib.sha256((O/'SHIELD-r3.blend').read_bytes()).hexdigest();p['step_frames']=step;p['key_frames']=dict(zip(shots,keys));p['motion']=metrics;p['occupancy_pass']=sum(x['pass20'] for x in occ.values());p['occupancy_total']=len(occ)
(O/'preview_receipt.json').write_text(json.dumps(p,indent=2))
print('VIDEO',p['streams'],p['sha256'])
print('VISIBLE OCC',p['occupancy_pass'],p['occupancy_total'],[(k,round(max(x['relative_extent_error'])*100,1)) for k,x in occ.items()])
print('MOTION',sum(x['pass'] is True for x in metrics.values()),sum(x['pass'] is not None for x in metrics.values()),metrics)
print('PAIRS',len(step),len(keys))
