"""Decode both complete 60-Hz streams, compare every time sample and the white tail."""
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
from guides import FF
base=Path('/data/r10render/look10/dlss')
input=base/'input.mp4'
delivery=base/'delivery'
output=delivery/'R10-full-look9-DLSS-4K60-HEVC.mp4'
if len(sys.argv)>1:
    input,output,delivery=map(Path,sys.argv[1:4])
def decoder(path):
    return subprocess.Popen([FF,'-nostdin','-v','error','-xerror','-threads','12','-i',str(path),'-map','0:v:0','-an','-filter_threads','2','-vf','scale=160:90:flags=area,format=yuv420p10le','-fps_mode','passthrough','-threads','1','-f','rawvideo','-'],stdout=subprocess.PIPE)
a,b=decoder(input),decoder(output)
w,h=160,90
size=w*h*3
rows=[]
tail=[]
while True:
    ar=a.stdout.read(size);br=b.stdout.read(size)
    if not ar and not br:break
    assert len(ar)==len(br)==size
    x=np.frombuffer(ar,'<u2').astype(np.int16);y=np.frombuffer(br,'<u2').astype(np.int16)
    diff=np.abs(x-y)
    d=diff[:h*w]
    rows.append((float(d.mean()/4),float(np.percentile(d,99)/4),float(diff[h*w:].mean()/4)))
    if len(rows)>6764:tail.append((int(y[:h*w].min()),int(y[:h*w].max()),int(y[h*w:].min()),int(y[h*w:].max())))
assert a.wait()==b.wait()==0 and len(rows)==6884 and len(tail)==120
values=np.array(rows)
bad=np.argsort(values[:,0])[-12:][::-1]
rec={'decoded_input_frames':len(rows),'decoded_dlaa_frames':len(rows),'comparison_raster':[w,h],
     'mean_luma_mae_8bit':float(np.mean(values[:,0])),'p99_frame_luma_mae_8bit':float(np.percentile(values[:,0],99)),
     'worst_frames':[{'tick':int(i),'mean_abs_luma_8bit':round(float(values[i,0]),4)} for i in bad],
     'tail_10bit':{'frames':len(tail),'range_y':[min(t[0] for t in tail),max(t[1] for t in tail)],
         'range_chroma':[min(t[2] for t in tail),max(t[3] for t in tail)]}}
(delivery/'full-decode.json').write_text(json.dumps(rec,indent=2));print(json.dumps(rec,indent=1))
assert max(values[:,0])<15 and np.mean(values[:,0])<3
assert rec['tail_10bit']['range_y'][0]>=935 and rec['tail_10bit']['range_chroma'][0]>=508 and rec['tail_10bit']['range_chroma'][1]<=516
