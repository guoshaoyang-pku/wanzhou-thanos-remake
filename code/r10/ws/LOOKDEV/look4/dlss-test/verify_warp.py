"""Photometric reprojection check for a raw DLSS input sequence in top-left coordinates."""
import argparse
import json
from pathlib import Path

import numpy as np


def frame_from(root, i):
    p=root/'in_sequence'/f'{i:04}'
    info=json.loads((p/'info.json').read_text())
    w,h=info['dimensions']
    c=np.memmap(p/'color.f32',dtype='<f4',mode='r',shape=(h,w,4))
    gray=.2126*c[:,:,0]+.7152*c[:,:,1]+.0722*c[:,:,2]
    # A common bounded luminance is used for all three sampling hypotheses.
    y=gray/(1+np.maximum(gray,0))
    v=np.memmap(p/'motion.f32',dtype='<f4',mode='r',shape=(h,w,2))
    return y,v,np.asarray(info['sample_offset_top_left'])


def sample(image, x, y):
    h,w=image.shape
    x=np.clip(x,0,w-1.001);y=np.clip(y,0,h-1.001)
    ix=np.floor(x).astype('i');iy=np.floor(y).astype('i')
    tx=x-ix;ty=y-iy
    return ((1-tx)*(1-ty)*image[iy,ix]+tx*(1-ty)*image[iy,ix+1]
            +(1-tx)*ty*image[iy+1,ix]+tx*ty*image[iy+1,ix+1])


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('root',type=Path)
    parser.add_argument('first',type=int);parser.add_argument('last',type=int)
    args=parser.parse_args()
    prev,_,jp=frame_from(args.root,args.first);h,w=prev.shape
    yy,xx=np.mgrid[:h:2,:w:2].astype(np.float32)
    result=[]
    for i in range(args.first+1,args.last+1):
        cur,v,j=frame_from(args.root,i);dy,dx=np.gradient(cur);xx2=v[:,:,0][::2,::2];yy2=v[:,:,1][::2,::2]
        mask=(np.abs(dx[::2,::2])+np.abs(dy[::2,::2])>.015)&(np.abs(xx2)+np.abs(yy2)>.5)
        mask&=(xx>20)&(xx<w-20)&(yy>20)&(yy<h-20)&(np.abs(xx2)<w*.20)&(np.abs(yy2)<h*.20)
        a=cur[::2,::2][mask];x=xx[mask];y=yy[mask]
        flowx=xx2[mask];flowy=yy2[mask]
        tests={}
        for name,sign in (('correct',1),('zero',0),('reverse',-1)):
            b=sample(prev,x+sign*flowx+j[0]-jp[0],y+sign*flowy+j[1]-jp[1])
            diff=np.abs(a-b)
            tests[name]={'mae':float(diff.mean()),'p50':float(np.median(diff)),'p90':float(np.percentile(diff,90))}
        result.append(dict(frame=i,sampled=int(mask.sum()),tests=tests))
        prev=cur;jp=j
    out=dict(measure='mean absolute bounded display proxy luminance error on moving textured pixels sampled at 2px; no visibility test, so disocclusions remain',pairs=result)
    (args.root/'warp-check.json').write_text(json.dumps(out,indent=1)+'\n')
    print('WARP',args.root.name,len(result),{key:round(np.mean([r['tests'][key]['mae'] for r in result]),5) for key in ('correct','zero','reverse')},flush=True)


if __name__=='__main__':
    main()
