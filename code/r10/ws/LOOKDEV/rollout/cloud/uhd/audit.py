"""Audit native-render receipts on the participating nodes without transferring frame images."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import shlex
import sys
from stage import p, RUN, WORK

def remote_audit(host,final=False):
    script = r"""
import json, pathlib
root=pathlib.Path('/data/r10render/look3/look4-4k')
results={}
for task in (root/'results').glob('*'):
    if not task.is_dir():continue
    name=task.name
    record={'png_count':len(list((task/'frames').glob('f_*.png'))),'host':HOST}
    ok=task/'native.ok'
    if ok.exists():
        lines=ok.read_text().splitlines()
        config=next(x for x in lines if x.startswith('NATIVE_UHD_CONFIG '))
        rec=json.loads(config.split(' ',1)[1])
        assert (rec['resolution'],rec['samples'],rec['png_bits'],rec['pool_mib'])==([3840,2160],64,16,1024)
        record.update(rec)
        if ISFINAL:
            ranges=[];warnings=0
            for line in (task/'blender.log').open():
                if line.startswith('NATIVE_SHADOW_RANGE '):
                    _,a,b,k=line.split(); ranges.append([int(a),int(b),float(k)])
                if 'Shadow buffer full' in line: warnings+=1
            assert warnings==0
            record.update(shadow_ranges=ranges,shadow_overflow_warnings=warnings)
    if (task/'chunk.receipt').exists() and (task/'chunk.mp4').exists():
        record['media']=(task/'chunk.receipt').read_text().strip()
        record['bytes']=(task/'chunk.mp4').stat().st_size
    results[name]=record
print(json.dumps(results))
"""
    try:
        return host,json.loads(p.remote(host, 'python3 -c '+shlex.quote(script.replace('HOST',repr(host)).replace('ISFINAL',repr(final))),timeout=15))
    except Exception as exc:
        print('OFFLINE',host,str(exc)[:120],file=sys.stderr)
        return host,{}

def collect(final=False):
    with ThreadPoolExecutor(max_workers=len(p.HOSTS)) as pool:
        data = dict(pool.map(lambda h:remote_audit(h,final),p.HOSTS))
    entries=[json.loads(s) for s in (WORK/'jobs.jsonl').read_text().splitlines()] if (WORK/'jobs.jsonl').exists() else []
    last={j['file']:j for j in entries if (WORK/'chunks'/(j['file']+'.mp4')).exists()}
    # Prefer the credited host, then the largest partial result for a reassignment.
    names={name for d in data.values() for name in d}
    complete, rendered = 0,0
    rows={}
    for name in names:
        tag,a,b=name.split('_')
        d=[node[name] for node in data.values() if name in node]
        selected=next((r for r in d if name in last and r['host']==last[name]['host']),max(d,key=lambda r:r['png_count']))
        rows[name]=selected
        if tag!='TAIL': rendered+=max(x['png_count'] for x in d)
        if 'media' in selected:complete+=int(b)-int(a)+1
    print(f'{rendered}/3382 native PNG produced on farm, {complete}/3442 media frames verified on farm, {sum(j["last"]-j["first"]+1 for j in last.values())}/3442 HEVC frames local.')
    if final:
        assert len(last)==len(rows) and len(data)==len(p.HOSTS)
        for name,j in last.items():
            r=rows[name]
            assert r['host']==j['host'] and 'media' in r and r['bytes']==(WORK/'chunks'/(name+'.mp4')).stat().st_size
            if j['tag']!='TAIL':
                assert r['png_count']==j['last']-j['first']+1 and r['first']==j['first'] and r['last']==j['last']
        assert rendered==3382 and complete==3442
        (WORK/'native-frames.json').write_text(json.dumps(rows,indent=2))
if __name__=='__main__':
    collect('--final' in sys.argv)
