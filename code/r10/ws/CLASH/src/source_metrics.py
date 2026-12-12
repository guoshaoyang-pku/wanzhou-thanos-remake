from pathlib import Path
import subprocess,json,statistics,math,re
from collections import deque
W=Path.cwd();P=Path.home()/'Downloads/video-replica-BV1cQCMzXET6-4K.mp4'
w,h=480,270
b=subprocess.check_output(['ffmpeg','-v','error','-i',str(P),'-an','-vf',"select='between(round(t*30),603,613)',scale=480:270:flags=area",'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1'])
sz=w*h*3;assert len(b)==11*sz
rows=[]
for j in range(11):
 p=b[j*sz:(j+1)*sz];m=set()
 for i in range(w*h):
  r,g,bl=p[i*3:i*3+3]
  if bl>125 and bl-r>35 and g-r>15 and g>80:m.add(i)
 comps=[]
 while m:
  a=m.pop();q=[a];c=[a]
  while q:
   x=q.pop()
   for y in (x-w,x+w,x-1 if x%w else -1,x+1 if x%w<w-1 else -1):
    if y in m:m.remove(y);q.append(y);c.append(y)
  if len(c)>=10:
   xs=[i%w for i in c];ys=[i//w for i in c];comps.append({'n':len(c),'center':[sum(xs)/len(xs)/w,sum(ys)/len(ys)/h],'bbox':[min(xs)/w,min(ys)/h,max(xs)/w,max(ys)/h],'peak_B':max(p[i*3+2] for i in c)})
 comps.sort(key=lambda x:-x['n'])
 rows.append({'f':603+j,'cyan_components':comps[:6]})
print(json.dumps(rows,indent=2))
(W/'reference/source_cyan_clusters.json').write_text(json.dumps(rows,indent=2))
