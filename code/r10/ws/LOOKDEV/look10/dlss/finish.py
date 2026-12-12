"""Monitor both workers, harvest completed segments, and verify before publishing locally."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
from harvest import main as harvest
here=Path(__file__).resolve().parent
r10=here.parents[3]
remote='/data/r10render/look10/dlss'
out_name='R10-full-look9-DLSS-4K60-HEVC.mp4'
def status():
    subs=[subprocess.Popen(['ssh',node,f"cd {remote} && find parts -name done.json -exec cat {{}} \\; | awk '/\"start\":|\042end\042:/ {{gsub(/,/,\042\042);printf \042%s \042,$2}}'"],stdout=subprocess.PIPE) for node in ('5090dv22','5090dv23')]
    pairs=set()
    for p in subs:
        buf,_=p.communicate(timeout=25)
        if p.returncode:raise RuntimeError('remote status failed')
        v=list(map(int,buf.split()))
        assert len(v)%2==0
        pairs.update(zip(v[::2],v[1::2]))
    return sum(e-s for s,e in pairs),len(pairs)
last=-1
while True:
    try:
        harvest()
        total,n=status()
    except subprocess.CalledProcessError as ex:
        print('Harvest retry',ex,flush=True);time.sleep(10);continue
    if total!=last:print(time.strftime('%H:%M:%S'),total,'of 6884 in',n,'chunks',flush=True);last=total
    if total==6884:break
    time.sleep(18)
harvest()
subprocess.run(['ssh','5090dv22',f'cd {remote}/code && OPENBLAS_NUM_THREADS=1 nice -n 14 /data/env/fp4/bin/python assemble.py'],check=True)
qa=subprocess.Popen(['ssh','5090dv22',f'cd {remote}/code && OPENBLAS_NUM_THREADS=1 nice -n 16 /data/env/fp4/bin/python check_full.py'])
temp=r10/'review'/('.'+out_name+'.partial.mp4')
receipt=here/'receipts.json'
subprocess.run(['rsync','-a','--partial',f'5090dv22:{remote}/delivery/{out_name}',str(temp)],check=True)
subprocess.run(['rsync','-a',f'5090dv22:{remote}/delivery/receipts.json',str(receipt)],check=True)
subprocess.run(['python3',str(here/'validate.py'),str(r10/'review/R10-full-look9-4K60-HEVC.mp4'),str(temp),str(here)],check=True)
assert qa.wait()==0
subprocess.run(['rsync','-a',f'5090dv22:{remote}/delivery/full-decode.json',str(here/'full-decode.json')],check=True)
temp.replace(r10/'review'/out_name)
print('DELIVERY',r10/'review'/out_name,flush=True)
