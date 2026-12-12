"""Read all farm nodes before allocating a chunk. SSH loss never invalidates a render."""
from concurrent.futures import ThreadPoolExecutor
import json
import subprocess
import shlex
import time
import produce as p


def snapshot(host, run):
    base = f'{p.REMOTE}/look3/{run}'
    script = r"""
import hashlib,json,pathlib,re,subprocess,time
base=pathlib.Path(BASEPATH)
sizes={}; complete={}; active={}; failures={}
for d in (base/'results').glob('*'):
    if not d.is_dir(): continue
    sizes[d.name]=sum(1 for f in (d/'frames').glob('f_*.png'))
    chunk=d/'chunk.mp4'
    if chunk.is_file():
        stamp=d/'chunk.sha256'
        if not stamp.exists() or stamp.stat().st_mtime < chunk.stat().st_mtime:
            stamp.write_text(hashlib.sha256(chunk.read_bytes()).hexdigest())
        complete[d.name]=stamp.read_text().strip()
for line in subprocess.check_output(['ps','-eo','args='],text=True).splitlines():
    m=re.match(r'^bash '+re.escape(str(base / 'config/render_job.sh'))+r' '+re.escape(RUNNAME)+r' (\d+) (\w+) (\d+) (\d+)\s*$',line.strip())
    if m: active[int(m[1])]='_'.join(m.groups()[1:])
for f in (base/'attempts').glob('*.rc'):
    try: failures[f.stem]=int(f.read_text().strip())
    except ValueError: continue
if RUNNAME in ('look4-4k','look6-4k60'):
    import os
    cache=base/'gpu-capacity.csv'
    if not cache.exists() or time.time()-cache.stat().st_mtime>5:
        cmd='timeout -k 2 24 nvidia-smi --query-gpu=index,utilization.gpu,memory.used --format=csv,noheader,nounits >gpu-capacity.tmp && mv gpu-capacity.tmp gpu-capacity.csv'
        subprocess.Popen(['flock','-n','gpu-capacity.lock','bash','-c',cmd],cwd=base,stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
    stats=cache.read_text().splitlines() if cache.exists() and time.time()-cache.stat().st_mtime<22 else []
else:
    stats=subprocess.check_output(['nvidia-smi','--query-gpu=index,utilization.gpu,memory.used','--format=csv,noheader,nounits'],text=True).splitlines()
idle=[g for g,u,m in [list(map(int,x.split(','))) for x in stats] if u<10 and m<256 and g not in active]
print(json.dumps(dict(active=active,complete=complete,sizes=sizes,idle=idle,failures=failures)))
""".replace('BASEPATH',repr(base)).replace('RUNNAME',repr(run))
    return json.loads(p.remote(host, 'python3 -c '+shlex.quote(script),timeout=28))


def harvest(host, run, work, entries, ranges):
    if not entries: return []
    incoming = work/'incoming'/host
    incoming.mkdir(parents=True, exist_ok=True)
    base=f'{p.REMOTE}/look3/{run}/results'
    names=''.join(name+'/chunk.mp4\n' for name in entries)
    p.call(['rsync','-a','--files-from=-','-e',' '.join(p.SSH),host+':'+base+'/',str(incoming)+'/'],input=names,timeout=180)
    found=[]
    for name, sha in entries.items():
        tag,first,last=ranges[name]
        src=incoming/name/'chunk.mp4'
        if p.digest(src)!=sha or p.frame_count(src)!=last-first+1:
            raise RuntimeError(f'Invalid incoming {host}:{name}')
        src.replace(work/'chunks'/(name+'.mp4'))
        found.append(dict(tag=tag, first=first, last=last, host=host, file=name, sha256=sha))
    return found


def launch(host,run,pairs):
    if not pairs:return
    config=f'{p.REMOTE}/look3/{run}/config'
    logs=f'{p.REMOTE}/look3/{run}/attempts'
    pieces=['set -e',f'mkdir -p {logs}']
    for gpu,(tag,first,last) in pairs:
        name=p.chunk_name(tag,first,last)
        ident=f'{name}-{time.time_ns()}'
        command=f'{config}/render_job.sh {run} {gpu} {tag} {first} {last} > {logs}/{ident}.log 2>&1; echo $? > {logs}/{ident}.rc'
        pieces.append(f'nohup setsid bash -c {shlex.quote(command)} </dev/null >/dev/null 2>&1 &')
    p.remote(host,'\n'.join(pieces),timeout=30)


