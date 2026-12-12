"""Estimate current-to-previous dense flow and relative screen-space depth."""
from pathlib import Path
import cv2
import json
import numpy as np
import struct
import subprocess
import sys

FF='/data/r10render/look3/tools/ffmpeg'
def run(film,lo,hi,cuts,destination):
    w,h=768,432
    cv2.setNumThreads(3)
    p=subprocess.Popen([FF,'-nostdin','-v','error','-xerror','-ss',f'{lo*1000000//60}us','-threads','4','-i',film,'-map','0:v:0','-an','-frames:v',str(hi-lo),'-vf',f'scale={w}:{h}:flags=area,format=gray','-filter_threads','2','-threads','1','-pix_fmt','gray','-f','rawvideo','-'],stdout=subprocess.PIPE)
    dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    pack=np.empty((h,w,3),dtype='<i2')
    previous=None
    with Path(destination).open('wb') as out:
        for frame in range(lo,hi):
            buf=p.stdout.read(w*h)
            assert len(buf)==w*h,(frame,len(buf))
            now=np.frombuffer(buf,np.uint8).reshape(h,w)
            reset=previous is None or frame in cuts
            if reset:
                flow=np.zeros((h,w,2),np.float32)
                depth=np.full((h,w),.86,np.float32)
            else:
                flow=dis.calc(now,previous,None)
                # Objects moving differently from the dominant image plane are
                # given a small relative depth advantage in visibility decisions.
                # Residuals do not provide metric depth or an object segmentation.
                background=np.median(flow[::12,::12],axis=(0,1))
                relative=np.sqrt(np.sum((flow-background)**2,axis=2))
                depth=.86-.18*cv2.GaussianBlur(np.minimum(relative/7,1),(0,0),3)
            pack[:,:,:2]=np.clip(np.rint(flow*32),-32767,32767).astype(np.int16)
            pack[:,:,2]=np.rint(depth*65535).astype(np.uint16).view(np.int16)
            out.write(struct.pack('<ii',frame,int(reset)))
            out.write(pack.tobytes())
            previous=now.copy()
        assert p.wait()==0
    return hi-lo
if __name__=='__main__':
    film,lo,hi,cutfile,dest=sys.argv[1:]
    print(run(film,int(lo),int(hi),set(json.loads(Path(cutfile).read_text())['cuts']),dest))
