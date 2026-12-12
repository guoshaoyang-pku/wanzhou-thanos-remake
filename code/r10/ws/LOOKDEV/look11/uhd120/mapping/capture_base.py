"""Collect 60 Hz source-time, camera and shadow scales from existing native.json files, without rendering."""
import json,hashlib,subprocess,shlex,sys
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent
OLD=HERE.parents[2]/'rollout/cloud/out/look6-4k60'
def read(p):return json.loads(p.read_text())
def gather():
    native=read(OLD/'native-exposures.json'); orders=defaultdict(set)
    for key,r in native.items():
        if key.startswith('TAIL_'):continue
        orders[r['host']].add(r['remote']+'/native.json')
        if 'final_override' in r:
            fin=r['final_override'];d=read(OLD/'shot-overrides/receipts'/(key+'.json'))
            for v in d['sources'].values():
                parent=Path(v['src']).parents[1]
                if '/overrides/' in str(parent):orders[fin['host']].add(str(parent/'native.json'))
    def fetch(t):
        h,paths=t
        snippet="""import json,sys,hashlib
from pathlib import Path
result={}
for n in json.load(sys.stdin):
 p=Path(n)
 if not p.is_file():continue
 r=json.loads(p.read_text());result[n]={k:r[k] for k in ('tag','first','last','source_sha256','native','shadow_factor') if k in r}
 result[n]['receipt_sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
print(json.dumps(result,separators=(',',':')))"""
        p=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=8',h,shlex.join(['python3','-c',snippet])],check=True,text=True,capture_output=True,input=json.dumps(sorted(paths)))
        return json.loads(p.stdout)
    result={}
    with ThreadPoolExecutor(6) as pool:
        for group in pool.map(fetch,orders.items()):
            for path,rec in group.items():
                if path in result:assert result[path]==rec
                result[path]=rec
    sword=OLD/'overrides/sword960/native.json';s=read(sword);q='/data/r10render/look3/look6-4k60/overrides/sword960/native.json'
    if q not in result:result[q]={**{k:s[k] for k in ('tag','first','last','source_sha256','native')},'receipt_sha256':hashlib.sha256(sword.read_bytes()).hexdigest()}
    (HERE/'native-base.json').write_text(json.dumps(result,separators=(',',':'),ensure_ascii=False))
    print('Verified existing read-only receipt paths',len(result))
if __name__=='__main__':gather()
