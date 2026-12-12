from pathlib import Path
import subprocess,json,re
import numpy as np
from PIL import Image, ImageDraw,ImageFont
O=Path(__file__).resolve().parents[1]; R=O/'reference'
F=Path.home()/'Downloads/video-replica-BV1cQCMzXET6-4K.mp4'
ff='/opt/homebrew/bin/ffmpeg'
p=subprocess.run([ff,'-hide_banner','-nostdin','-loglevel','info','-ss','32.9','-copyts','-i',str(F),'-an','-vf',"select='gte(t,32.9999)*lt(t,46.1332)',scale=320:180,showinfo",'-fps_mode','passthrough','-frames:v','394','-f','rawvideo','-pix_fmt','rgb24','pipe:1'],capture_output=True,check=True)
frames=np.frombuffer(p.stdout,np.uint8).reshape(-1,180,320,3)
pts=[float(x) for x in re.findall(rb'pts_time:([\d.]+)',p.stderr)]
ids=[round(x*30) for x in pts]
assert ids==list(range(990,1384)),(ids[:4],ids[-4:],len(ids),len(frames))
np.save(R/'source_320.npy',frames)
(R/'pts.json').write_text(json.dumps(dict(zip(ids,pts)),indent=1))
cuts=[990,999,1013,1015,1089,1101,1116,1154,1166,1185,1222,1236,1262,1290,1336,1384]
font=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',12)
def sheet(keys,fn,tw=240,cols=4):
 h=round(tw*180/320); th=h+17
 im=Image.new('RGB',(tw*cols,th*((len(keys)+cols-1)//cols)),(12,15,20));d=ImageDraw.Draw(im)
 for j,f in enumerate(keys):
  x=j%cols*tw;y=j//cols*th
  im.paste(Image.fromarray(frames[f-990]).resize((tw,h),Image.Resampling.LANCZOS),(x,y+17))
  d.text((x+4,y+1),str(f),font=font,fill='white')
 im.save(R/fn,quality=83)
for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
 sheet(list(range(a,b)),f'B{i:02d}_all.jpg',160,8)
 sheet(sorted(set([a,min(a+1,b-1),(a+b)//2,max(a,b-2),b-1])),f'B{i:02d}_key.jpg',320,5)
for j in range(3):
 keys=[]
 for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
  if i//5==j: keys.extend(sorted(set([a,(a+b)//2,b-1])))
 sheet(keys,f'overview{j}.jpg',320,3)
print('PTS',len(ids),ids[0],ids[-1],pts[0],pts[-1])
