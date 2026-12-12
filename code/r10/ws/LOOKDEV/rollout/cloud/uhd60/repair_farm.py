"""Schedule source-aware native cut corrections on the producer holding each original PNG sequence."""
import argparse,datetime,json,os,shlex,shutil,subprocess,sys,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from common_look6 import BASE,HERE,WORK,jobs,p
from overlay import OVER,RBASE,SWORD,basepart
from assemble import video
from full import reservations

FILES={'cut_guard.py':HERE/'cut_guard.py','overlay_worker.py':HERE/'overlay_worker.py','overlay_render.py':HERE/'overlay_render.py','overlay_encode.py':HERE/'overlay_encode.py'}
def atomic(path,data):
    dst=path.with_suffix('.writing');dst.write_text(json.dumps(data,indent=2));dst.replace(path)
def configure(cut_file,expected_guard):
    cfg=OVER/'config';cfg.mkdir(parents=True,exist_ok=True)
    baseline=json.loads((WORK/'config/recipe.json').read_text())
    assert p.digest(FILES['cut_guard.py'])==expected_guard
    spec=json.loads(cut_file.read_text())
    cuts={tag:set(int(t) for t in ticks) for tag,ticks in spec.items()}
    assert all(x%2==1 for ticks in cuts.values() for x in ticks)
    assert {1703,1909}<=cuts['SEG2']
    rows={};covered={tag:set() for tag in cuts}
    for row in jobs():
        tag=row['tag'];a,b=row['first'],row['last'];name=p.chunk_name(tag,a,b)
        mask={}
        for tick in range(a,b+1):
            at_cut=tick in cuts.get(tag,set())
            original=tag=='SEG2' and tick in SWORD
            if not(at_cut or original):continue
            if at_cut:covered[tag].add(tick)
            mask[str(tick)]={'lighting':'original' if original else 'look6','cut':at_cut}
        if mask:rows[name]=dict(tag=tag,first=a,last=b,ticks=mask,kind='sword' if tag=='SEG2' and a<=1979 and b>=1910 else 'cut')
    assert covered==cuts and sum(t['lighting']=='original' for r in rows.values() for t in r['ticks'].values())==70
    sig={n:p.digest(s) for n,s in FILES.items()}
    plan=dict(base=p.digest(WORK/'config/recipe.json'),scenes=baseline['scenes'],solar=baseline['files']['wanzhou_sun.py'],files=sig,
              sword={'native_range':[955,989],'source':'frozen performance scene; bypass signed sun module','expected_integers':35,'expected_halves':35},
              cut_ticks=spec,chunks=rows)
    out=cfg/'overrides.json'
    if out.exists():assert json.loads(out.read_text())==plan
    else:atomic(out,plan)
    for n,s in FILES.items():shutil.copy2(s,cfg/n)
    hashes={**sig,'overrides.json':p.digest(out)}
    (cfg/'checks.sha256').write_text(''.join(f'{v}  {k}\n' for k,v in hashes.items()))
    def upload(h):
        dst=RBASE+'/config';p.remote(h,'mkdir -p '+dst+' '+RBASE+'/attempts '+RBASE+'/results')
        args=['rsync','-a','-e',' '.join(p.SSH)];files=[str(cfg)+'/',h+':'+dst+'/'];p.call([*args,'-ni',*files]);p.call([*args,*files])
        output=p.remote(h,'cd '+dst+' && sha256sum -c checks.sha256')
        assert len(output.splitlines())==len(hashes) and all(l.endswith(': OK') for l in output.splitlines())
        return h,output.splitlines()
    with ThreadPoolExecutor(max_workers=6) as pool:staged=dict(pool.map(upload,p.HOSTS))
    atomic(OVER/'preflight.json',dict(sha256=p.digest(out),hosts=staged))
    print('SIGNED_OVERRIDES',p.digest(out),len(rows),sum(map(len,cuts.values())),'cuts',flush=True)
