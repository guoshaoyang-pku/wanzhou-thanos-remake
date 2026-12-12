from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,subprocess as sp,json,statistics,hashlib,math,re
O=Path(__file__).resolve().parents[1];ref=O/'ref';frames=O/'frames';compare=O/'compare';preview=O/'SEG5-preview-r4.mp4'
cuts=[2492,2536,2605,2685,2799,2888,2919,2980];keyfs=[2516,2556,2640,2744,2852,2904,2940]
def run(x):return sp.check_output(x)
p=json.loads(run(['ffprobe','-v','error','-count_frames','-show_entries','stream=width,height,r_frame_rate,nb_read_frames,duration','-of','json',str(preview)]))['streams'][0]
assert (p['width'],p['height'],p['r_frame_rate'],int(p['nb_read_frames']))==(960,540,'30/1',488),p
pts=json.loads(run(['ffprobe','-v','error','-select_streams','v','-show_entries','frame=best_effort_timestamp_time','-of','json',str(preview)]))['frames']
assert len(pts)==488 and max(abs(float(x['best_effort_timestamp_time'])-i/30) for i,x in enumerate(pts))<1e-6
receipt=json.loads((O/'full-receipt.json').read_text());assert [x['f'] for x in receipt['frames']]==list(range(2492,2980))
source=json.loads((O/'ref-metrics.json').read_text())
files=[frames/f'f{f:04}.png' for f in range(2492,2980)];assert all(x.is_file() for x in files)
a=np.frombuffer(run(['ffmpeg','-v','error','-i',str(preview),'-vf','scale=256:144,format=gray','-fps_mode','passthrough','-f','rawvideo','-']),np.uint8).reshape(-1,144,256).astype(np.float32)
assert len(a)==488
win=np.outer(np.hanning(144),np.hanning(256))
def shift(a,b):
 A=np.fft.fft2((a-a.mean())*win);B=np.fft.fft2((b-b.mean())*win);q=A*B.conj();q/=np.abs(q)+1e-6;y,x=np.unravel_index(np.fft.ifft2(q).real.argmax(),a.shape)
 return [int(x-256 if x>128 else x),int(y-144 if y>72 else y)]
d=[(0,0)]+[shift(a[i],a[i-1]) for i in range(1,len(a))]
ss=[]
for i,(l,h) in enumerate(zip(cuts,cuts[1:])):
 ds=np.array(d[l+1-2492:h-2492]);spe=float(np.median(np.linalg.norm(ds,axis=1))*30/256*100);t=source['shots'][i]['speed']
 ss.append({'shot':i+1,'start':l,'end':h-1,'source_speed':t,'render_speed':spe,'pass_50pct':(spe==0 if t==0 else t*.5<=spe<=t*1.5),'source_net':source['shots'][i]['net'],'render_net':ds.sum(0).tolist()})
# independently measure encoded hard-cut score; map actual camera switches from render receipt
s=run(['ffmpeg','-v','error','-i',str(preview),'-vf',"scale=480:270,select='gte(scene,0)',metadata=print:file=-",'-an','-f','null','-']).decode()
score={int(n)+2492:float(v) for n,v in re.findall(r'frame:(\d+)\s+pts:\d+\s+pts_time:[\d.]+\s*\nlavfi.scene_score=([\d.]+)',s)}
actual=[receipt['frames'][0]['f']]+[x['f'] for j,x in enumerate(receipt['frames'][1:],1) if x['camera']!=receipt['frames'][j-1]['camera']]
assert actual==cuts[:-1],actual
# source 960×540 extraction for selected comparison frames. PTS range select exact ticks.
steps=sorted(set(list(range(2492,2980,15))+[2979]+keyfs))
src960=ref/'selected960';src960.mkdir(exist_ok=True)
expr='+'.join('eq(round(t*30),%d)'%f for f in steps)
sp.run(['ffmpeg','-v','error','-ss','82.95','-copyts','-i',str(Path.home()/'Downloads/video-replica-BV1cQCMzXET6-4K.mp4'),'-an','-vf',f"select='{expr}',scale=960:540",'-fps_mode','passthrough','-start_number','0','-q:v','3',str(src960/'q%03d.jpg')],check=True)
assert len(list(src960.glob('q*.jpg')))==len(steps)
def pair(f,filename):
 i=steps.index(f);im=Image.new('RGB',(960,1116),'black');di=ImageDraw.Draw(im)
 im.paste(Image.open(src960/f'q{i:03d}.jpg'),(0,0));im.paste(Image.open(frames/f'f{f:04d}.png'),(0,560))
 di.text((4,542),f'4K source f{f} / {f/30:.6f}s',fill='white');di.text((4,1101),f'SEG5 R4 f{f} / native EEVEE preview',fill='white');im.save(compare/filename,quality=87)
for f in steps:pair(f,f'step15_f{f:04d}.jpg')
for i,f in enumerate(keyfs,1):pair(f,f'key_S{i:02d}_f{f:04d}.jpg')
for page,start in enumerate(range(0,len(steps),8),1):
 fs=steps[start:start+8];im=Image.new('RGB',(4*320,2*372),'black')
 for j,f in enumerate(fs):im.paste(Image.open(compare/f'step15_f{f:04d}.jpg').resize((320,372)),(j%4*320,j//4*372))
 im.save(compare/f'step15_page{page:02d}.jpg',quality=82)
report={'probe':p,'pts_error_s':max(abs(float(x['best_effort_timestamp_time'])-i/30) for i,x in enumerate(pts)),'source_frame_range':[2492,2979],'camera_cuts':actual,'scene_scores_at_cuts':{f:score.get(f) for f in cuts[1:-1]},'scene_scores_other_over_03':{f:v for f,v in score.items() if v>.3 and f not in cuts},'motion':ss,'native_frame_count':len(files),'render_seconds':receipt['elapsed'],'preview_sha256':hashlib.sha256(preview.read_bytes()).hexdigest(),'comparison_frames':steps}
(O/'verify.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
