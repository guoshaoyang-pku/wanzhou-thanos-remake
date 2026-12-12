"""Publish only SHA-verified current even-frame pieces and their remote native PNGs."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shlex
import time
from stage import p, WORK, RUN, RECEIPTS, NATIVE, STAGE

LOOK = p.CLOUD.parents[1]
timeline=WORK/'native-scene-timeline.json'
early=[('SEG2',1796999715.080266,'8026a32e273e04189d228c1fd0884eab1d84bc617cecc3487fb7b2b0d3326b45','SEG2-look5.blend'),
       ('SEG3',1796999986.0425138,'99eaaa4490904241d8969243134252c1419e933c0677a88f0d523f694542715b','SEG3-look5.blend')]
def scenes():
    known=json.loads(timeline.read_text()) if timeline.exists() else {}
    for n,v in RECEIPTS.items():known[v['sha256']]=dict(tag=n.split('-')[0],sha256=v['sha256'],source=str(NATIVE/n),since=0.0)
    for tag,t,sha,file in early:known[sha]=dict(tag=tag,sha256=sha,source=str(LOOK/'look5/scenes'/file),since=t)
    rev=WORK/'scene-revisions.json'
    for name,v in (json.loads(rev.read_text()) if rev.exists() else {}).items():
        sha=v['sha256']
        known[sha]=dict(tag=name.split('-')[0],sha256=sha,source=v['source'],since=v['timestamp'],changed_ranges=v.get('ranges',[]))
    write(timeline,known)
    return known
def write(path,obj):
    tmp=path.with_suffix('.new')
    tmp.write_text(json.dumps(obj,indent=2))
    tmp.replace(path)
def remote(host):
    code=r"""import pathlib,json
root=pathlib.Path('/data/r10render/look3/look4-4k')
done={}
for f in (root/'attempts').glob('*.rc'):
    if f.read_text().strip()!='0':continue
    n,stamp=f.stem.rsplit('-',1)
    d=root/'results'/n
    if not (d/'chunk.receipt').exists() or not (d/'chunk.sha256').exists(): continue
    tag,a,b=n.split('_')
    if tag!='TAIL' and not ((d/'native.ok').exists() and all((d/'frames'/f'f_{int(x):04d}.png').is_file() for x in (a,b))):continue
    prev=done.get(n)
    if not prev or int(stamp)>prev[0]:
        scene_sha=None;first_saved=None
        if tag!='TAIL':
            config=next(line for line in (d/'native.ok').read_text().splitlines() if line.startswith('NATIVE_UHD_CONFIG '))
            scene_sha=json.loads(config.split(' ',1)[1]).get('scene_sha256')
            first_saved=(d/'frames'/f'f_{int(a):04d}.png').stat().st_mtime
        done[n]=[int(stamp),(d/'chunk.sha256').read_text().strip(),scene_sha,first_saved]
print(json.dumps(done))"""
    return host,json.loads(p.remote(host,'python3 -c '+shlex.quote(code),timeout=20))
def collect(cache,accepted):
    sources=scenes()
    log=WORK/'jobs.jsonl'
    current={x['file']:x for x in (json.loads(l) for l in log.read_text().splitlines()) if (WORK/'chunks'/(x['file']+'.mp4')).exists()}
    with ThreadPoolExecutor(max_workers=6) as pool:
        fs={h:pool.submit(remote,h) for h in p.HOSTS}
        for h,f in fs.items():
            try: cache[h]=f.result()[1]
            except Exception:pass
    offsets={}; cursor=0
    for tag in p.ORDER:
        a,b=p.frame_range(tag);offsets[tag]=cursor-a;cursor+=b-a+1
    offsets['TAIL']=0
    rows=[]
    for n,j in current.items():
        attempt=cache.get(j['host'],{}).get(n)
        if not attempt or attempt[1]!=j['sha256']:continue
        path=WORK/'chunks'/(n+'.mp4')
        stat=path.stat()
        stamp=(stat.st_size,stat.st_mtime_ns)
        if n not in accepted or accepted[n][0]!=stamp:accepted[n]=(stamp,p.digest(path))
        if accepted[n][1]!=attempt[1]:continue
        tag=j['tag']; t=attempt[0]/1e9;native=None
        if tag!='TAIL':
            native=max((v for v in sources.values() if v['tag']==tag and v['since']<=t),key=lambda v:v['since'])
            if attempt[2]:
                assert attempt[2] in sources and sources[attempt[2]]['tag']==tag,(n,attempt[2])
                native=sources[attempt[2]]
            elif any(t < v['since'] <= attempt[3] for v in sources.values() if v['tag']==tag):
                raise RuntimeError(f'Scene transition during the first frame of {n}. Check the Blender launch timestamp.')
        rows.append(dict(tag=tag,first=j['first'],last=j['last'],timeline_first=j['first']+offsets[tag],timeline_last=j['last']+offsets[tag],host=j['host'],gpu_attempt_utc_epoch=t,
                         local_hevc=str(path),chunk_sha256=j['sha256'],local_png=None,
                         remote_png=None if tag=='TAIL' else f'{p.REMOTE}/look3/{RUN}/results/{n}/frames/f_%04d.png',
                         source_sha256=native['sha256'] if native else None,source_evidence=('worker_hash' if attempt[2] else 'signed_stage_unchanged_through_first_png') if native else None, source_local=native['source'] if native else None,
                         staged_current=STAGE+'/'+tag+'-look4.blend' if native else None,
                         source_catalog=(f'{STAGE.rsplit("/",2)[0]}/look4-4k-catalog/scenes/{tag}-{native["sha256"]}.blend') if native else None))
    rows.sort(key=lambda j:((p.ORDER+['TAIL']).index(j['tag']),j['first']))
    write(WORK/'native-frame-ledger.json',dict(checked_at=time.time(),frames=sum(j['last']-j['first']+1 for j in rows),
        fps=30,png_size=[3840,2160],rgb_bits=16,tail='60 native full-white 4K frames without disk PNGs',chunks=rows))
    return rows
if __name__=='__main__':
    import sys
    cache={};accepted={}
    while True:
        rows=collect(cache,accepted)
        print('LEDGER',len(rows),sum(j['last']-j['first']+1 for j in rows),flush=True)
        if '--watch' not in sys.argv or len(rows)==222:break
        time.sleep(8)
