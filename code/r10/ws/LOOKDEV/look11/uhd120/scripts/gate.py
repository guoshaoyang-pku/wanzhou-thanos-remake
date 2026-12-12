from worker import *
import sys,json
def status():
    done={p.stem for p in BUILT.glob('*.json')}
    failed={};live={}
    for p in JOBS.iterdir():
        if p.name in done or not p.is_dir():continue
        hold=take(p/'busy.lock')
        if hold is None:
            info=p/'state.json'
            data=json.loads(info.read_text()) if info.exists() else {}
            live[p.name]=[data.get('stage','acquire'),data.get('index'),len(list(p.glob('raw-*/frames/*.png')))]
        else:
            if (p/'failure.json').exists():
                failed[p.name]=json.loads((p/'failure.json').read_text())['error'][:260]
            hold.close()
    free=[]
    for g in gpu_info():
        guard=pin(g)
        if guard:free.append(g);guard.close()
    return dict(done=sorted(done),failed=failed,live=live,free=free)
if __name__=='__main__':
    (RUN/'jobs').mkdir(exist_ok=True);BUILT.mkdir(exist_ok=True)
    s=status()
    if len(sys.argv)>1:
        pairs=[]
        for key in sys.argv[1:]:
            if key in s['live'] or key in s['done'] or key in s['failed']:continue
            if key.endswith('-TAIL'):g=-1
            elif s['free']:g=s['free'].pop(0)
            else:break
            with (RUN/'jobs'/(key+'.log')).open('a') as log:
                proc=sp.Popen([sys.executable,'-uB',str(RUN/'scripts/worker.py'),key,str(g)],start_new_session=True,cwd=RUN,stdin=sp.DEVNULL,stdout=log,stderr=sp.STDOUT,close_fds=True)
            pairs.append((key,g,proc.pid))
        s['accepted']=pairs
    print(json.dumps(s))