def run_farm(run,work,size,joblist=None,excluded=None,allowed=None,priority=None,on_harvest=None,eligible=None):
    joblist=p.jobs(size,run) if joblist is None else joblist
    ranges={p.chunk_name(*j): j for j in joblist}
    incoming={h:{} for h in p.HOSTS}
    last_progress=None; errors={}; first_seen={}
    assignments = work / 'assignments.jsonl'
    last_host = {}
    if assignments.exists():
        for line in assignments.read_text().splitlines():
            assignment = json.loads(line)
            last_host[assignment['chunk']] = assignment['host']
    (work/'chunks').mkdir(exist_ok=True)
    while True:
        completed={f.stem for f in (work/'chunks').glob('*.mp4') if f.stem in ranges}
        if completed==ranges.keys():return
        states={}
        with ThreadPoolExecutor(max_workers=len(p.HOSTS)) as ex:
            fs={ex.submit(snapshot,h,run):h for h in p.HOSTS}
            for f,h in fs.items():
                try: states[h]=f.result()
                except Exception as error: print('NODE_UNAVAILABLE',h,str(error)[:130],flush=True)
        previous_count=len(completed)
        ready=set(completed)
        for host,st in states.items():
            incoming[host]={}
            for name,sha in st['complete'].items():
                if name in ranges and name not in ready:
                    incoming[host][name]=sha;ready.add(name)
        with ThreadPoolExecutor(max_workers=len(p.HOSTS)) as ex:
            fs={ex.submit(harvest,h,run,work,incoming[h],ranges):h for h in states if incoming[h]}
            for f,h in fs.items():
                try:
                    for record in f.result():
                        with (work/'jobs.jsonl').open('a') as ledger: print(json.dumps(record),file=ledger)
                        completed.add(record['file'])
                except (OSError,subprocess.SubprocessError) as error:
                    print('FETCH_RETRY',h,str(error)[:240],flush=True)
        if on_harvest is not None and len(completed)!=previous_count:
            on_harvest()
        if completed==ranges.keys():return
        active={k for st in states.values() for k in st['active'].values()}
        if len(states)==len(p.HOSTS) or (run.startswith(('look4','look6')) and states):
            # Previously submitted chunks stay reserved while the assigned host is offline.
            # Jobs never submitted by this run can still use the rest of the pool.
            enabled = allowed() if allowed else None
            shadow_failed={attempt.rsplit('-',1)[0] for state in states.values() for attempt,rc in state['failures'].items()
                           if run in ('look4-4k','look6-4k60') and rc==2}
            waiting=[name for name in ranges if name not in ready | active
                     and (enabled is None or ranges[name][0] in enabled)
                     and (eligible is None or eligible(ranges[name]))
                     and name not in shadow_failed
                     and (name not in last_host or last_host[name] in states)
                     and first_seen.get(name,0)+20<time.monotonic()]
            if priority:
                waiting.sort(key=lambda name: priority(ranges[name]))
            for st in states.values():
                for attempt,rc in st['failures'].items():
                    if rc not in (0,75) and not (run in ('look4-4k','look6-4k60') and rc==2):
                        errors[attempt]=rc
            for name in waiting:
                bad=[k for k in errors if k.startswith(name+'-')]
                if len(bad)>=3:raise RuntimeError(f'{name} failed in three actual render attempts {bad}')
            # Prefer the node with the most already-captured frames for orphaned chunks.
            skip = excluded() if excluded else {}
            slots={h:[g for g in st['idle'] if g not in skip.get(h, [])] for h,st in states.items()}
            selected={h:[] for h in states}
            for name in waiting:
                candidates=[h for h in states if slots[h]]
                if not candidates: break
                host=max(candidates,key=lambda h:(states[h]['sizes'].get(name,0),len(slots[h])))
                gpu = slots[host].pop()
                selected[host].append((gpu, ranges[name]))
                first_seen[name] = time.monotonic()
                last_host[name] = host
                with assignments.open('a') as journal:
                    print(json.dumps({'chunk': name, 'host': host, 'gpu': gpu, 'time': time.time()}), file=journal)
            with ThreadPoolExecutor(max_workers=len(p.HOSTS)) as ex:
                fs={ex.submit(launch,h,run,pairs):h for h,pairs in selected.items() if pairs}
                for f,h in fs.items():
                    try:f.result()
                    except (OSError,subprocess.SubprocessError) as error: print('SUBMIT_ACK_UNKNOWN',h,str(error)[:200],flush=True)
        fraction=(len(completed),len(ready),len(active),len(states))
        if fraction!=last_progress:
            print(time.strftime('%H:%M:%S'),'PROGRESS (local,ready,active,online)',fraction,'of',len(ranges),flush=True)
            last_progress=fraction
        time.sleep(8 if len(states)==len(p.HOSTS) else 15)


if __name__=='__main__':
    import sys
    run=sys.argv[1]; size=int(sys.argv[2]) if len(sys.argv)>2 else 28
    work=p.CLOUD/'out'/run
    run_farm(run,work,size)
    p.assemble(run,work,size)
