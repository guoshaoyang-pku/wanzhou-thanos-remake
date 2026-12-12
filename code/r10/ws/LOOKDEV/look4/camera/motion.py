"""Estimate on-screen movement in short original-film and look3 samples (display pixels, width 384).
Track textured points outside the central action; reject forwards/backwards inconsistent tracks and
fit a similarity transform with RANSAC. Effects, backdrop parallax and occlusion can affect this proxy.
"""
import argparse, json, subprocess
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw
cv2.setNumThreads(1)
HERE=Path(__file__).resolve().parent
R10=HERE.parents[3]
SOURCE=Path.home()/'Downloads/video-replica-BV1cQCMzXET6-4K.mp4'
BASE=R10/'review/R10-full-look3-1080p.mp4'
RANGES={'open_calm':(174,200),'clash':(598,627),'clash_release':(655,684),'shield':(1088,1105),
        'shield_smash':(1195,1217),'shield_hold':(1301,1327),'charge':(1911,1933),
        'blast':(1977,1995),'strike':(2165,2207),'shield_rush':(2323,2352),
        'landing':(2420,2450),'hero_calm':(1508,1533),'pole':(1701,1733),'final_calm':(2990,3010),
        'sword':(835,854),'seg1':(429,448),'two_swords':(2631,2655)}
EXTRA_RANGES={'first':(40,59),'walk':(118,136),'titan_rise':(248,265),
              'first_shield_hit':(1015,1031),'white_burst':(2218,2229),
              'last_snap':(3356,3376),'seg3_impact':(1458,1476),'settled_lock':(2919,2930)}

def decode(path,a,b):
    cmd=['ffmpeg','-nostdin','-loglevel','error','-filter_threads','1','-threads','1',
         '-ss',f'{max(0,(a-.4)/30):.8f}','-i',str(path),'-an','-sn','-vf','scale=384:216:flags=area',
         '-frames:v',str(b-a+1),'-threads','1','-pix_fmt','gray','-f','rawvideo','-']
    data=subprocess.check_output(cmd)
    return np.frombuffer(data,np.uint8).reshape(-1,216,384)
def measure(a,b):
    h,w=a.shape
    mask=np.full(a.shape,255,np.uint8)
    mask[round(h*.2):round(h*.82), round(w*.28):round(w*.72)]=0
    mask[:4]=0;mask[-12:]=0
    p=cv2.goodFeaturesToTrack(a,250,.006,5,mask=mask)
    if p is None: return None
    q,st,_=cv2.calcOpticalFlowPyrLK(a,b,p,None,winSize=(19,19),maxLevel=3)
    back,s2,_=cv2.calcOpticalFlowPyrLK(b,a,q,None,winSize=(19,19),maxLevel=3)
    keep=st[:,0].astype(bool)&s2[:,0].astype(bool)&(np.linalg.norm(p[:,0]-back[:,0],axis=1)<1.4)
    p,q=p[keep,0],q[keep,0]
    if len(p)<9: return None
    m,valid=cv2.estimateAffinePartial2D(p,q,method=cv2.RANSAC,ransacReprojThreshold=1.7,maxIters=750)
    if m is None:return None
    valid=valid[:,0].astype(bool)
    if valid.sum()<8:return None
    coverage=np.ptp(p[valid],axis=0)/[w,h]
    center=np.array([w/2,h/2]);d=m[:,:2]@center+m[:,2]-center
    return dict(dx=round(float(d[0]),2),dy=round(float(d[1]),2),roll=round(float(np.rad2deg(np.arctan2(m[1,0],m[0,0]))),3),
                scale=round(float(np.hypot(m[0,0],m[1,0])),4),inliers=int(valid.sum()),good=bool(valid.mean()>.38 and np.prod(coverage)>.13))
def main():
    data={}
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--extra',action='store_true')
    extra=parser.parse_args().extra
    for name,(a,b) in (EXTRA_RANGES if extra else RANGES).items():
        data[name]={}
        for key,path in [('source',SOURCE),('look3',BASE)]:
            frames=decode(path,a,b)
            data[name][key]={f:measure(frames[i-1],frames[i]) for i,f in enumerate(range(a,b+1)) if i}
        print(name,flush=True)
    (HERE/('extra-motion.json' if extra else 'motion.json')).write_text(json.dumps(data,ensure_ascii=False,indent=1))
if __name__=='__main__': main()
