"""Stage signed code and launch an idle-only worker for each authorized device."""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent
ROOT='/data/r10render/look11/layers'
HOSTS={'5090dv22':list(range(8)),'5090dv23':list(range(1,8))}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def setup(h):
    run=lambda args:subprocess.run(args,check=True)
    run(['ssh',h,f'mkdir -p {ROOT}/code {ROOT}/logs {ROOT}/parts'])
    sync=['rsync','-a',str(HERE/'layers.py'),str(HERE/'plan.json'),f'{h}:{ROOT}/code/']
    run([sync[0],'-ni',*sync[1:]]);run(sync)
    hashes=subprocess.check_output(['ssh',h,f'cd {ROOT} && sha256sum code/layers.py code/plan.json input/R10-full-look11-DLSS-4K60-HEVC.mp4'],text=True).splitlines()
    assert [l.split()[0] for l in hashes]==[sha(HERE/'layers.py'),sha(HERE/'plan.json'),'2437d131c80b51f471361cf07ab29965db4645e9510f16b1f741c3480c6ec0ef']
    workers=[f'nohup env OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 nice -n 12 /data/env/fp4/bin/python -u {ROOT}/code/layers.py {gpu} {h} >{ROOT}/logs/{gpu}.log 2>&1 </dev/null &' for gpu in HOSTS[h]]
    run(['ssh',h,'\n'.join(workers)])
def main():
    cuts=json.loads((HERE.parents[1]/'look10/dlss/cuts.json').read_text())['cuts']
    jobs=list(zip(cuts,cuts[1:]+[6884]));priority=[5044,1940,5344,6610]
    early=[next((a,b) for a,b in jobs if a<=i<b) for i in priority]
    group={h:[] for h in HOSTS};group['5090dv22']=early.copy()
    for job in sorted((p for p in jobs if p not in early),key=lambda p:p[0]-p[1]):
        h=min(HOSTS,key=lambda key:sum(b-a for a,b in group[key])/len(HOSTS[key]))
        group[h].append(job)
    plan=dict(source_sha256='2437d131c80b51f471361cf07ab29965db4645e9510f16b1f741c3480c6ec0ef',true_cuts=cuts,frames=6884,hosts=group)
    (HERE/'plan.json').write_text(json.dumps(plan,indent=1))
    print(early,flush=True)
    with concurrent.futures.ThreadPoolExecutor(2) as pool:list(pool.map(setup,HOSTS))
if __name__=='__main__':main()
