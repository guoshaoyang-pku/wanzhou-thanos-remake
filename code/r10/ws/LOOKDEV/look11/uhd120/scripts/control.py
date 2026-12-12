"""Mac controller. Poll only project-owned jobs, never seize an occupied card."""
import concurrent.futures as cf,subprocess as sp,sys,json,time,os,hashlib,fcntl
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
RUN=ROOT/'runs'
p=json.loads((ROOT/'plan.json').read_text())
lock=(RUN/'control.lock').open('a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
J=p['jobs']
def priority(k):
    r=J[k]
    order=next((i for i,(a,b) in enumerate(p['preview']) if a<=r['start']<b),9)
    if r['run']['tag']=='A2':return (0,0,0,k)
    # Interleave the slow father shots with close-ups and action in the first batches.
    t=r['start'];start={'SEG6':11920,'SEG5':9968,'SEG4':7532,'SEG3':5536,'A1':0,'A3':616,'A4':916,'SEG1':1328,'CLASH':1948,'SEG2':2920,'SHIELD':3960,'TAIL':13528}[r['run']['tag']]
    return (order,0 if r['run']['tag']=='SEG6' and t-start<170 else 1,(t-start)/max(1,13528-start),k)
def ssh(h,q=''):
    cmd='cd /data/r10render/look11/uhd120/v1 && python3 -B scripts/gate.py '+q
    return json.loads(sp.check_output(['ssh','-oBatchMode=yes','-oConnectTimeout=7','-oServerAliveInterval=10',h,cmd],timeout=50,text=True))
def do(req):
    h,do=req
    try:return h,ssh(h,do)
    except Exception as e: print('NETWORK',h,str(e)[:90],flush=True);return h,None
def save(path,x):
    t=path.with_suffix('.new');t.write_text(json.dumps(x));t.replace(path)
def out(*x):
    print(time.strftime('%H:%M:%S'),*x,flush=True)
status={}
hosts=['5090dv'+str(i) for i in range(22,28)]
while True:
    config=json.loads((RUN/'settings.json').read_text())
    with cf.ThreadPoolExecutor(6) as pool:
        fresh=dict(pool.map(do,[(h,'') for h in hosts]))
    for h,info in fresh.items():
        if info is not None:status[h]=info
    if not all(fresh.values()):
        out('retry remote status');time.sleep(10);continue
    live={k:v for h in hosts for k,v in status[h]['live'].items()}
    done={k:h for h in hosts for k in status[h]['done']}
    failed={k:h for h in hosts for k in status[h]['failed'] if k not in done}
    assert set(done)<=set(J) and set(live)<=set(J)
    eligible=set(J)-set(done)-set(live)-set(failed)
    waiting=sorted((k for k in eligible if J[k]['run']['tag'] not in config['hold']),key=priority)
    snapshot=dict(time=time.time(),hosts=status,done=done,failed=failed,live=live,waiting=len(waiting),
                  rendered=sum(J[k]['end']-J[k]['start'] for k in done),in_progress_png=sum(v[2] for v in live.values()))
    save(RUN/'status.json',snapshot)
    with (RUN/'history.jsonl').open('a') as log:log.write(json.dumps({k:snapshot[k] for k in ('time','rendered','in_progress_png','waiting','failed')})+'\n')
    out('built',len(done),snapshot['rendered'],'live',len(live),'in progress',snapshot['in_progress_png'],'errors',list(failed)[:7],'pending',len(waiting))
    if len(done)==len(J):break
    if len(failed)<4 and not (RUN/'pause').exists():
        requests=[]
        for h in hosts:
            available=max(0,len(status[h]['free'])-config['reserve'].get(h,0))
            keys=waiting[:available];waiting=waiting[available:]
            if keys:requests.append((h,' '.join(keys)))
        if requests:
            with cf.ThreadPoolExecutor(6) as pool:
                for h,result in pool.map(do,requests):
                    if result:out('dispatched',h,result['accepted'])
    time.sleep(12 if waiting else 24)
