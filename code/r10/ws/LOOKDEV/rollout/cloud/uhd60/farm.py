"""Produce native intervening exposures on the node holding the matching lossless images."""
import argparse,json,shlex,subprocess,time,os
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
from configure import CFG,HERE,PREV,REMOTE,WORK,p

def identify(row):
    a=row['source_sha256'] or 'white'
    return f"{row['tag']}_{row['first']}_{row['last']}-{row['chunk_sha256'][:12]}-{a[:12]}"

def read_jobs():
    rows=json.loads((PREV/'native-frame-ledger.json').read_text())['chunks']
    catalog=json.loads((PREV/'catalog-receipts.json').read_text())
    return {identify(r):r for r in rows if r['tag']=='TAIL' or r['source_sha256'] in catalog}

def state(h):
    return json.loads(p.remote(h,'python3 '+CFG+'/snapshot.py',timeout=22))

def submit(h,r,g):
    ident=identify(r);stamp=f'{ident}@{time.time_ns()}'
    cmd=f"bash {CFG}/worker.sh {g} {r['tag']} {r['first']} {r['last']} {r['chunk_sha256']} {r['source_sha256'] or 'white'}"
    action=f'{cmd} > {REMOTE}/attempts/{stamp}.log 2>&1; echo $? > {REMOTE}/attempts/{stamp}.rc'
    return p.remote(h,'nohup setsid bash -c '+shlex.quote(action)+' </dev/null >/dev/null 2>&1 &',timeout=18)

def fetch(h,ids,rows,results):
    if not ids:return []
    dst=WORK/'incoming'/h
    dst.mkdir(parents=True,exist_ok=True)
    args=['rsync','-a','--files-from=-','-e',' '.join(p.SSH),f'{h}:{REMOTE}/results/',str(dst)+'/']
    p.call(args,input=''.join(i+'/chunk.mp4\n' for i in ids),timeout=195)
    fetched=[]
    for i in ids:
        r=rows[i]
        f=dst/i/'chunk.mp4'
        if p.digest(f)!=results[i] or p.frame_count(f)!=2*(r['last']-r['first']+1):
            raise IOError(f'{i} transfer mismatch')
        f.replace(WORK/'chunks'/f'{i}.mp4')
        fetched.append(i)
    return fetched

def parallel(f,args):
    result={}
    with ThreadPoolExecutor(max_workers=10) as pool:
        tasks={pool.submit(f,*a):a[0] for a in args}
        for job in as_completed(tasks):
            h=tasks[job]
            try:result[h]=job.result()
            except Exception as e:print('RETRY',h,str(e)[:170],flush=True)
    return result

def main():
    (WORK/'chunks').mkdir(parents=True,exist_ok=True)
    for h in p.HOSTS:
        script=HERE/'snapshot.py'
        args=['rsync','-a','-e',' '.join(p.SSH)]
        dest=[str(script),f'{h}:{CFG}/']
        p.call([*args,'-ni',*dest],timeout=60)
        p.call([*args,*dest],timeout=60)
    pending={};last=None
    while True:
        rows=read_jobs()
        states=parallel(state,[(h,) for h in p.HOSTS])
        existing={f.stem for f in (WORK/'chunks').glob('*.mp4')}
        active=set()
        get=[]
        for h,s in states.items():
            active.update(s['active'].values())
            ids=[i for i in s['done'] if i in rows and i not in existing and rows[i]['host']==h]
            if ids:get.append((h,ids,rows,s['done']))
        for vals in parallel(fetch,get).values():existing.update(vals)
        if len(rows)==222 and set(rows)<=existing:break
        reserved=json.loads((PREV/'reserved.json').read_text())
        assigned=PREV/'reserved-for-60.json'
        assigned=json.loads(assigned.read_text()) if assigned.exists() else {}
        launch=[]
        ordered=sorted(rows.items(),key=lambda item:(0 if item[1]['tag']=='SEG2' and 850<=item[1]['first']<=954 else 1, item[1].get('timeline_first',0)))
        for h,s in states.items():
            slots=[g for g in s['idle'] if g not in reserved.get(h,[]) or g==assigned.get(h)]
            targets=[(i,r) for i,r in ordered if r['host']==h and i not in existing|active and i not in s['done'] and time.time()-pending.get(i,0)>25]
            for i,r in targets:
                if not slots:break
                errors=s['bad'].get(i,[])
                if errors:
                    if 79 in errors or len(errors)>=3:
                        continue
                g=slots.pop()
                launch.append((h,r,g))
                pending[i]=time.time()
                with (WORK/'submitted.jsonl').open('a') as out:print(json.dumps(dict(id=i,host=h,gpu=g,at=time.time())),file=out)
        parallel(submit,launch)
        info=(len(set(rows)&existing),len(rows),len(active),len(states),sum(2*(r['last']-r['first']+1) for i,r in rows.items() if i in existing))
        if info!=last: print(time.strftime('%H:%M:%S'),'60p chunks / released / active / nodes / frames',*info,flush=True);last=info
        time.sleep(9)
    print('ALL_NATIVE_PAIRS_READY',flush=True)
if __name__=='__main__':main()
