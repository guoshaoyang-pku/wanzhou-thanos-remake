"""Read only the numerical trace, one review row per cut. A large change is a flag,
not a verdict; occluded and out-of-frame objects can also be animated."""
import json,math,sys
from pathlib import Path
folder=Path(__file__).parent
cuts=json.load(open(folder/'cuts.json'))['cuts']
rows={}
for f in (folder/'survey').glob('*.json'):
 for r in json.load(open(f)):
    assert r['tick'] not in rows
    rows[r['tick']]={**r,'tag':f.stem}
result=[]
for lo,hi in zip(cuts,cuts[1:]+[6884]):
 if lo not in rows:continue
 hi=min(hi,6764)
 # No velocity comparison to either neighbour across a camera change.
 comparisons=[];rotation=[]
 for k in range(lo+1,hi-1):
    a,b,c=[rows[k+i] for i in (-1,0,1)]
    for n,v in b['p'].items():
        if n not in a['p'] or n not in c['p']:continue
        dev=math.dist(v,[(x+y)*.5 for x,y in zip(a['p'][n],c['p'][n])])
        if dev>.10:comparisons.append((round(dev,4),k,n))
    for n,v in b['q'].items():
        if n not in a['q']:continue
        ang=math.degrees(2*math.acos(min(1,abs(sum(x*y for x,y in zip(a['q'][n],v))))))
        if ang>55:rotation.append((round(ang,2),k,n))
 worst=max(comparisons,default=None);spin=max(rotation,default=None)
 row=dict(tag=rows[lo]['tag'],start=lo,stop_before=hi,keys=list(rows[lo]['p']),position_outliers=comparisons,rotation_outliers=rotation)
 result.append(row)
 if worst or spin:print(row['tag'],lo,hi,'offset',len(comparisons),worst,'rotation',len(rotation),spin)
print('SCANNED',len(rows),len(result))
if len(rows)==6764:(folder/'shots.json').write_text(json.dumps(result,ensure_ascii=False,indent=1))

