"""Publish exact historic and current scene versions beside their linked asset roots."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shlex
import time
from stage import WORK,STAGE,ROOT,p

catalog=ROOT+'/look4-4k-catalog/scenes'
local=WORK/'catalog-links'
local.mkdir(exist_ok=True)
def sync():
    scenes=json.loads((WORK/'native-scene-timeline.json').read_text())
    ready=WORK/'catalog-receipts.json'
    old=json.loads(ready.read_text()) if ready.exists() else {}
    pending=[v for sha,v in scenes.items() if sha not in old]
    if not pending:return
    files={}
    for v in pending:
        f=Path(v['source']);sha=v['sha256']
        assert p.digest(f)==sha,(f,sha)
        name=f'{v["tag"]}-{sha}.blend'
        path=local/name
        if not path.exists():os.link(f,path)
        files[name]=v
    code=r"""import os,sys,json,pathlib,shutil
dest,stage=sys.argv[1:3]
dest=pathlib.Path(dest);dest.mkdir(parents=True,exist_ok=True)
for n,tag in json.loads(sys.argv[3]).items():
    path=dest/n
    if path.exists():continue
    shutil.copyfile(pathlib.Path(stage)/(tag+'-look4.blend'),path)
"""
    def upload(h):
        p.remote(h,'python3 -c '+shlex.quote(code)+' '+shlex.join([catalog,STAGE,json.dumps({n:v['tag'] for n,v in files.items()})]),timeout=160)
        args=['rsync','-ac','--no-whole-file','--partial-dir=.partial','--files-from=-','-e',' '.join(p.SSH)]
        paths=[str(local)+'/',f'{h}:{catalog}/']; manifest=''.join(n+'\n' for n in files)
        p.call([*args,'-ni',*paths],input=manifest,timeout=250)
        p.call([*args,*paths],input=manifest,timeout=1000)
        checks=''.join(f'{v["sha256"]}  {catalog}/{n}\n' for n,v in files.items())
        assert p.remote(h,'printf %s '+shlex.quote(checks)+' | sha256sum -c',timeout=180).count(': OK')==len(files)
        print('CATALOG',h,len(files),flush=True)
    with ThreadPoolExecutor(max_workers=len(p.HOSTS)) as pool:list(pool.map(upload,p.HOSTS))
    for n,v in files.items():old[v['sha256']]=dict(path=catalog+'/'+n,hosts=p.HOSTS,verified=time.time())
    tmp=ready.with_suffix('.new');tmp.write_text(json.dumps(old,indent=2));tmp.replace(ready)
if __name__=='__main__':
    import sys
    while True:
        sync()
        if '--watch' not in sys.argv or (WORK/'delivery.json').exists():break
        time.sleep(9)
