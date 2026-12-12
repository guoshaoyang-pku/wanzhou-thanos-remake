"""Capture only completed canonical receipts, verify the archived PNGs, repair missing copies, then sign."""
from pathlib import Path
import argparse
import os
import shlex
import subprocess
import sys
import time
import pipeline as p

ident,name=sys.argv[1:]
root=p.HERE/'passes'/ident
rd=p.CLUSTER+'/passes/'+ident
plan=p.read(root/'config/pass.json')
amend=p.read(root/'relocation.json')
recipe=p.sha(root/'config/pass.json')
assert recipe==amend['recipe']

def collect(item):
    key,job=item
    placement=amend['jobs'].get(key)
    host=placement['actual'] if placement else job['host']
    local=root/'pieces'/key;local.mkdir(parents=True,exist_ok=True)
    source=f'{rd}/pieces/{key}';proof=source+'/pass-verified.json'
    while p.remote(host,shlex.join(['sh','-c','if test -s "$1"; then echo done; fi','probe',proof]),capture_output=True).stdout.strip()!='done':
        time.sleep(3)
    receipt=local/f'receive-{os.getpid()}.json'
    p.sync(f'{host}:{proof}',receipt)
    r=p.read(receipt)
    assert r['recipe']==recipe and {int(t) for t in r['frames']}==set(range(job['lo'],job['hi']+1))
    assert all(v['render_host']==host for v in r['frames'].values())
    home=job['home']
    pairs=[v['sha256']+'  '+v['path'] for v in r['frames'].values()]
    checksum=shlex.join(['printf','%s\n',*pairs])+' | sha256sum --check --quiet'
    def valid():
        return p.remote(home,'if '+checksum+' >/dev/null 2>&1; then echo valid; fi',capture_output=True,timeout=180).stdout.strip()=='valid'
    if not valid():
        assert home!=host,('Native source digest mismatch',key,host)
        # These node-local pixel copies can have been left incomplete by a terminated
        # pre-relocation transfer. The signed render result is the sole donor.
        for attempt in range(3):
            try:
                p.forward(home,host,source,r)
                if valid():break
            except subprocess.CalledProcessError:
                if attempt==2:raise
                time.sleep(2)
        else:raise RuntimeError(('Frame transfer digest mismatch',key))
    receipt.replace(local/'pass-verified.json')
    print('PIXELS_OK',key,host,home,len(r['frames']),flush=True)
    return len(r['frames'])

total=sum(p.run_parallel(sorted(plan['jobs'].items()),collect,16))
assert total==plan['end']-plan['start']+1
p.write(root/'verified.json',dict(ident=ident,recipe=recipe,ticks=total,verified_home_pngs=total,placement_amendment=p.sha(root/'relocation.json')))
print('PASS_READY',ident,total,flush=True)
p.assemble(argparse.Namespace(action='preview',passes=[ident],name=name))
