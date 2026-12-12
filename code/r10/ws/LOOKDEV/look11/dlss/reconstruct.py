"""Run original single-layer DLAA on new exposures and reuse signed Look10 packets."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

OLD=Path('/data/r10render/look10/dlss')
ROOT=Path('/data/r10render/look11/dlss')
sys.path.insert(0,str(OLD/'code'))
import worker as w
def read(p):return json.loads(Path(p).read_text())
def piece(a,b):return f'{a:05d}-{b:05d}'
def active(s):return s['method']=='NGX'
def run(gpu,plan,tag,selection):
    w.FILM=Path(os.environ.get('WANZHOU_LOOK11_MOVIE',plan['remote_source']))
    w.SHOTS={**w.SHOTS,'sha256':plan['input_sha256'],'cuts':plan['actual_cuts']}
    assert w.sha(w.FILM)==plan['input_sha256']
    assert w.sha(w.CODE/'stream')==plan['runner_sha256']
    rows=[s for s in plan['segments'] if active(s) and (not selection or s['start'] in selection)]
    out=ROOT/tag/'parts';out.mkdir(exist_ok=True,parents=True)
    while True:
        pending=[s for s in rows if not (out/piece(s['start'],s['end'])/'done.json').exists()]
        if not pending:return
        with open('/data/r10render/look3/locks/gpu-'+str(gpu)+'.lock','a') as lock:
            try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:time.sleep(4);continue
            if not w.idle(gpu):time.sleep(3);continue
            time.sleep(1)
            if not w.idle(gpu):continue
            for s in pending:
                stem=piece(s['start'],s['end'])
                with (out/(stem+'.claim')).open('a') as claim:
                    try:fcntl.flock(claim,fcntl.LOCK_EX|fcntl.LOCK_NB)
                    except BlockingIOError:continue
                    if (out/stem/'done.json').exists():continue
                    print('START',stem,'GPU',gpu,'history',s['guide_start'],flush=True)
                    w.process(gpu,(s['guide_start'],s['start'],s['end']),out)
                    break
            else:return
def join(plan,tag):
    old=read(OLD/'revision/delivery/receipts.json')
    assert old['master_sha256']==plan['baseline_dlaa_sha256']
    baseline={(p['start'],p['end']):p for p in old['parts']}
    dest=ROOT/tag/'delivery';dest.mkdir(exist_ok=True,parents=True)
    rows=[];lines=[];total=elapsed=0
    verified={}
    for s in plan['segments']:
        a,b=s['start'],s['end']
        assert total==a
        src=baseline[s['baseline_start'],s['baseline_end']]
        if active(s):
            part=ROOT/tag/'parts'/piece(a,b)
            rec=read(part/'done.json')
            assert rec['input_sha256']==plan['input_sha256'] and rec['guide_start']==s['guide_start'] and rec['start']==a and rec['end']==b
            assert rec['runner_sha256']==plan['runner_sha256']
            evaluations=[line.split() for line in (part/'process.log').read_text().splitlines() if line.startswith('FRAME_DONE ')]
            assert [int(r[1]) for r in evaluations]==list(range(s['guide_start'],b))
            assert [int(r[1]) for r in evaluations if r[2]=='reset=1']==[s['guide_start']]
            path=part/'render.mp4'
            assert w.sha(path)==rec['file_sha256']
        else:
            orig=OLD/'revision' if src['origin']=='Look10 new source' else OLD
            pp=orig/'parts'/piece(src['start'],src['end'])/'render.mp4'
            if pp not in verified:verified[pp]=w.sha(pp)
            assert verified[pp]==src['file_sha256']
            path=pp
            if s['method']=='copy_prefix':
                path=dest/f'prefix-{a}-{b}.mp4'
                subprocess.run([w.FF,'-v','error','-xerror','-y','-i',str(pp),'-map','0:v:0','-frames:v',str(b-a),'-an','-c','copy','-tag:v','hvc1','-video_track_timescale','15360',str(path)],check=True)
            rec={'retained_from_sha256':src['file_sha256'],'first_packet_in_source':0,'copied_packets':b-a}
        total=b
        until=(total*1000000+30)//60
        lines.append(f"file '{path}'\nduration {(until-elapsed)/1e6:.6f}\n")
        elapsed=until
        rows.append({**s,'source':rec})
    assert total==6884
    idx=dest/'parts.txt';idx.write_text(''.join(lines))
    out=dest/'R10-full-look11-DLSS-4K60-HEVC.mp4'
    subprocess.run([w.FF,'-nostdin','-v','error','-xerror','-y','-f','concat','-safe','0','-i',str(idx),'-i',plan['remote_source'],'-map','0:v:0','-map','1:a:0','-c','copy','-tag:v','hvc1','-video_track_timescale','15360','-movflags','+faststart',str(out)],check=True)
    receipt={k:v for k,v in plan.items() if k!='segments'}
    receipt.update(parts=rows,master_sha256=w.sha(out),output_bytes=out.stat().st_size)
    (dest/'receipts.json').write_text(json.dumps(receipt,indent=1))
    print('LOOK11 ASSEMBLED',total,receipt['master_sha256'])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['render','join']);p.add_argument('plan',type=Path);p.add_argument('--gpu',type=int);p.add_argument('--starts',type=int,nargs='*')
    a=p.parse_args();plan=read(a.plan);tag=hashlib.sha256(a.plan.read_bytes()).hexdigest()[:16]
    if a.action=='render':run(a.gpu,plan,tag,set(a.starts or []))
    else:join(plan,tag)
