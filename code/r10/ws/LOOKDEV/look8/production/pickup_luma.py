"""Inspect the decoded exposure of a small set of frames, on the render host."""
import json
import statistics
import subprocess
import sys

FF='/data/r10render/look3/tools/ffmpeg'
W,H=96,54


def values(path,ticks):
    start=((min(ticks)-2)//60)*60;end=max(ticks)+3
    raw=subprocess.check_output([FF,'-v','error','-xerror','-ss',f'{start/60:.9f}','-threads','4','-i',path,
                                 '-map','0:v','-an','-vf',f'scale={W}:{H}:flags=area,format=gray',
                                 '-frames:v',str(end-start),'-pix_fmt','gray','-f','rawvideo','-'])
    assert len(raw)==(end-start)*W*H
    result={}
    for t in sorted(set(ticks)):
        frame=sorted(raw[(t-start)*W*H:(t-start+1)*W*H])
        result[t]=dict(mean=round(statistics.fmean(frame),2),p10=frame[len(frame)//10],
                       p90=frame[len(frame)*9//10],above_32=round(sum(x>32 for x in frame)/len(frame),4))
    return result


if __name__=='__main__':
    old,new,*times=sys.argv[1:];ticks=list(map(int,times))
    a=values(old,ticks);b=values(new,ticks)
    print(json.dumps({t:{'old':a[t],'new':b[t]} for t in ticks}))
