"""Collect the original and reassigned jobs into one verified pass without duplicated exposures."""
import argparse
import sys
from pathlib import Path
import shlex
import time
import pipeline as p

ident=sys.argv[1] if len(sys.argv)>1 else 'SEG5-5210-5369-74b1613dc94f15fc'
clip=sys.argv[2] if len(sys.argv)>2 else 'wrestling'
root=p.HERE/'passes'/ident
rd=p.CLUSTER+'/passes/'+ident
cfg=root/'config'
recipe=p.sha(cfg/'pass.json')
plan=p.read(cfg/'pass.json')
patch=p.read(root/'relocation.json')
assert patch['recipe']==recipe
hosts={v['actual'] for v in patch['jobs'].values()}
p.install(cfg,rd+'/config',hosts)
def prep(host):
    where=rd+'/relocation'
    p.remote(host,shlex.join(['mkdir','-p',where]))
    both=(root/'relocation.json',p.HERE/'relocation_worker.py')
    for f in both:p.sync(f,host+':'+where+'/')
    assert all(p.remote(host,shlex.join(['sha256sum',where+'/'+f.name]),capture_output=True).stdout.split()[0]==p.sha(f) for f in both)
p.run_parallel(hosts,prep)
def job(pair):
    name,placement=pair;host=placement['actual'];j=plan['jobs'][name]
    p.remote(host,shlex.join(['python3',rd+'/relocation/relocation_worker.py',name]),timeout=10800)
    folder=root/'pieces'/name;folder.mkdir(parents=True,exist_ok=True)
    pending=folder/'receipt.pending.json'
    source=f'{rd}/pieces/{name}'
    p.sync(host+':'+source+'/pass-verified.json',pending)
    rec=p.read(pending)
    assert rec['recipe']==recipe and all(e['render_host']==host for e in rec['frames'].values())
    if j['home']!=host:p.forward(j['home'],host,source,rec)
    pending.replace(folder/'pass-verified.json')
    print('HARVEST_AMENDED',host,name,flush=True)
p.run_parallel(patch['jobs'].items(),job,limit=8)
while not all((root/'pieces'/name/'pass-verified.json').is_file() for name in plan['jobs']):
    time.sleep(3)
for name,j in plan['jobs'].items():
    note=p.read(root/'pieces'/name/'pass-verified.json')
    expected=patch['jobs'][name]['actual'] if name in patch['jobs'] else j['host']
    assert note['recipe']==recipe and {int(t) for t in note['frames']}==set(range(j['lo'],j['hi']+1))
    assert all(e['render_host']==expected for e in note['frames'].values())
p.write(root/'verified.json',dict(ident=ident,recipe=recipe,ticks=plan['end']-plan['start']+1,placement_amendment=p.sha(root/'relocation.json')))
print('PASS_READY',ident,flush=True)
p.assemble(argparse.Namespace(action='preview',passes=[ident],name=clip))
