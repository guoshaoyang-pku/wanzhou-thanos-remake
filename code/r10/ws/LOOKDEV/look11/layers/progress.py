"""Small live progress report without touching any GPU."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess

ROOT='/data/r10render/look11/layers'
P=Path(__file__).resolve().parent
plan=json.loads((P/'plan.json').read_text())['hosts']
def read(host):
    cmd=f"cd {ROOT}/parts && for p in */L[2-5].log; do echo \"$p $(tail -c 2500 \"$p\" | grep '^FRAME_DONE ' | tail -1)\"; done"
    out=subprocess.check_output(['ssh','-o','BatchMode=yes',host,cmd],text=True)
    jobs={a:b for a,b in plan[host]}
    cnt=Counter()
    for line in out.splitlines():
        for i,token in enumerate(line.split()):
            if token!='FRAME_DONE':continue
            try:
                stem,num=line.split()[i-1].split('/')
                lo,hi=map(int,stem.split('-'));level=int(num[1])
                if lo in jobs:cnt[level]+=min(hi-lo,int(line.split()[i+1])-lo+1)
            except (ValueError,IndexError):pass
    return host,dict(cnt)
if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:
        for h,c in pool.map(read,plan):print(h,c)
