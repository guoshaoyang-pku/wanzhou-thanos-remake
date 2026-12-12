"""Actual encoded video PTS, phase correlation, depth-mask occupancy and local source/preview pairs."""
from pathlib import Path
import numpy as np,json,hashlib,subprocess,re
from PIL import Image,ImageDraw,ImageFont
O=Path(__file__).resolve().parents[1];FF='/opt/homebrew/bin/ffmpeg';FP='/opt/homebrew/bin/ffprobe'
SRC=Path.home()/'Downloads/video-replica-BV1cQCMzXET6-4K.mp4';VID=O/'SEG3-preview.mp4'
spec=json.loads((O/'occupancy_spec.json').read_text())
cuts=[1384,1433,1457,1584,1596,1617,1883];keys=[1384,1437,1536,1586,1610,1698]
occ={}
for k,d in spec.items():
 a=np.asarray(Image.open(O/'samples'/f'mask_{k}.png').convert('L'));Y,X=np.where(a>127)
 b=np.array([X.min()/a.shape[1],Y.min()/a.shape[0],(X.max()+1)/a.shape[1],(Y.max()+1)/a.shape[0]]) if len(X) else np.zeros(4)
 src=np.array(d['source_bbox_est']);w=b[2:]-b[:2];sw=src[2:]-src[:2];err=np.abs(w-sw)/np.maximum(sw,1e-6)
 occ[k]={'key':d['key'],'subject':d['subject'],'source_bbox_est':src.tolist(),'visible_bbox':b.tolist(),'relative_extent_error':err.tolist(),'pass20':bool(len(X) and max(err)<=.20)}
(O/'visible_occupancy.json').write_text(json.dumps(occ,indent=2))
def gray(p,source=False):
 c=[FF,'-v','error','-nostdin']
 if source:c+=['-ss','46.0','-copyts']
 c+=['-i',str(p),'-an','-vf',("select='gte(t,46.1332)*lt(t,62.7666)'," if source else '')+'scale=256:144,format=gray','-frames:v','499','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','gray','pipe:1']
 return np.frombuffer(subprocess.check_output(c),np.uint8).reshape(-1,144,256).astype(np.float32)
win=np.outer(np.hanning(144),np.hanning(256))
def shift(a,b):
 A=np.fft.fft2((a-a.mean())*win);B=np.fft.fft2((b-b.mean())*win);q=A*B.conj();q/=np.abs(q)+1e-6
 y,x=np.unravel_index(np.fft.ifft2(q).real.argmax(),a.shape);return [x-256 if x>128 else x,y-144 if y>72 else y]
def motion(F,a,b):
 d=np.array([shift(F[f-1384],F[f-1385]) for f in range(a+1,b)]);v=np.linalg.norm(d,axis=1)*30/256*100
 return {'median':float(np.median(v)),'p90':float(np.percentile(v,90)),'sum_xy':d.sum(axis=0).tolist()}
a,b=gray(SRC,True),gray(VID);assert len(a)==len(b)==499
metrics={}
for i,(x,y) in enumerate(zip(cuts,cuts[1:])):
 p=motion(a,x,y);v=motion(b,x,y);t=p['median'];ok=(v['median']==0 if t==0 else t*.5<=v['median']<=t*1.5)
 metrics[f'C{i}']={'source':p,'candidate':v,'pass':ok}
step=list(range(1384,1883,15));step.append(1882)
extras=[d['key'] for d in spec.values()]
F=sorted(set(step+keys+extras))
def extract(path,source):
 ids=F if source else [f-1384 for f in F];expr='+'.join(f'eq(round(t*30),{f})' for f in ids)
 c=[FF,'-hide_banner','-loglevel','info','-nostdin']
 if source:c+=['-ss','46.0','-copyts']
 c+=['-i',str(path),'-an','-vf',f"select='{expr}',scale=960:540,showinfo",'-fps_mode','passthrough','-frames:v',str(len(F)),'-f','rawvideo','-pix_fmt','rgb24','pipe:1']
 r=subprocess.run(c,capture_output=True,check=True);pts=[float(x) for x in re.findall(rb'pts_time:([\d.]+)',r.stderr)]
 mapped=[round(x*30)+(0 if source else 1384) for x in pts];assert mapped==F,(mapped,F)
 return dict(zip(F,np.frombuffer(r.stdout,np.uint8).reshape(-1,540,960,3)))
src,ren=extract(SRC,True),extract(VID,False)
out=O/'compare';out.mkdir(exist_ok=True);font=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',15)
def pair(f,w=960):
 h=round(w*9/16);im=Image.new('RGB',(w,2*(h+22)),(13,17,23));d=ImageDraw.Draw(im)
 for j,(label,frames) in enumerate([('SOURCE',src),('SEG3',ren)]):
  y=j*(h+22);d.text((7,y+2),f'{label} | 4K f{f:04} | {f/30:.3f}s',font=font,fill='white')
  im.paste(Image.fromarray(frames[f]).resize((w,h),Image.Resampling.LANCZOS),(0,y+22))
 return im
for f in step:pair(f).save(out/f'step15_f{f:04}.jpg',quality=91)
for i,f in enumerate(keys):pair(f).save(out/f'key_C{i}_f{f:04}.jpg',quality=91)
for k,d in spec.items():pair(d['key']).save(out/f'anchor_{k}_f{d["key"]:04}.jpg',quality=91)
def pages(fs,prefix):
 for j in range(0,len(fs),6):
  subset=fs[j:j+6];W=384;H=2*(216+22);im=Image.new('RGB',(3*W,((len(subset)+2)//3)*H),(8,11,16))
  for i,f in enumerate(subset):im.paste(pair(f,W),((i%3)*W,(i//3)*H))
  im.save(out/f'{prefix}_page{j//6+1:02}.jpg',quality=88)
pages(step,'step15');pages(keys,'keys');pages(extras,'anchors')
p=json.loads(subprocess.check_output([FP,'-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=width,height,avg_frame_rate,nb_read_frames,duration:format=duration','-of','json',str(VID)]))
p['sha256']=hashlib.sha256(VID.read_bytes()).hexdigest();p['blend_sha256']=hashlib.sha256((O/'SEG3-blocking.blend').read_bytes()).hexdigest();p['step_frames']=step;p['key_frames']=keys;p['motion']=metrics;p['occupancy_pass']=sum(x['pass20'] for x in occ.values());p['occupancy_total']=len(occ)
(O/'preview_receipt.json').write_text(json.dumps(p,indent=2))
print('VIDEO',p['streams'],p['sha256']);print('OCC',p['occupancy_pass'],p['occupancy_total'],[(k,round(max(x['relative_extent_error'])*100,1)) for k,x in occ.items()]);print('MOTION',sum(x['pass'] for x in metrics.values()),metrics);print('PAIRS',len(step),len(keys))