def query(h):
    code=r"""import json,pathlib,sys,re,subprocess,time
base=pathlib.Path(sys.argv[1]);root=pathlib.Path(sys.argv[2]);plan=json.load(open(root/'config/overrides.json'))
done={};active={};errors={}
for n,v in plan['chunks'].items():
 d=(base if v['kind']=='sword' else root)/'results'/n
 if (d/'override.json').exists() and (d/'chunk.mp4').exists():
  doc=json.load(open(d/'override.json'));done[n]=[doc['sha256'],doc['recipe']]
prefix=str(root/'config/overlay_worker.py')
for ln in subprocess.check_output(['ps','-eo','args='],text=True).splitlines():
 tokens=ln.split()
 if prefix in tokens and tokens[0].endswith(('python3','python3.10','python3.11','python3.12')):
  i=tokens.index(prefix);active[tokens[i+1]]=int(tokens[i+2])
for f in (root/'attempts').glob('*.rc'):
 try:rc=int(f.read_text())
 except ValueError:continue
 if rc not in (0,75) and f.stat().st_mtime>=(root/'config/overrides.json').stat().st_mtime:errors[f.stem]=rc
cache=base/'gpu-capacity.csv'
idle=[]
if cache.exists() and time.time()-cache.stat().st_mtime<35:
 for line in cache.read_text().splitlines():
  idx,util,mem=map(int,line.split(','))
  if util<10 and mem<256:idle.append(idx)
print(json.dumps(dict(done=done,active=active,errors=errors,idle=idle,sword=(base/'overrides/sword960/native.json').is_file())))"""
    return h,json.loads(p.remote(h,'python3 -c '+shlex.quote(code)+' '+shlex.join([BASE,RBASE]),timeout=25))
def launch(h,n,gpu):
    stamp=n+'-'+str(time.time_ns());d=RBASE+'/attempts/'+stamp;w=RBASE+'/config/overlay_worker.py'
    cmd=f'python3 {w} {n} {gpu} >{d}.log 2>&1; echo $? >{d}.rc'
    p.remote(h,'nohup setsid bash -c '+shlex.quote(cmd)+' </dev/null >/dev/null 2>&1 &',timeout=25)
    with (OVER/'assignments.jsonl').open('a') as log:print(json.dumps(dict(host=h,name=n,gpu=gpu,at=time.time())),file=log)
def harvest(h,n,r,sha,recipe):
    d=(BASE if r['kind']=='sword' else RBASE)+'/results/'+n
    dest=OVER/'chunks';dest.mkdir(exist_ok=True);parts=OVER/'receipts';parts.mkdir(exist_ok=True)
    tmp=dest/(n+'.partial.mp4');args=['rsync','-a','--partial-dir=.partial','-e',' '.join(p.SSH)]
    p.call([*args,h+':'+d+'/chunk.mp4',str(tmp)],timeout=180)
    if p.digest(tmp)!=sha:raise ValueError('Bad repair media '+n)
    video(tmp,r['last']-r['first']+1)
    raw=json.loads(p.remote(h,'cat '+d+'/override.json',timeout=35))
    assert raw['recipe']==recipe and raw['sha256']==sha and set(raw['changed_ticks'])==set(r['ticks'])
    assert set(map(int,raw['sources']))==set(range(r['first'],r['last']+1))
    for tick,src in raw['sources'].items():
        expected=r['ticks'].get(tick,{'lighting':'look6','cut':False})
        assert src['lighting']==expected['lighting'] and src['cut']==expected['cut'] and len(src['sha256'])==64
    primary=WORK/'chunks'/(n+'.mp4')
    if not primary.exists():
        # The four sword jobs are imported by the main supervisor using this producer's native/job receipts.
        tmp.unlink();return None
    if r['kind']=='sword':assert p.digest(primary)==sha
    tmp.replace(dest/(n+'.mp4'))
    atomic(parts/(n+'.json'),raw)
    return dict(host=h,remote=d,sha256=sha,base_sha256=p.digest(primary),changed_ticks=sorted(r['ticks']),evidence=str(parts/(n+'.json')))
