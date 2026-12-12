import json,hashlib,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]
def build():
    j=json.loads((HERE/'mapping/map.json').read_text())
    assert j['frames']==13768 and j['fps']==120 and j['master_sha256']=='bc58369e9eea70cded8e60087336069b96b84eab4f12d0392fc34fada99a8650'
    jobs={}
    preview=[(704,824),(3800,3912),(10616,10736),(10740,10860),(13144,13216)]
    t=0
    for run in j['runs']:
        tag=run['tag']; assert t==run['start']
        step={'SEG6':9,'SEG4':16,'TAIL':240}.get(tag,20)
        points=sorted({t,run['end']}|{p for pair in preview for p in pair if t<p<run['end']})
        for lo,hi in zip(points,points[1:]):
            count=(hi-lo+step-1)//step
            bounds=[lo+(hi-lo)*i//count for i in range(count+1)]
            for a,b in zip(bounds,bounds[1:]):
                assert t==a
                key=f'{a:05d}-{b:05d}-{tag}'
                jobs[key]=dict(key=key,start=a,end=b,run=run,source=j['scenes'].get(tag))
                t=b
    assert t==13768
    plan=dict(jobs=jobs,rate=120,preview=preview,master=j['master_sha256'],audio=j['audio_sha256'],mapping=hashlib.sha256((HERE/'mapping/map.json').read_bytes()).hexdigest())
    (HERE/'plan.json').write_text(json.dumps(plan,sort_keys=True,ensure_ascii=False))
    print(len(jobs),list(jobs)[:3])
if __name__=='__main__':build()
