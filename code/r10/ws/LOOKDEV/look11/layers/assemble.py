"""Assemble one complete camera-aligned layer from verified NGX evaluations."""
import argparse
import json
import os
from pathlib import Path
import subprocess
from layers import ROOT, SOURCE, SOURCE_SHA, RUNNER_SHA, atomic_json, w

def master(n):
    return ROOT/f'L{n}'/f'R10-full-look11-DLAA{n}-4K60-HEVC.mp4'

def assemble(level):
    plan=json.loads((ROOT/'code/plan.json').read_text())
    assert plan['source_sha256']==SOURCE_SHA==w.sha(SOURCE)
    cuts=plan['true_cuts']
    assert cuts==w.SHOTS['cuts']
    dest=ROOT/f'L{level}';dest.mkdir(exist_ok=True)
    output=master(level)
    if (dest/'receipts.json').exists() and output.is_file():
        old=json.loads((dest/'receipts.json').read_text())
        if old['master_sha256']==w.sha(output):return
    idx=[]; rows=[]; us=0
    for start,end in zip(cuts,cuts[1:]+[6884]):
        p=ROOT/'parts'/f'{start:05d}-{end:05d}'
        rec=json.loads((p/f'L{level}.json').read_text())
        path=p/f'L{level}.mp4'
        assert (rec['start'],rec['end'],rec['evaluations'],rec['true_reset'])==(start,end,end-start,start)
        assert rec['input_sha256']==SOURCE_SHA and rec['runner_sha256']==RUNNER_SHA and rec['file_sha256']==w.sha(path)
        assert rec['source_layer']==level-1
        lines=[l.split() for l in (p/f'L{level}.log').read_text().splitlines() if l.startswith('FRAME_DONE ')]
        assert [int(x[1]) for x in lines]==list(range(start,end)) and [int(x[1]) for x in lines if x[2]=='reset=1']==[start]
        new_us=(end*1000000+30)//60
        idx.append(f"file '{path}'\nduration {(new_us-us)/1e6:.6f}\n");us=new_us
        rows.append(rec)
    table=dest/'concat.txt';table.write_text(''.join(idx))
    temp=dest/('partial-'+output.name)
    subprocess.run([w.FF,'-nostdin','-v','error','-xerror','-y','-f','concat','-safe','0','-i',str(table),'-i',str(SOURCE),
                    '-map','0:v:0','-map','1:a:0','-c','copy','-tag:v','hvc1','-video_track_timescale','15360','-movflags','+faststart',str(temp)],check=True)
    temp.replace(output)
    prev=master(level-1) if level>2 else SOURCE
    assert prev.is_file()
    atomic_json(dest/'receipts.json',dict(layer=level,frames=6884,source_master_sha256=SOURCE_SHA,input_sha256=w.sha(prev),master_sha256=w.sha(output),
                intermediate_format='display-sRGB RGB48 little-endian before previous layer HEVC encoding' if level>2 else 'sealed 4K DLAA1 Main 10 decoded to display-sRGB RGB48',
                guidance='one DIS Medium and relative-depth field from DLAA1, reused across all four added layers',true_camera_cuts=cuts,
                evaluations=sum(x['evaluations'] for x in rows),output_bytes=output.stat().st_size,runner_sha256=RUNNER_SHA,parts=rows))
    print('ASSEMBLED',level,output,w.sha(output),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('level',type=int,choices=range(2,6));assemble(p.parse_args().level)
