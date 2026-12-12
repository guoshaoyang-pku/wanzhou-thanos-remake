from pathlib import Path
import hashlib,json,shutil,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'look3'))
import produce as p
RUN='look6-4k60'
WORK=p.CLOUD/'out'/RUN
BASE=p.REMOTE+'/look3/'+RUN
PREV=p.CLOUD/'out/look4-4k'
PREVIEW={'SEG2':(904,940),'SEG5':(2504,2525),'SEG6':(2995,3014)}
def frozen_scenes():
    native=json.loads((PREV/'manifest.json').read_text())['scenes']
    latest=json.loads((PREV/'scene-revisions.json').read_text())
    catalog=json.loads((PREV/'catalog-receipts.json').read_text())
    rows={}
    for tag in p.ORDER:
        key=tag+'-look4.blend'
        sha=latest[key]['sha256'] if key in latest else native[key]
        assert set(catalog[sha]['hosts'])==set(p.HOSTS)
        rows[tag]=dict(sha256=sha,remote=catalog[sha]['path'],native_range=p.frame_range(tag))
    return rows
def jobs():
    all_rows={}
    offset=0
    for tag in p.ORDER:
        start,end=p.frame_range(tag)
        a,b=2*start,2*end+1
        step={'SEG6':12,'SEG4':24}.get(tag,32)
        cuts={a,b+1}
        # Give every preview exact packet boundaries so the first inspection clip can be stream-copied.
        if tag in PREVIEW:
            lo,hi=PREVIEW[tag];cuts.update((lo*2,2*hi+2))
        ranges=[]
        for lo,after in zip(sorted(cuts),sorted(cuts)[1:]):
            for i in range(lo,after,step):
                last=min(i+step-1,after-1)
                ranges.append(dict(tag=tag,first=i,last=last,timeline_first=offset+i-a,timeline_last=offset+last-a))
        all_rows[tag]=ranges;offset+=b-a+1
    assert offset==6764
    rows=[dict(tag='TAIL',first=6764,last=6883,timeline_first=6764,timeline_last=6883)]
    for tag in PREVIEW:
        lo,hi=PREVIEW[tag]
        rows.extend(r for r in all_rows[tag] if lo*2<=r['first']<=2*hi+1)
    prior={p.chunk_name(r['tag'],r['first'],r['last']) for r in rows}
    ordered='SEG6 SEG4 SEG3 SEG5 SHIELD CLASH SEG2 SEG1 A3 A4 A1 A2'.split()
    # Dispatch the slower father, combat, and direct-light scenes early without making the opening wait.
    for i in range(max(map(len,all_rows.values()))):
        for tag in ordered:
            group=all_rows[tag]
            if i>=len(group):continue
            row=(group[-1-i] if tag=='SEG6' else group[i])
            if p.chunk_name(tag,row['first'],row['last']) not in prior:rows.append(row)
    assert sorted(f for r in rows for f in range(r['timeline_first'],r['timeline_last']+1))==list(range(6884))
    return rows
