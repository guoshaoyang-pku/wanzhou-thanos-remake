"""Fetch completed Look11 revision, verify local packets and publish it atomically."""
import argparse
import concurrent.futures
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import sys
from plan import HERE,OLD,R10,load_json,sha
HOST='5090dv22'
ROOT='/data/r10render/look11/dlss'
def remote(cmd):
    subprocess.run(['ssh','-o','BatchMode=yes',HOST,cmd],check=True)
def fetch(src,dest):
    subprocess.run(['rsync','-a','--partial',f'{HOST}:{src}',str(dest)],check=True)
def main():
    p=argparse.ArgumentParser();p.add_argument('plan',type=Path);a=p.parse_args()
    plan=load_json(a.plan)
    tag=sha(a.plan)[:16]
    name='R10-full-look11-DLSS-4K60-HEVC.mp4'
    rem=ROOT+'/'+tag+'/delivery'
    source=R10/'review/R10-full-look11-4K60-HEVC.mp4'
    source_remote=shlex.quote(plan['remote_source'])
    assert sha(source)==plan['input_sha256']
    remote(f'cd {ROOT}/code && OPENBLAS_NUM_THREADS=1 nice -n 12 /data/env/fp4/bin/python reconstruct.py join ../{tag}/plan.json')
    qa_command=f'OPENBLAS_NUM_THREADS=1 nice -n 16 /data/env/fp4/bin/python /data/r10render/look10/dlss/code/check_full.py {source_remote} {rem}/{name} {rem}'
    target=R10/'review'/name
    tmp=target.with_name('.'+name+'.partial.mp4')
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        qa=executor.submit(remote,qa_command)
        fetch(rem+'/'+name,tmp)
        fetch(rem+'/receipts.json',HERE/'receipts.json')
        subprocess.run([sys.executable,str(OLD/'validate.py'),str(source),str(tmp),str(HERE)],check=True)
        subprocess.run([sys.executable,str(HERE/'compare_packets.py'),str(R10/'review/R10-full-look10-DLSS-4K60-HEVC.mp4'),str(tmp),str(a.plan),str(HERE/'dlaa-packets.json')],check=True)
        qa.result()
    fetch(rem+'/full-decode.json',HERE/'full-decode.json')
    tmp.replace(target)
    print('LOOK11_DELIVERED',target)
if __name__=='__main__':main()
