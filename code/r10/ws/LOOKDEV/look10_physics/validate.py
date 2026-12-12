"""Decode both movies to EOF. Compare every marked tick with its signed input raster."""
from pathlib import Path
import json,subprocess as sp
import numpy as np
here=Path(__file__).resolve().parent
folder=here/'delivery'
order={int(k):v for k,v in json.loads((folder/'changes.json').read_text()).items()}
ff=['/data/r10render/look3/tools/ffmpeg','-v','error','-xerror','-nostdin','-threads','4','-filter_threads','2']
a=sp.Popen(ff+['-i',str(folder/'R10-physics-L10-720p60.mp4'),'-an','-vf','scale=320:180:flags=area,format=gray','-fps_mode','passthrough','-f','rawvideo','pipe:1'],stdout=sp.PIPE)
b=sp.Popen(ff+['-f','concat','-safe','0','-i',str(folder/'input.ffconcat'),'-vf','settb=1/25,setpts=N,scale=320:180:flags=area:out_color_matrix=bt709,format=gray','-fps_mode','passthrough','-f','rawvideo','pipe:1'],stdout=sp.PIPE)
n=320*180
scores={}
for k in range(6884):
 x=a.stdout.read(n);assert len(x)==n
 if k in order:
    y=b.stdout.read(n);assert len(y)==n
    scores[k]=float(np.abs(np.frombuffer(x,dtype=np.uint8).astype(np.float32)-np.frombuffer(y,dtype=np.uint8)).mean())
assert not a.stdout.read(1) and not b.stdout.read(1) and a.wait()==b.wait()==0
stats=sp.check_output(ff+['-i',str(folder/'R10-physics-compare-half-speed.mp4'),'-an','-progress','pipe:1','-f','null','-']).decode()
assert 'frame=919\n' in stats
report=dict(decoded=6884,comparison_decoded=919,compared=len(scores),luma_MAE_320x180=float(np.mean(list(scores.values()))),largest=sorted(scores.items(),key=lambda x:-x[1])[:10])
print(report)
(folder/'verification.json').write_text(json.dumps(report,indent=1))
assert report['largest'][0][1]<4.5
