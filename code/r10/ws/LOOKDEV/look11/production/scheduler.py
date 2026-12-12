"""Place each frozen exposure block on a currently free card and verify its encoder-side copy."""
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from pathlib import Path
import fcntl
import os
import shlex
import subprocess
import time


SLOTS = """import fcntl,subprocess
from pathlib import Path
rows=subprocess.check_output(['nvidia-smi','--query-gpu=index,utilization.gpu,memory.used','--format=csv,noheader,nounits'],text=True)
available=0
for line in rows.splitlines():
 i,u,m=map(int,line.split(','))
 if u>=10 or m>=256:continue
 with Path(f'/data/r10render/look3/locks/gpu-{i}.lock').open('a+') as f:
  try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:continue
  available+=1
print(available)"""


def produce(p,root):
    with (root/'coordinator.lock').open('a+') as coordinator:
        fcntl.flock(coordinator,fcntl.LOCK_EX)
        run(p,root)


def run(p,root):
    if (root/'paused.json').exists():
        raise RuntimeError(f'Frozen pass cannot be dispatched: {root.name}')
    cfg=root/'config'
    plan=p.read(cfg/'pass.json')
    digest=p.sha(cfg/'pass.json')
    rd=p.CLUSTER+'/passes/'+root.name
    nodes=plan['render_hosts']
    jobs=plan['jobs']
    ledger=root/'placements'
    ledger.mkdir(exist_ok=True)
    def disk_record(name):
        return root/'pieces'/name/'pass-verified.json'
    pending={key for key in jobs if not disk_record(key).is_file()}
    if pending:p.install(cfg,rd+'/config',nodes)

    def attempt(name,host,pinned):
        claim=ledger/(name+'.json')
        if not claim.exists():
            temp=claim.with_suffix('.tmp');p.write(temp,dict(host=host,recipe=digest));temp.replace(claim)
        assert p.read(claim)==dict(host=host,recipe=digest)
        cmd=shlex.join(['python3',rd+'/config/worker.py','render',name,host])
        try:
            p.remote(host,cmd,timeout=10800)
        except subprocess.CalledProcessError as exc:
            if exc.returncode!=75:raise
            # This status is emitted only before a native render starts. A
            # lost response stays pinned to the original host on recovery.
            if not pinned:claim.unlink()
            return False
        job=jobs[name]
        local=disk_record(name);local.parent.mkdir(parents=True,exist_ok=True)
        source=f'{rd}/pieces/{name}'
        temp=local.with_suffix('.pending')
        p.sync(f'{host}:{source}/pass-verified.json',temp)
        proof=p.read(temp);frames=proof['frames']
        assert proof['recipe']==digest and {int(t) for t in frames}==set(range(job['lo'],job['hi']+1))
        assert all(v['render_host']==host for v in frames.values())
        check=shlex.join(['printf','%s\n',*[v['sha256']+'  '+v['path'] for v in frames.values()]])+' | sha256sum --check --quiet'
        home=job['home']
        def received():
            return p.remote(home,'if '+check+' >/dev/null 2>&1; then echo ok; fi',
                            capture_output=True,timeout=180).stdout.strip()=='ok'
        if not received():
            assert host!=home,('Native source digest mismatch',name)
            for retry in range(3):
                try:
                    p.forward(home,host,source,proof)
                    if received():break
                except subprocess.CalledProcessError:
                    if retry==2:raise
                    time.sleep(3)
            else:raise RuntimeError(('Encoder copy digest mismatch',home,name))
        temp.replace(local)
        print('PIXELS_OK',name,host,home,len(frames),flush=True)
        return True

    def slots(host):
        return host,int(p.remote(host,shlex.join(['python3','-c',SLOTS]),capture_output=True,timeout=30).stdout)
    held=set()
    if plan.get('canary') and len(pending)==len(jobs) and len(pending)>1:
        warmup=min(pending,key=lambda n:(jobs[n]['hi']-jobs[n]['lo'],jobs[n]['lo']))
        held=pending-{warmup}
        pending={warmup}
        print('CANARY',warmup,flush=True)
    running={}
    # Resume unknown SSH outcomes only at their durable claimed host. Fresh
    # blocks choose free cards with a preference for their encoding node.
    with ThreadPoolExecutor(max_workers=8*len(nodes)+16) as pool:
        while pending or running:
            if (root/'paused.json').exists():
                print('PAUSED_NATIVE_PASS',root.name,flush=True)
                return
            if pending:
                available=dict(p.run_parallel(nodes,slots))
                def pick(n,host):
                    claim=ledger/(n+'.json')
                    return not claim.is_file() or p.read(claim)['host']==host
                for host,nfree in sorted(available.items(),key=lambda pair:-pair[1]):
                    for _ in range(nfree):
                        candidates=[n for n in pending if pick(n,host)]
                        if not candidates:break
                        name=min(candidates,key=lambda n:(not (ledger/(n+'.json')).exists(),jobs[n]['home']!=host,n))
                        pinned=(ledger/(name+'.json')).exists()
                        pending.remove(name)
                        running[pool.submit(attempt,name,host,pinned)]=name
            if running:
                ready,_=wait(running,timeout=3,return_when=FIRST_COMPLETED)
                for future in ready:
                    name=running.pop(future)
                    if not future.result():
                        pending.add(name)
                    elif held:
                        pending.update(held);held.clear()
                        print('CANARY_VERIFIED',name,flush=True)
            elif pending:
                time.sleep(3)
    total=0
    for name,job in jobs.items():
        proof=p.read(disk_record(name));frames=proof['frames']
        assert proof['recipe']==digest and set(map(int,frames))==set(range(job['lo'],job['hi']+1))
        assert {v['render_host'] for v in frames.values()}=={p.read(ledger/(name+'.json'))['host']}
        total+=len(frames)
    assert total==plan['end']-plan['start']+1
    p.write(root/'verified.json',dict(ident=root.name,recipe=digest,ticks=total,verified_home_pngs=total))
    print('PASS_READY',root.name,total,flush=True)
