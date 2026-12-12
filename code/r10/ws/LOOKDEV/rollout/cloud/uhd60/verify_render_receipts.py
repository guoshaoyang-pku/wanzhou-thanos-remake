"""Verify the final accepted EEVEE logs and the shot-specific original lighting receipts on the render farm."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json,shlex,sys,time
from common_look6 import BASE,WORK,p
from overlay import OVER,RBASE
def verify():
    baseline=json.loads((WORK/'config/recipe.json').read_text())
    override=json.loads((OVER/'config/overrides.json').read_text())
    done=json.loads((OVER/'verified.json').read_text())['chunks']
    jobs={d['file']:d for d in (json.loads(l) for l in (WORK/'jobs.jsonl').read_text().splitlines())}
    assert len(jobs)==276
    def node(h):
        credited={n:r for n,r in jobs.items() if r['host']==h}
        corrected={n:r for n,r in done.items() if r['host']==h}
        script=r"""from pathlib import Path
import json,sys
base=Path(sys.argv[1]);repair=Path(sys.argv[2]);credited=json.loads(sys.argv[3]);corrected=json.loads(sys.argv[4])
def check(log):
 count=0;seen=False
 for line in log.open():
  count+='Shadow buffer full' in line
  if 'LOOK6_EXPOSURES_OK' in line:seen=True
 assert seen and count==0, str(log)
 return str(log)
plain={};shots={};sword={}
for n,r in credited.items():
 if n.startswith('TAIL_'):continue
 d=base/'results'/n
 assert (d/'chunk.sha256').read_text().strip()==r['sha256']
 if not (d/'native.ok').exists():
  assert n.startswith('SEG2_') and json.load((d/'override.json').open())['kind']=='sword';continue
 factor=(d/'native.ok').read_text().splitlines()[1]
 plain[n]={'factor':float(factor),'zero_overflow_log':check(d/f'render-{factor}.log')}
for n,r in corrected.items():
 d=repair/'results'/n
 if not d.exists():continue
 dirs=list((d/'cut').glob('*'))
 if (d/'look6').exists():dirs.append(d/'look6')
 for folder in dirs:
  if not folder.is_dir():continue
  data=json.load((folder/'verified.json').open())
  log=folder/('render-'+str(data['shadow_factor'])+'.log')
  assert data['zero_shadow_overflows']
  shots[n+'/'+folder.name]={'factor':data['shadow_factor'],'zero_overflow_log':check(log)}
 if n.startswith('SEG2_') and r['remote'].endswith('/results/'+n) and (base/'overrides/sword960/source.json').is_file():
  info=json.load((base/'overrides/sword960/source.json').open())
  if int(n.split('_')[1])<=1979 and int(n.split('_')[2])>=1910:
   for k,v in info['frames'].items():
    if int(n.split('_')[1])<=int(k)<=int(n.split('_')[2]):sword[k]=v['sha256']
print(json.dumps({'base':plain,'shot':shots,'sword':sword}))"""
        return h,json.loads(p.remote(h,'python3 -c '+shlex.quote(script)+' '+shlex.join([BASE,RBASE,json.dumps(credited),json.dumps(corrected)]),timeout=150))
    with ThreadPoolExecutor(max_workers=6) as ex:scans=dict(ex.map(node,p.HOSTS))
    base={n:v for d in scans.values() for n,v in d['base'].items()}
    cuts={n:v for d in scans.values() for n,v in d['shot'].items()}
    sword={n:v for d in scans.values() for n,v in d['sword'].items()}
    assert len(base)==271 and len(cuts)==37,len(cuts)
    donor=json.loads((WORK/'overrides/sword960/source.json').read_text())['frames']
    assert sorted(map(int,sword))==list(range(1910,1980)) and all(sword[k]==v['sha256'] for k,v in donor.items())
    data=dict(baseline_sha256=p.digest(WORK/'config/recipe.json'),override_sha256=p.digest(OVER/'config/overrides.json'),accepted_base_logs=len(base),
              accepted_cut_logs=len(cuts)-1,accepted_mixed_prefix_logs=1,original_lighting_native_frames=len(sword),shadow_buffer_warnings_in_accepted_logs=0,
              accepted_shadow_factors=Counter(v['factor'] for v in base.values()),original_source=baseline['scenes']['SEG2']['sha256'],producers=scans)
    dst=WORK/'final-render-audit.json';dst.write_text(json.dumps(data,indent=2));print('VERIFIED_RENDER_LOGS',len(base),len(cuts),len(sword),data['accepted_shadow_factors'],flush=True)
if __name__=='__main__':
    while '--watch' in sys.argv and (len(list((WORK/'chunks').glob('*.mp4')))<276 or not (OVER/'verified.json').exists()):time.sleep(20)
    verify()
