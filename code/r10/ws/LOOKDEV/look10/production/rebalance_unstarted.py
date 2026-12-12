"""Move only queued blocks after freezing this pass briefly to inspect the per-worker native directories."""
from pathlib import Path
import json
import shlex
import subprocess
import sys
import pipeline as p

ident=sys.argv[1]
parent=int(sys.argv[2])
destination=sys.argv[3] if len(sys.argv)>3 else '5090dv22'
cap=int(sys.argv[4]) if len(sys.argv)>4 else 8
assert destination in ('5090dv22','5090dv23')
plan=p.read(p.HERE/'passes'/ident/'config/pass.json')
cmd=subprocess.check_output(['ps','-p',str(parent),'-o','command='],text=True)
assert 'pipeline.py render '+plan['tag']+' '+str(plan['start'])+' '+str(plan['end'])+' ' in cmd
target=f'{p.CLUSTER}/passes/{ident}'
hosts={j['host'] for j in plan['jobs'].values()}
remote_probe="""import os,signal,sys,json
from pathlib import Path
target,action,choices=sys.argv[1:]; names=set(choices.split(','));result={}
for p in Path('/proc').glob('[0-9]*/cmdline'):
 try:
  args=p.read_bytes().split(b'\\0')[:-1]
  if len(args)!=4 or args[1].decode()!=target+'/config/worker.py' or args[2]!=b'render':continue
  pid=int(p.parent.name);name=args[3].decode();dest=Path(target)/'pieces'/name
  if names!={''} and name not in names:continue
  if action=='STOP':os.kill(pid,signal.SIGSTOP)
  if action=='CONT':os.kill(pid,signal.SIGCONT)
  if action=='END':
   os.kill(pid,signal.SIGTERM);os.kill(pid,signal.SIGCONT)
  result[name]=[pid,any(x.is_dir() for x in dest.glob('*')) or (dest/'pass-verified.json').exists()]
 except (FileNotFoundError,ProcessLookupError):pass
print(json.dumps(result))
"""
def invoke(host,action,names=()):
    return json.loads(p.remote(host,shlex.join(['python3','-c',remote_probe,target,action,','.join(names)]),capture_output=True).stdout)
assert not (p.HERE/'passes'/ident/'relocation.json').exists()
p.run_parallel(hosts,lambda host:invoke(host,'STOP'))
chosen={}
try:
    state={h:invoke(h,'STATE') for h in hosts}
    waiting=sorted((name for node in ('5090dv26','5090dv24','5090dv25','5090dv27') for name,data in state.get(node,{}).items() if not data[1]),
                   key=lambda n:plan['jobs'][n]['host']!='5090dv26')
    for name in waiting[:cap]:chosen[name]=dict(previous=plan['jobs'][name]['host'],actual=destination)
    note=dict(pass_id=ident,recipe=p.sha(p.HERE/'passes'/ident/'config/pass.json'),jobs=chosen,reason='assigned cards released by the DLSS pass; original workers checked before native rendering')
    p.write(p.HERE/'passes'/ident/'relocation.json',note)
    for host in hosts:
        names=[n for n,conf in chosen.items() if conf['previous']==host]
        if names:invoke(host,'END',names)
finally:
    p.run_parallel(hosts,lambda host:invoke(host,'CONT'))
print('RELOCATED_UNSTARTED',len(chosen),chosen,flush=True)