def monitor():
    plan=json.loads((OVER/'config/overrides.json').read_text());recipe=p.digest(OVER/'config/overrides.json')
    assert json.loads((OVER/'preflight.json').read_text())['sha256']==recipe
    owners=json.loads((WORK/'sword-source.json').read_text());sword_host=owners['host']
    out=OVER/'index.json';done=json.loads(out.read_text()) if out.exists() else {};recent={};last=None
    while set(done)!=set(plan['chunks']):
        sources={}
        local=WORK/'jobs.jsonl'
        if local.exists():sources={d['file']:d['host'] for d in (json.loads(l) for l in local.read_text().splitlines())}
        with ThreadPoolExecutor(max_workers=6) as pool:
            fs={h:pool.submit(query,h) for h in p.HOSTS};states={}
            for h,f in fs.items():
                try:states[h]=f.result()[1]
                except (OSError,subprocess.SubprocessError):continue
        reserved=reservations(include_repairs=False)
        lane_file=WORK/'cut-priority.json'
        prior=json.loads(lane_file.read_text()) if lane_file.exists() else {}
        progress=WORK/'progress.json'
        renderers=json.loads(progress.read_text()).get('running',{}) if progress.exists() else {}
        lanes={}
        for h,st in states.items():
            pending=[n for n,v in plan['chunks'].items() if n not in done and n not in st['done'] and
                     (sword_host if v['kind']=='sword' else sources.get(n))==h and
                     (v['kind']!='sword' or st['sword']) and
                     (v['kind']!='sword' or any(x['cut'] for x in v['ticks'].values()) or len(v['ticks'])!=v['last']-v['first']+1)]
            if not pending:continue
            project=[int(g) for g in renderers.get(h,{})]
            candidates=[g for g in [*st['active'].values(),*st['idle'],*project] if g>=0 and g not in reserved.get(h,[])]
            if prior.get(h) in candidates:lanes[h]=prior[h]
            elif candidates:lanes[h]=candidates[0]
        if lanes!=prior:atomic(lane_file,lanes)
        for h,s in states.items():
            for n,(digest,rev) in s['done'].items():
                if n in done:continue
                assert rev==recipe
                r=plan['chunks'][n];proof=harvest(h,n,r,digest,recipe)
                if proof:
                    done[n]=proof;atomic(out,done);print('REPAIRED',n,h,flush=True)
            errors=s['errors']
            for n,r in plan['chunks'].items():
                if n in done or n in s['done'] or n in s['active'] or recent.get(n,0)+18>time.monotonic():continue
                target=sword_host if r['kind']=='sword' else sources.get(n)
                if target!=h or (r['kind']=='sword' and not s['sword']):continue
                if sum(k.startswith(n+'-') for k in errors)>=2:
                    raise RuntimeError(f'Cannot complete shot correction {h}:{n}. Inspect {RBASE}/attempts')
                cpu=(r['kind']=='sword' and not any(x['cut'] for x in r['ticks'].values()) and len(r['ticks'])==r['last']-r['first']+1)
                if cpu:
                    gpu=-1
                    if -1 in s['active'].values():continue
                else:
                    idle=[g for g in s['idle'] if g not in s['active'].values() and g not in reserved.get(h,[])]
                    if not idle:continue
                    gpu=lanes[h] if lanes.get(h) in idle else idle[0]
                launch(h,n,gpu);s['active'][n]=gpu;recent[n]=time.monotonic()
        state=(len(done),sum(len(s['active']) for s in states.values()))
        if state!=last:print('OVERLAY_PROGRESS',state,'/',len(plan['chunks']),flush=True);last=state
        if set(done)!=set(plan['chunks']):time.sleep(7)
    atomic(WORK/'cut-priority.json',{})
    atomic(OVER/'verified.json',dict(recipe=recipe,chunks=done,integer_original_lighting=35,half_original_lighting=35))
    print('ALL_OVERRIDES_VERIFIED',len(done),flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--cut-json',type=Path);ap.add_argument('--guard-sha');ap.add_argument('--resume',action='store_true');args=ap.parse_args()
    if not args.resume:configure(args.cut_json,args.guard_sha)
    monitor()
