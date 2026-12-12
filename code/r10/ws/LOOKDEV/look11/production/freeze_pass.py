"""Inventory completed work on a suspended pass, without dispatching Blender or any encoder."""
from pathlib import Path
import json
import shlex
import sys
import time
import pipeline as p

ident=sys.argv[1]
root=p.HERE/'passes'/ident
assert (root/'paused.json').is_file()
plan=p.read(root/'config/pass.json')
recipe=p.sha(root/'config/pass.json')
rd=p.CLUSTER+'/passes/'+ident
claims={f.stem:p.read(f)['host'] for f in (root/'placements').glob('*.json')}
notes=root/'retained'
notes.mkdir(exist_ok=True)
program="""import json,sys
from pathlib import Path
rd,name=sys.argv[1:];note=Path(rd)/'pieces'/name/'pass-verified.json'
if note.is_file():print('READY')
else:
 for f in Path('/proc').glob('[0-9]*/cmdline'):
  try:args=f.read_bytes().split(b'\\0')[:-1]
  except (FileNotFoundError,ProcessLookupError):continue
  if len(args)==5 and args[1].decode(errors='ignore')==rd+'/config/worker.py' and args[2]==b'render' and args[3].decode()==name:
   print('RUNNING');break
 else:print('NO_WORK')"""
def collect(item):
    name,host=item
    state='RUNNING'
    while state=='RUNNING':
        state=p.remote(host,shlex.join(['python3','-c',program,rd,name]),capture_output=True).stdout.strip()
        if state=='RUNNING':time.sleep(4)
    if state=='NO_WORK':return {}
    assert state=='READY',state
    out=notes/(name+'.json')
    p.sync(f'{host}:{rd}/pieces/{name}/pass-verified.json',out)
    rec=p.read(out);exposures=rec['frames'];j=plan['jobs'][name]
    assert rec['recipe']==recipe and set(map(int,exposures))==set(range(j['lo'],j['hi']+1))
    assert {x['render_host'] for x in exposures.values()}=={host}
    return exposures
images={}
for batch in p.run_parallel(claims.items(),collect,10):
    assert not(set(images)&set(batch));images.update(batch)
ranges=p.ranges(map(int,images))
p.write(root/'retained.json',dict(recipe=recipe,frames=images,available_60hz=ranges))
print('FROZEN_EXPOSURES',len(images),ranges,flush=True)
