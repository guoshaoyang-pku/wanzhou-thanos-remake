"""Validate Look11b RGB48-cascade masters on the farm and publish only these versions locally."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import sys
import time
from monitor import HERE, OLD, OUT, PRIMARY, ROOT, fetch, ssh

REV=ROOT+'/look11b'
def exists(path):return ssh(PRIMARY,'if test -f '+shlex.quote(path)+'; then echo yes; fi',True).stdout.strip()=='yes'
def name(n):return f'R10-full-look11b-DLAA{n}-4K60-HEVC.mp4' if n>1 else 'R10-full-look11b-DLSS-4K60-HEVC.mp4'
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def deliver(n,native,signature):
    local=HERE/'look11b'/f'L{n}';local.mkdir(parents=True,exist_ok=True)
    source=OUT/'R10-full-look11b-4K60-HEVC.mp4'
    assert sha(source)==signature
    d=REV+f'/L{n}'
    if n>1:
        while not exists(ROOT+f'/L{n}/receipts.json') or not exists(REV+f'/parts/00212-00308/L{n}.json'):
            time.sleep(8)
        ssh(PRIMARY,f'cd {ROOT}/code && OPENBLAS_NUM_THREADS=1 nice -n 14 /data/env/fp4/bin/python revised.py splice {shlex.quote(native)} {signature} --level {n}')
    else:
        while not exists(d+'/receipts.json'):time.sleep(7)
    target=OUT/name(n)
    tmp=OUT/('.'+name(n)+'.partial.mp4')
    if target.is_file() and (local/'delivery.json').is_file() and (local/'full-decode.json').is_file():
        if sha(target)==json.loads((local/'delivery.json').read_text())['output_sha256']:return
    prev=REV+f'/L{n-1}/'+name(n-1) if n>1 else native
    cli=shlex.join(['/data/env/fp4/bin/python','/data/r10render/look10/dlss/code/check_full.py',prev,d+'/'+name(n),d])
    with ThreadPoolExecutor(1) as pool:
        qa=pool.submit(ssh,PRIMARY,'OPENBLAS_NUM_THREADS=1 nice -n 17 '+cli)
        fetch(d+'/'+name(n),tmp)
        for f in ('receipts.json','packets.json'):fetch(d+'/'+f,local/f)
        subprocess.run([sys.executable,str(OLD/'validate.py'),str(source),str(tmp),str(local)],check=True)
        qa.result()
    fetch(d+'/full-decode.json',local/'full-decode.json')
    tmp.replace(target)
    print('LOOK11B_DELIVERED',n,target,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('native');p.add_argument('signature');args=p.parse_args()
    for n in range(1,6):deliver(n,args.native,args.signature)
