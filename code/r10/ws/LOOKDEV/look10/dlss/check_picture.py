"""Compare the pilot's decoded display pixels to corresponding master exposures."""
import json
from pathlib import Path
import cv2
import numpy as np
import subprocess
from guides import FF
base=Path('/data/r10render/look10/dlss')
part=base/'pilot/06116-06128'
def load(path,t):
    p=subprocess.check_output([FF,'-v','error','-ss',f'{t*1000000//60}us','-threads','3','-i',str(path),'-map','0:v:0','-an','-frames:v','12','-filter_threads','2','-vf','scale=960:540:flags=area,format=bgr24','-threads','1','-pix_fmt','bgr24','-f','rawvideo','-'])
    return np.frombuffer(p,np.uint8).reshape(12,540,960,3)
a=load(base/'input.mp4',6116).astype(np.float32)
b=load(part/'render.mp4',0).astype(np.float32)
delta=b-a
result={'mean_abs_rgb':float(abs(delta).mean()),'mean_rgb_bias':list(map(float,delta.mean(axis=(0,1,2)))),'p99_abs':float(np.percentile(abs(delta),99)),'frame_mad':[round(float(abs(x).mean()),3) for x in delta]}
print(result)
assert result['mean_abs_rgb']<4 and max(map(abs,result['mean_rgb_bias']))<1.7 and result['p99_abs']<20,result
(part/'picture.json').write_text(json.dumps(result,indent=1))
cv2.imwrite(str(part/'picture.jpg'),np.concatenate([a[7],b[7]],axis=1).astype(np.uint8))
