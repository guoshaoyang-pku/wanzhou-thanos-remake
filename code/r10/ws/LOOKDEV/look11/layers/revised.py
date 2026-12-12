"""Replace the A2 camera in each retained master while keeping every other HEVC packet."""
import argparse
import fcntl
import json
from pathlib import Path
import subprocess
import time
import layers
from assemble import master
from packets import packets,verify
from layers import ROOT, SOURCE, RUNNER_SHA, OLD, w, atomic_json
REV=ROOT/'look11b'
START, END = 212,308

def corrected(level):
    name=f'R10-full-look11b-DLAA{level}-4K60-HEVC.mp4' if level>1 else 'R10-full-look11b-DLSS-4K60-HEVC.mp4'
    return REV/f'L{level}'/name

def splice(level, native, camera, signature):
    base=master(level) if level>1 else SOURCE
    path=corrected(level);dest=path.parent;dest.mkdir(parents=True,exist_ok=True)
    if (dest/'receipts.json').exists():
        record=json.loads((dest/'receipts.json').read_text())
        assert record['master_sha256']==w.sha(path) and record['native_sha256']==signature
        return
    args=[w.FF,'-nostdin','-v','error','-xerror','-y']
    subprocess.run([*args,'-i',str(base),'-map','0:v:0','-an','-c','copy','-tag:v','hvc1','-f','segment',
                    '-segment_times','3.533333,5.133333','-segment_time_delta','0.008333','-reset_timestamps','1',
                    '-segment_format_options','video_track_timescale=15360',str(dest/'base%02d.mp4')],check=True)
    pieces=[dest/'base00.mp4',camera,dest/'base02.mp4']
    sizes=[len(packets(p,'v')) for p in pieces]
    assert sizes==[212,96,6576]
    last=0; lines=[]
    for p,count in zip(pieces,sizes):
        stop=last+count
        us=(stop*1000000+30)//60-(last*1000000+30)//60
        lines.append(f"file '{p}'\nduration {us/1e6:.6f}\n");last=stop
    table=dest/'reuse.txt';table.write_text(''.join(lines))
    tmp=dest/('pending-'+path.name)
    subprocess.run([*args,'-f','concat','-safe','0','-i',str(table),'-i',str(native),'-map','0:v:0','-map','1:a:0',
                    '-c','copy','-tag:v','hvc1','-video_track_timescale','15360','-movflags','+faststart',str(tmp)],check=True)
    qa=verify(native,tmp,base,(START,END))
    assert w.sha(native)==signature
    rec_file=camera.parent/('done.json' if level==1 else f'L{level}.json')
    rec=json.loads(rec_file.read_text())
    assert rec['file_sha256']==w.sha(camera) and rec['runner_sha256']==RUNNER_SHA and (rec['start'],rec['end'])==(START,END)
    assert rec.get('eval_count',rec.get('evaluations'))==96
    if level==1:
        assert rec['input_sha256']==signature
    else:
        assert rec['input_sha256']==w.sha(corrected(1)) and rec['source_layer']==level-1
    tmp.replace(path)
    atomic_json(dest/'packets.json',qa)
    atomic_json(dest/'receipts.json',dict(input_sha256=signature,source_layer_master_sha256=w.sha(corrected(level-1)) if level>1 else signature,
        native_sha256=signature,base_layer_sha256=w.sha(base),master_sha256=qa['sha256'],output_bytes=path.stat().st_size,
        runner_sha256=RUNNER_SHA,layer=level,camera=[START,END],changed_evaluations=96,other_camera_packets=6788,source=rec))
    for name in ['base00.mp4','base01.mp4','base02.mp4']:
        (dest/name).unlink()
    print('REVISED_MASTER',level,path,qa['sha256'],flush=True)

def render(gpu,native,signature):
    assert w.sha(native)==signature and w.sha(OLD/'stream')==RUNNER_SHA
    REV.mkdir(exist_ok=True,parents=True)
    with open('/data/r10render/look3/locks/gpu-'+str(gpu)+'.lock','a') as lease:
        while True:
            fcntl.flock(lease,fcntl.LOCK_EX)
            if w.idle(gpu):
                time.sleep(1)
                if w.idle(gpu):break
            fcntl.flock(lease,fcntl.LOCK_UN);time.sleep(4)
        w.FILM=native;w.SHOTS={**w.SHOTS,'sha256':signature}
        assert START in w.SHOTS['cuts'] and END in w.SHOTS['cuts']
        a=REV/'partsL1';a.mkdir(exist_ok=True)
        w.process(gpu,(START,START,END),a)
        splice(1,native,a/'00212-00308/render.mp4',signature)
        layers.SOURCE=corrected(1);layers.SOURCE_SHA=w.sha(layers.SOURCE)
        part=REV/'parts'/'00212-00308'
        if not (part/'L5.json').is_file():layers.camera(gpu,START,END,part)
    print('RELEASED',gpu,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['render','splice']);p.add_argument('native',type=Path);p.add_argument('signature')
    p.add_argument('--gpu',type=int);p.add_argument('--level',type=int)
    args=p.parse_args()
    if args.action=='render':render(args.gpu,args.native,args.signature)
    else:
        assert 2<=args.level<=5
        splice(args.level,args.native,REV/'parts'/'00212-00308'/f'L{args.level}.mp4',args.signature)
