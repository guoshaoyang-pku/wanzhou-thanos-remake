"""Read farm receipts and slot occupancy without blocking on the NVIDIA driver."""
import json,os,re,subprocess,time
from pathlib import Path
root=Path('/data/r10render/look3')
run=root/'look5-4k60'
cap=root/'look4-4k'
cache=cap/'gpu-capacity.csv'
def age(p):
    return time.time()-p.stat().st_mtime if p.exists() else 999
if age(cache)>7:
    subprocess.Popen(['flock','-n','gpu-capacity.lock','bash','-c',
        'timeout -k 2 24 nvidia-smi --query-gpu=index,utilization.gpu,memory.used --format=csv,noheader,nounits >gpu-capacity.tmp && mv gpu-capacity.tmp gpu-capacity.csv'],
        cwd=cap,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
idle=[]
if age(cache)<25:
    idle=[g for g,u,m in [list(map(int,s.split(','))) for s in cache.read_text().splitlines()] if u<10 and m<256]
done={p.parent.name:(p.parent/'chunk.sha256').read_text().strip() for p in (run/'results').glob('*/chunk.mp4')}
procs=subprocess.check_output(['ps','-eo','args='],text=True)
active={};base_active=set()
for line in procs.splitlines():
    m=re.match(r'^bash .*/look5-4k60/config/worker.sh (\d+) (\w+) (\d+) (\d+) (\w+) (\w+)$',line.strip())
    if m:
        gpu,tag,a,b,base,scene=m.groups()
        active[int(gpu)]=f'{tag}_{a}_{b}-{base[:12]}-{scene[:12]}'
    m=re.match(r'^bash .*/look4-4k/config/render_job.sh look4-4k (\d+) ',line.strip())
    if m:base_active.add(int(m[1]))
bad={}
for item in (run/'attempts').glob('*.rc'):
    try:rc=int(item.read_text())
    except ValueError:continue
    if rc not in (0,74,75):bad.setdefault(item.name.split('@')[0],[]).append(rc)
print(json.dumps(dict(done=done,active=active,idle=[g for g in idle if g not in active and g not in base_active],bad=bad)))
