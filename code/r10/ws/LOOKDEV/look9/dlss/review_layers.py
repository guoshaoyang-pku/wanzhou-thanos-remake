"""Compare equally graded frames at native pixel scale, then encode a review reel."""
import json
from pathlib import Path
import subprocess
import sys
import cv2
import numpy as np

FF = '/data/r10render/look3/tools/ffmpeg'
ROOT = Path('/data/r10render/look9/dlss')
SHOT = {'A3':(35,42, (506,535), (404,1040)), 'CLASH':(598,613, (1730,687),(1540,973)), 'BEARD':(3058,3063,(1616,850),(1616,621))}
def label(im,s,x,y,size=.58,color=(215,222,226)):
    cv2.putText(im,s,(x,y),cv2.FONT_HERSHEY_SIMPLEX,size,color,1,cv2.LINE_AA)

def panel(ims,f,tag):
    width=384
    out=np.full((834,width*5,3),(24,25,29),np.uint8)
    for n,img in enumerate(ims):
        x=n*width
        layer='4K native reference' if n==0 else f'{n} DLSS stage'+('s' if n!=1 else '')
        label(out,layer,x+12,29,.76,(239,242,246) if n==0 else (173,222,255))
        if tag in ('A3','BEARD'):sub='64 spp  /  no DLAA' if n==0 else '4K in   /   4K out   /   DLAA'
        else:sub='64 spp  /  native 4K' if n==0 else ('720p SR to 4K' if n==1 else '720p SR to 4K + native DLAA')
        label(out,sub,x+12,54)
        full=cv2.resize(img,(width,216),interpolation=cv2.INTER_AREA)
        for j,((ox,oy),h) in enumerate(zip(SHOT[tag][2:],(300,180))):
            cv2.rectangle(full,(ox//10,oy//10),((ox+width)//10,(oy+h)//10),((80,188,240) if j==0 else (192,180,120)),1)
            dest=327 if j==0 else 654
            out[dest:dest+h,x:x+width]=img[oy:oy+h,ox:ox+width]
        out[70:286,x:x+width]=full
        label(out,f'1:1   detail A    /   f{f}',x+12,315)
        label(out,'1:1   detail B',x+12,645)
    return out

def encoder(p,w,h,rate,first,last):
    return subprocess.Popen([FF,'-v','error','-xerror','-y','-f','rawvideo','-pixel_format','bgr24','-video_size',f'{w}x{h}','-framerate',str(rate),'-i','-','-an','-vf','scale=out_color_matrix=bt709,format=yuv420p','-filter_threads','2','-threads','4','-c:v','libx264','-crf','13','-preset','fast','-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1','-movflags','+faststart',str(p)],stdin=subprocess.PIPE)

def go(tag):
    d=ROOT/tag
    output=ROOT/'deliver';output.mkdir(exist_ok=True)
    first,last,*_=SHOT[tag]
    panels=[]
    for f in range(first,last+1):
        ims=[cv2.imread(str(d/f'view{n}'/f'{f:04d}.png')) for n in range(5)]
        assert all(x is not None and x.shape==(2160,3840,3) for x in ims)
        box=panel(ims,f,tag);panels.append(box)
        if f==last-1 and '--video-only' not in sys.argv:cv2.imwrite(str(output/f'{tag}-1to4-detail.png'),box)
    enc=encoder(output/f'{tag}-1to4-comparison.mp4',1920,876,30,first,last)
    # Each pass is shown in sync; slower playback holds the actual source frames.
    for rep in [1,1,1,1,4,4]:
        for v in panels:
            current=cv2.copyMakeBorder(v,0,42,0,0,cv2.BORDER_CONSTANT,value=(24,25,29))
            text='1x playback' if rep==1 else '0.25x playback'
            label(current,text+'   |   30 Hz source',16,862,.65,(193,202,214))
            for _ in range(rep):enc.stdin.write(current.tobytes())
    enc.stdin.close()
    assert enc.wait()==0
    print('MEDIA',output/f'{tag}-1to4-comparison.mp4',flush=True)
if __name__=='__main__':
    cv2.setNumThreads(3)
    go(sys.argv[1])
