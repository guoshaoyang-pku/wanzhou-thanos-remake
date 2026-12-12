"""Evaluate the two updated Look10 shots and reuse untouched Look9 DLAA packets."""
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import worker as w
ORIGINAL=w.BASE
NEW=ORIGINAL/'revision'
NEW.mkdir(exist_ok=True)
SOURCE=json.loads((NEW/'source.json').read_text())
w.FILM=Path(SOURCE['remote_path'])
w.SHOTS={**w.SHOTS,'sha256':SOURCE['sha256']}
DIFFERENCE=(5210,5598)
piece=lambda a: f'{a[1]:05d}-{a[2]:05d}'
updates=[a for a in w.chunks() if a[1]>=5210 and a[2]<=5598]
assert [(a[1],a[2]) for a in updates]==[(5210,5290),(5290,5370),(5370,5484),(5484,5598)]
def render(gpu):
    assert w.sha(w.FILM)==SOURCE['sha256']
    out=NEW/'parts';out.mkdir(exist_ok=True)
    while True:
        todo=[a for a in updates if not (out/piece(a)/'done.json').exists()]
        if not todo:return
        with open('/data/r10render/look3/locks/gpu-'+str(gpu)+'.lock','a') as lock:
            try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:time.sleep(4);continue
            if not w.idle(gpu):time.sleep(3);continue
            time.sleep(1)
            if not w.idle(gpu):continue
            for a in todo:
                with (out/(piece(a)+'.claim')).open('a') as claim:
                    try:fcntl.flock(claim,fcntl.LOCK_EX|fcntl.LOCK_NB)
                    except BlockingIOError:continue
                    if (out/piece(a)/'done.json').exists():continue
                    print('START REVISION',piece(a),'GPU',gpu,flush=True)
                    w.process(gpu,a,out)
                    break
            else:return
def join():
    orig=json.loads((ORIGINAL/'delivery/receipts.json').read_text())
    known={(x['start'],x['end']):x for x in orig['parts']}
    recs=[];idx=[];total=0;us=0;changed=0
    dest=NEW/'delivery';dest.mkdir(exist_ok=True)
    for a in w.chunks():
        lo,start,end=a
        assert total==start
        if a in updates:
            part=NEW/'parts'/piece(a);changed+=end-start
            rec=json.loads((part/'done.json').read_text())
            assert rec['input_sha256']==SOURCE['sha256']
        else:
            part=ORIGINAL/'parts'/piece(a)
            rec=known[start,end]
            assert rec['input_sha256']==orig['input_sha256']
        assert rec['guide_start']==lo and rec['start']==start and rec['end']==end
        assert rec['runner_sha256']==orig['runner_sha256']
        assert w.sha(part/'render.mp4')==rec['file_sha256']
        log=(part/'process.log').read_text().splitlines()
        frames=[r.split() for r in log if r.startswith('FRAME_DONE ')]
        assert [int(r[1]) for r in frames]==list(range(lo,end))
        assert [int(r[1]) for r in frames if r[2]=='reset=1']==[lo]
        total=end
        next_us=(total*1000000+30)//60
        idx.append(f"file '{part/'render.mp4'}'\nduration {(next_us-us)/1e6:.6f}\n");us=next_us
        recs.append({**rec,'origin':('Look10 new source' if a in updates else 'Look9 preserved DLAA segment')})
    assert total==6884 and changed==388
    table=dest/'parts.txt';table.write_text(''.join(idx))
    output=dest/'R10-full-look10-DLSS-4K60-HEVC.mp4'
    subprocess.run([w.FF,'-v','error','-xerror','-y','-f','concat','-safe','0','-i',str(table),'-i',str(w.FILM),'-map','0:v:0','-map','1:a:0','-c','copy','-tag:v','hvc1','-video_track_timescale','15360','-movflags','+faststart',str(output)],check=True)
    (dest/'receipts.json').write_text(json.dumps(dict(input_sha256=SOURCE['sha256'],look9_input_sha256=orig['input_sha256'],look9_dlaa_sha256=orig['master_sha256'],master_sha256=w.sha(output),runner_sha256=orig['runner_sha256'],redone_native_frames=changed,retained_native_frames=total-changed,redone_evaluations=sum(x['eval_count'] for x in recs if x['origin']=='Look10 new source'),parts=recs),indent=1))
    print('LOOK10 ASSEMBLED',total,changed,w.sha(output))
if sys.argv[1]=='render':render(int(sys.argv[2]))
elif sys.argv[1]=='join':join()
else:raise ValueError(sys.argv)
