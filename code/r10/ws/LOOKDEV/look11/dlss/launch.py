"""Submit hash-checked Look11 reconstruction parts to the selected idle 5090s."""
import argparse
import concurrent.futures
import hashlib
import os
from pathlib import Path
import shlex
import subprocess
import time
from plan import HERE,load_json,sha
ROOT='/data/r10render/look11/dlss'
def ssh(host,cmd,capture=False):
    return subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=8',host,cmd],check=True,capture_output=capture,text=True)
def distribute(host,path,remote):
    cmd=['rsync','-a',str(path),f'{host}:{remote}']
    subprocess.run([cmd[0],'-ni',*cmd[1:]],check=True)
    subprocess.run(cmd,check=True)
def prepare(host,tag):
    d=ROOT+'/'+tag
    ssh(host,f'mkdir -p {d}/parts {d}/logs {ROOT}/code')
    distribute(host,HERE/'reconstruct.py',ROOT+'/code/')
    distribute(host,HERE/'plan.json',d+'/')
    r=ssh(host,f"sha256sum {d}/plan.json {ROOT}/code/reconstruct.py",True).stdout.splitlines()
    assert r[0].split()[0]==sha(HERE/'plan.json') and r[1].split()[0]==sha(HERE/'reconstruct.py')
    return d
def launch(host,indices,starts,tag,source=None):
    cmd=[]
    if source:cmd.append(f'export WANZHOU_LOOK11_MOVIE={shlex.quote(source)}')
    who=' '.join(map(str,starts));folder=ROOT+'/'+tag
    for gpu in indices:
        cmd.append(f'nohup env OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 nice -n 12 /data/env/fp4/bin/python -u {ROOT}/code/reconstruct.py render {folder}/plan.json --gpu {gpu} --starts {who} > {folder}/logs/{gpu}.log 2>&1 </dev/null &')
    ssh(host,'\n'.join(cmd))
def done(host,d):
    result=ssh(host,f"cd {d}/parts && find . -name done.json -printf '%h\\n'",True)
    return set(result.stdout.split())
def collect(tag):
    d=ROOT+'/'+tag
    names=done('5090dv23',d)-done('5090dv22',d)
    for name in names:
        assert len(name)==13 and name.startswith('./') and name[2:7].isdigit() and name[8:].isdigit()
    if not names:return
    pp=[n+'/'+f for n in sorted(names) for f in ('render.mp4','process.log','done.json')]
    first=subprocess.Popen(['ssh','5090dv23',f'cd {d}/parts && tar -cf - '+' '.join(pp)],stdout=subprocess.PIPE)
    second=subprocess.Popen(['ssh','5090dv22',f'cd {d}/parts && tar -xf -'],stdin=first.stdout)
    first.stdout.close()
    assert second.wait()==0 and first.wait()==0
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--dv22',type=int,nargs='+',required=True)
    p.add_argument('--dv23',type=int,nargs='*',default=[])
    p.add_argument('--source23',type=str)
    p.add_argument('--resume',action='store_true')
    a=p.parse_args();plan=load_json(HERE/'plan.json');tag=sha(HERE/'plan.json')[:16]
    jobs=sorted([s for s in plan['segments'] if s['method']=='NGX'],key=lambda s:s['end']-s['guide_start'],reverse=True)
    nodes={'5090dv22':a.dv22}
    if a.dv23:nodes['5090dv23']=a.dv23;assert a.source23
    if not a.resume:
        for host in nodes:prepare(host,tag)
        buckets={h:[] for h in nodes};cost={h:0 for h in nodes}
        for s in jobs:
            node=min(nodes,key=lambda h:cost[h]/len(nodes[h]))
            buckets[node].append(s['start']); cost[node]+=s['end']-s['guide_start']
        for h,g in nodes.items():
            if buckets[h]:launch(h,g,buckets[h],tag,a.source23 if h=='5090dv23' else None)
    while True:
        if a.dv23:collect(tag)
        completed=done('5090dv22',ROOT+'/'+tag)
        assert len(completed)<=len(jobs)
        print(f'{len(completed)}/{len(jobs)} Look11 segments verified',flush=True)
        if len(completed)==len(jobs):break
        time.sleep(12)
    subprocess.run(['python3',str(HERE/'deliver.py'),str(HERE/'plan.json')],check=True)
if __name__=='__main__':main()
