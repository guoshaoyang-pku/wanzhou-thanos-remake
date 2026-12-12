from pathlib import Path
import subprocess,json,re,numpy as np
from PIL import Image,ImageDraw,ImageFont
O=Path(__file__).resolve().parents[1];R=O/'reference'
F=Path.home()/'Downloads/video-replica-BV1cQCMzXET6-4K.mp4';ff='/opt/homebrew/bin/ffmpeg'
p=subprocess.run([ff,'-hide_banner','-nostdin','-loglevel','info','-ss','46.0','-copyts','-i',str(F),'-an','-vf',"select='gte(t,46.0999)*lt(t,62.8000)',scale=320:180,showinfo",'-fps_mode','passthrough','-frames:v','502','-f','rawvideo','-pix_fmt','rgb24','pipe:1'],capture_output=True,check=True)
A=np.frombuffer(p.stdout,np.uint8).reshape(-1,180,320,3);pts=[float(x) for x in re.findall(rb'pts_time:([\d.]+)',p.stderr)];ids=[round(x*30) for x in pts]
assert ids[:500]==list(range(1383,1883)),(ids[:3],ids[-3:],len(ids))
np.save(R/'source_320.npy',A);(R/'pts.json').write_text(json.dumps(dict(zip(ids,pts)),indent=1))
out=subprocess.run([ff,'-hide_banner','-v','info','-ss','46.0','-copyts','-i',str(F),'-an','-vf',"scale=480:-1,select='gte(scene,0)',metadata=print:file=-",'-t','17.0','-f','null','-'],capture_output=True,text=True,check=True).stdout
scores={}
f=None
for l in out.splitlines():
 if 'pts_time:' in l:f=round(float(l.split('pts_time:')[-1].split()[0])*30)
 if 'scene_score=' in l and f is not None:scores[f]=float(l.split('scene_score=')[-1])
(R/'scene_scores.json').write_text(json.dumps(scores,indent=1))
print('PTS',len(ids),ids[0],ids[-1]);print('scene>0.08',[(f,round(v,3)) for f,v in scores.items() if 1384<=f<=1883 and v>.08])
font=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',12)
def sheet(keys,fn,tw=240,cols=5):
 h=round(tw*180/320);th=h+17
 im=Image.new('RGB',(tw*cols,th*((len(keys)+cols-1)//cols)),(12,15,20));d=ImageDraw.Draw(im)
 for j,f in enumerate(keys):
  x=j%cols*tw;y=j//cols*th
  im.paste(Image.fromarray(A[f-1383]).resize((tw,h),Image.Resampling.LANCZOS),(x,y+17));d.text((x+4,y+1),str(f),font=font,fill='white')
 im.save(R/fn,quality=85)
for a in range(1384,1883,50):sheet(list(range(a,min(1883,a+50))),f'all_{a}.jpg',160,10)
ks=list(range(1383,1884,9));ks.append(1883)
for j in range(0,len(ks),20):sheet(ks[j:j+20],f'overview{j//20}.jpg',256,4)
