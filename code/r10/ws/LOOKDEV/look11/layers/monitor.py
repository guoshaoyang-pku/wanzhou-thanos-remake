"""Harvest only finished stages; assemble, decode and atomically publish each local master."""
import concurrent.futures
import json
from pathlib import Path
import shlex
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
R10=HERE.parents[3]
OUT=R10/'review'
OLD=HERE.parents[1]/'look10/dlss'
ROOT='/data/r10render/look11/layers'
PRIMARY='5090dv22'; SECONDARY='5090dv23'
plan=json.loads((HERE/'plan.json').read_text())
def ssh(h,cmd,capture=False):
    return subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=8',h,cmd],text=True,capture_output=capture,check=True)
def snapshots(h):
    data=ssh(h,f'cd {ROOT}/parts && find . -name "L[2-5].json" -print',True).stdout
    return set(data.split())
def transfer(names):
    if not names:return
    files=[]
    for f in sorted(names):
        assert f.startswith('./') and len(f.split('/'))==3 and f[-7:] in {'L2.json','L3.json','L4.json','L5.json'}
        files.extend([f[:-4]+'mp4',f[:-4]+'log',f])
    quoted=shlex.join(files)
    producer=subprocess.Popen(['ssh',SECONDARY,f'cd {ROOT}/parts && tar -cf - {quoted}'],stdout=subprocess.PIPE)
    consumer=subprocess.Popen(['ssh',PRIMARY,f'cd {ROOT}/parts && tar -xf -'],stdin=producer.stdout)
    producer.stdout.close()
    assert consumer.wait()==0 and producer.wait()==0
def fetch(remote,local):
    subprocess.run(['rsync','-a','--partial',PRIMARY+':'+remote,str(local)],check=True)
def filename(n):
    return f'R10-full-look11-DLAA{n}-4K60-HEVC.mp4'
def production_source(n):
    return ROOT+'/input/R10-full-look11-DLSS-4K60-HEVC.mp4' if n==2 else ROOT+f'/L{n-1}/'+filename(n-1)
def deliver(n):
    name=filename(n)
    d=ROOT+f'/L{n}'
    arem=production_source(n)
    local=HERE/f'L{n}';local.mkdir(exist_ok=True)
    if (local/'packets.json').is_file() and (local/'full-decode.json').is_file():return
    ssh(PRIMARY,f'cd {ROOT}/code && OPENBLAS_NUM_THREADS=1 nice -n 14 /data/env/fp4/bin/python assemble.py {n}')
    print('REMOTE_MASTER',n,d+'/'+name,flush=True)
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        cmd1=f'OPENBLAS_NUM_THREADS=1 nice -n 17 /data/env/fp4/bin/python /data/r10render/look10/dlss/code/check_full.py {arem} {d}/{name} {d}'
        cmd2=f'cd {ROOT}/code && OPENBLAS_NUM_THREADS=1 nice -n 17 /data/env/fp4/bin/python packets.py {arem} {d}/{name} {d}/packets.json'
        for future in [pool.submit(ssh,PRIMARY,c) for c in (cmd1,cmd2)]:future.result()
    for file in ('receipts.json','packets.json','full-decode.json'):
        fetch(d+'/'+file,local/file)
    print('REMOTE_VERIFIED',n,name,flush=True)
def main():
    next_layer=2
    while next_layer<=5:
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            pri,sec=list(pool.map(snapshots,[PRIMARY,SECONDARY]))
        transfer(sec-pri)
        parts=pri|sec
        counts={n:len([p for p in parts if p.endswith(f'/L{n}.json')]) for n in range(2,6)}
        print('STAGES',counts,flush=True)
        while next_layer<=5 and counts[next_layer]==len(plan['true_cuts']):
            deliver(next_layer)
            next_layer+=1
        if next_layer<=5:time.sleep(12)
if __name__=='__main__':main()
