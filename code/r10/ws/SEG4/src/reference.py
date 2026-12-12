from pathlib import Path
import subprocess as sp,json,re,numpy as np
from PIL import Image,ImageDraw,ImageFont
W=Path(__file__).resolve().parents[1];R=W/'reference';R.mkdir(exist_ok=True)
F=Path.home()/'Downloads/video-replica-BV1cQCMzXET6-4K.mp4'
ff='/opt/homebrew/bin/ffmpeg'
a,b=1882,2492
# Include both neighbor frames, exact source PTS checked with showinfo.
vf="select='gte(t,62.7332)*lt(t,83.0671)',scale=480:270,showinfo"
p=sp.run([ff,'-hide_banner','-nostdin','-loglevel','info','-ss','62.5','-copyts','-i',str(F),'-an','-vf',vf,'-fps_mode','passthrough','-frames:v',str(b-a+1),'-f','rawvideo','-pix_fmt','rgb24','pipe:1'],capture_output=True,check=True)
A=np.frombuffer(p.stdout,np.uint8).reshape(-1,270,480,3)
pts=[float(x) for x in re.findall(rb'pts_time:([\d.]+)',p.stderr)];ids=[round(t*30) for t in pts]
assert ids==list(range(a,b+1)),(ids[:3],ids[-3:],len(ids))
np.save(R/'source_480.npy',A);(R/'pts.json').write_text(json.dumps(dict(zip(ids,pts)),indent=1))
# FFmpeg scene score on the same PTS interval, compare locally.
out=sp.run([ff,'-hide_banner','-nostdin','-v','error','-ss','62.5','-copyts','-i',str(F),'-an','-vf',"scale=480:270,select='gte(scene,0)',metadata=print:file=-",'-frames:v','630','-f','null','-'],capture_output=True,text=True,check=True).stdout
scores={};f=None
for l in out.splitlines():
 if 'pts_time:' in l:f=round(float(l.split('pts_time:')[-1].split()[0])*30)
 if 'scene_score=' in l and f is not None and a<=f<=b:scores[f]=float(l.split('scene_score=')[-1])
(R/'scene_scores.json').write_text(json.dumps(scores,indent=1));print('PTS',len(ids),ids[0],ids[-1]);print('scene>0.08',[(f,round(v,3)) for f,v in scores.items() if v>.08],flush=True)
font=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',13)
def sheet(keys,name,tw=240,cols=5):
 h=tw*9//16;th=h+18
 im=Image.new('RGB',(tw*cols,th*((len(keys)+cols-1)//cols)),(12,15,20));d=ImageDraw.Draw(im)
 for j,f in enumerate(keys):
  x=j%cols*tw;y=j//cols*th;im.paste(Image.fromarray(A[f-a]).resize((tw,h),Image.Resampling.LANCZOS),(x,y+18));d.text((x+3,y+1),str(f),font=font,fill='white')
 im.save(R/name,quality=83)
for i in range(a,b+1,50):sheet(list(range(i,min(b+1,i+50))),f'all_{i}.jpg',160,10)
ks=list(range(a,b+1,10))+[1883,1922,1923,1960,1961,2040,2041,2104,2105,2125,2126,2158,2159,2230,2231,2268,2269,2301,2302,2491,2492]
ks=sorted(set(ks))
for j in range(0,len(ks),24):sheet(ks[j:j+24],f'overview{j//24}.jpg',240,4)
cuts=sorted(set([1883,1923,1961,2041,2105,2126,2159,2231,2269,2302,2492]+[f for f,v in scores.items() if v>.08 and 1883<=f<=2492]))
ks=sorted({i for f in cuts for i in range(max(a,f-2),min(b,f+2)+1)})
for j in range(0,len(ks),30):sheet(ks[j:j+30],f'cuts{j//30}.jpg',192,5)
