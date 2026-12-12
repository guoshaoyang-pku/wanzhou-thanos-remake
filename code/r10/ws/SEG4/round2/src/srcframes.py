"""Extract source frames f1882..f2492 at 320x180 (local review only) -> tmp/source_320.npy (index f-1882)."""
import subprocess,re,numpy as np
from pathlib import Path
O=Path(__file__).resolve().parents[1];F=Path.home()/'Downloads/video-replica-BV1cQCMzXET6-4K.mp4'
p=subprocess.run(['/opt/homebrew/bin/ffmpeg','-hide_banner','-nostdin','-loglevel','info','-ss','62.0','-copyts','-i',str(F),'-an','-vf',"select='gte(t,62.7166)*lt(t,83.0834)',scale=320:180,showinfo",'-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','pipe:1'],capture_output=True,check=True)
A=np.frombuffer(p.stdout,np.uint8).reshape(-1,180,320,3);ids=[round(float(x)*30) for x in re.findall(rb'pts_time:([\d.]+)',p.stderr)]
print(len(A),ids[0],ids[-1]);assert ids==list(range(1882,1882+len(ids))),ids[:3]
np.save(O/'tmp/source_320.npy',A)
