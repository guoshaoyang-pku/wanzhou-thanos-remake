"""Promote a reviewed, hash-pinned scene on every node, then unlock its chunks."""
import argparse
import fcntl
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import time
from stage import p, RECEIPTS, RUN, STAGE, WORK
import supervise
import shlex


def archive_previous(tag, intervals):
    """The tag must already be paused. Preserve its old media for rollback."""
    def affected(name):
        parts=name.split('_')
        if len(parts)!=3 or parts[0]!=tag: return False
        a,b=map(int,parts[1:])
        return not intervals or any(a<=end and b>=start for start,end in intervals)
    while True:
        with ThreadPoolExecutor(max_workers=len(p.HOSTS)) as pool:
            states=dict(zip(p.HOSTS,pool.map(lambda h:supervise.snapshot(h,RUN),p.HOSTS)))
        if not any(affected(name) for s in states.values() for name in s['active'].values()):
            remote_done={n for s in states.values() for n in s['complete'] if affected(n)}
            if all((WORK/'chunks'/(n+'.mp4')).exists() for n in remote_done):
                break
        time.sleep(8)
    stamp=time.strftime('%Y%m%d-%H%M%S')+'-'+tag
    remote_base=f'{p.REMOTE}/look3/{RUN}'
    code="""import pathlib,sys
import json
root=pathlib.Path(sys.argv[1]); prefix=sys.argv[2]+'_'; dest=root/'versions'/sys.argv[3]
intervals=json.loads(sys.argv[4])
for sub in ('results','attempts'):
    for item in (root/sub).glob(prefix+'*'):
        name=item.name.split('-')[0]; _,lo,hi=name.split('_')
        if intervals and not any(int(lo)<=b and int(hi)>=a for a,b in intervals): continue
        (dest/sub).mkdir(parents=True,exist_ok=True)
        item.rename(dest/sub/item.name)
"""
    def archive_host(host):
        p.remote(host,'python3 -c '+shlex.quote(code)+' '+shlex.join([remote_base,tag,stamp,json.dumps(intervals)]))
    with ThreadPoolExecutor(max_workers=len(p.HOSTS)) as pool:
        list(pool.map(archive_host,p.HOSTS))
    dest=WORK/'versions'/stamp
    dest.mkdir(parents=True, exist_ok=False)
    for item in (WORK/'chunks').glob(tag+'_*.mp4'):
        if not affected(item.stem): continue
        item.replace(dest/item.name)
    return stamp


def promote(tag, source, sha, unlock, supersede, intervals):
    name = tag + '-look4.blend'
    if name not in RECEIPTS or p.digest(source) != sha:
        raise ValueError(f'Invalid revision {tag} {source}')
    allowed_path = WORK/'allowed.json'
    allowed = json.loads(allowed_path.read_text())
    if tag in allowed:
        raise RuntimeError(f'Remove {tag} from active production before revising')
    journal=WORK/'assignments.jsonl'
    assigned=journal.exists() and any(json.loads(l)['chunk'].split('_')[0]==tag for l in journal.read_text().splitlines())
    if assigned and not (supersede or intervals):
        raise RuntimeError(f'{tag} was already assigned. Use --supersede-all to rerender this scene in full.')
    previous=archive_previous(tag, intervals) if assigned else None
    dest = f'{STAGE}/{name}'
    temp = f'{STAGE}/.{tag}-{sha}.staged'
    record = WORK/'scene-revisions.json'
    revisions = json.loads(record.read_text()) if record.exists() else {}
    def upload(host):
        p.remote(host, f'if ! test -f {temp}; then cp --reflink=auto {dest} {temp}; fi')
        base=['rsync', '-ac', '--no-whole-file','--partial-dir=.rsync-partial','-e',' '.join(p.SSH)]
        args=[str(source),f'{host}:{temp}']
        p.call([*base,'-ni',*args],timeout=120)
        p.call([*base,*args],timeout=600)
        assert p.remote(host,'sha256sum '+temp).split()[0]==sha
    with ThreadPoolExecutor(max_workers=len(p.HOSTS)) as pool:
        list(pool.map(upload,p.HOSTS))
    def swap(host):
        p.remote(host,f'mv -f {temp} {dest}')
        assert p.remote(host,'sha256sum '+dest).split()[0]==sha
        return host
    with ThreadPoolExecutor(max_workers=len(p.HOSTS)) as pool:
        hosts=list(pool.map(swap,p.HOSTS))
    with (WORK/'publish.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        revisions=json.loads(record.read_text()) if record.exists() else {}
        parent_sha=revisions.get(name,RECEIPTS[name])['sha256']
        revisions[name]=dict(source=str(source.resolve()),sha256=sha,parent_sha256=parent_sha,hosts=hosts,timestamp=time.time(),supersedes=previous,ranges=intervals)
        with (WORK/'scene-history.jsonl').open('a') as history:
            print(json.dumps({'scene':name,**revisions[name]}),file=history)
        tmp=record.with_suffix('.pending')
        tmp.write_text(json.dumps(revisions,indent=2))
        tmp.replace(record)
        if unlock:
            current=json.loads(allowed_path.read_text())
            tmp=allowed_path.with_suffix('.pending')
            tmp.write_text(json.dumps(sorted(set(current+[tag]))))
            tmp.replace(allowed_path)
    print('PROMOTED',tag,sha,len(hosts), 'unlocked' if unlock else 'waiting')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('tag')
    parser.add_argument('scene',type=Path)
    parser.add_argument('sha256')
    parser.add_argument('--unlock',action='store_true')
    parser.add_argument('--supersede-all',action='store_true')
    parser.add_argument('--range',dest='intervals',type=int,nargs=2,action='append',default=[])
    args=parser.parse_args()
    promote(args.tag,args.scene,args.sha256,args.unlock,args.supersede_all,args.intervals)
