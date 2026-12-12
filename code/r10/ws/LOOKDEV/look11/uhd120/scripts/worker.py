"""Render and encode one terminal shot interval on a checked, otherwise empty card."""
from pathlib import Path
import time,sys,os,fcntl,subprocess as sp,hashlib,json,contextlib,socket,shutil,tempfile
RUN=Path(__file__).resolve().parents[1]
CFG=Path('/data/r10render/look3/look6-4k60/config')
BLENDER='/data/r10render/blender-4.5.17-linux-x64/blender'
LOCK=CFG.parents[1]/'locks'
JOBS=RUN/'jobs'; BUILT=RUN/'built'
def save(p,data):
    temp=p.with_suffix('.tmp')
    temp.write_text(json.dumps(data,ensure_ascii=False));temp.replace(p)
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(2**20),b''):h.update(b)
    return h.hexdigest()
def gpu_info():
    out=sp.check_output(['nvidia-smi','--query-gpu=index,uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits'],timeout=14,text=True)
    active=sp.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid','--format=csv,noheader'],timeout=14,text=True)
    ret={}
    for s in out.splitlines():
        g,u,m,l=s.split(', '); g=int(g)
        if u not in active and m.isdigit() and l.isdigit() and int(m)<256 and int(l)<10: ret[g]=u
    return ret
def take(f):
    lock=f.open('a+')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:lock.close();return None
    return lock
def pin(g):
    return take(LOCK/f'gpu-{g}.lock')
def runjob(key,g):
    assert key in json.loads((RUN/'plan.json').read_text())['jobs']
    info=json.loads((RUN/'plan.json').read_text())['jobs'][key]
    job=JOBS/key;job.mkdir(parents=True,exist_ok=True)
    guard=take(job/'busy.lock')
    if guard is None or (BUILT/(key+'.json')).exists():return
    build=job/'spec.json';save(build,info)
    n=info['end']-info['start'];first=info['start']+info['run']['offset']
    tail=info['run']['tag']=='TAIL'
    start=time.time()
    gpu_uuid=''
    if not tail:
        slot=pin(g)
        if slot is None: return
        ready=gpu_info()
        if g not in ready:return
        time.sleep(1.1)
        if gpu_info().get(g)!=ready[g]:return
        gpu_uuid=ready[g]
    assert shutil.disk_usage(RUN).free>100*2**30
    env=dict(os.environ,TMPDIR='/data/r10render/tmp',OMP_NUM_THREADS='4',OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    device=dict(index=g,uuid=gpu_uuid,node=socket.gethostname(),started=start,job=key)
    state=job/'state.json'
    save(state,dict(device,stage='start'))
    # Intermediate 16-bit rasters only ever live in this job's private temp folder.
    with tempfile.TemporaryDirectory(prefix='raw-',dir=job) as work:
        raw=Path(work)/'frames'
        native=None
        if not tail:
            cmd=['bash',str(CFG/'on_gpu.sh'),str(g),'nice','-n','16',BLENDER,'-b',info['source']['remote'],'--disable-autoexec','-t','10','--python-exit-code','2','-P',str(RUN/'scripts/render.py'),'--',str(build),str(raw)]
            for i,factor in enumerate([1,.88,.76,.65]):
                save(state,dict(device,stage='render',factor=factor,pid=os.getpid()))
                logfile=job/('blender-%d.log'%i)
                with logfile.open('w') as log:
                    sp.run(cmd,check=True,stdout=log,stderr=sp.STDOUT,env=dict(env,FARM_SHADOW_MULT=str(factor)),timeout=7200)
                text=logfile.read_text(errors='replace')
                assert 'EXPOSURES_VALID' in text
                if 'shadow buffer full' not in text.lower():break
            else:raise RuntimeError('No valid shadow buffer')
            native=json.loads((raw.parent/'native.json').read_text())
            assert len(native['native'])==n
            slot.close()
        save(state,dict(device,stage='encode'))
        with (job/'encode.log').open('w') as log:
            sp.run(['bash',str(RUN/'scripts/encode.sh'),str(job),str(n),str(first),'WHITE' if tail else str(raw)],env=env,stdout=log,stderr=sp.STDOUT,check=True,timeout=1800)
        dest=BUILT/(key+'.mp4');(job/'movie.mp4').replace(dest)
        rec=dict(device,stage='done',ended=time.time(),duration_s=round(time.time()-start,2),native=native,frames=n,start=info['start'],end=info['end'],
                 sha256=sha(dest),bytes=dest.stat().st_size,spec_sha256=sha(build),plan_sha256=sha(RUN/'plan.json'))
        save(BUILT/(key+'.json'),rec)
        save(state,dict(device,stage='done'))
if __name__=='__main__':
    BUILT.mkdir(parents=True,exist_ok=True)
    try:runjob(sys.argv[1],int(sys.argv[2]))
    except Exception as e:
        import traceback
        key=sys.argv[1]
        save(JOBS/key/'failure.json',dict(job=key,error=str(e),at=time.time(),trace=traceback.format_exc()))
        raise
