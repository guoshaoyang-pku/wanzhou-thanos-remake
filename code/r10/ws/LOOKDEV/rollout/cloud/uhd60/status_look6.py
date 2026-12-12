"""Report render and compressed delivery progress from the six native Look6 producers."""
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from common_look6 import BASE, RUN, WORK, jobs, p
from supervise import snapshot

def collect():
    rows=jobs()
    names={p.chunk_name(r['tag'],r['first'],r['last']):r for r in rows}
    with ThreadPoolExecutor(max_workers=6) as pool:
        requests={h:pool.submit(snapshot,h,RUN) for h in p.HOSTS}
        online={}
        for h,f in requests.items():
            try:online[h]=f.result()
            except Exception as exc: print('Node unavailable',h,type(exc).__name__,flush=True)
    raw={}
    compressed=set()
    for node in online.values():
        for name,count in node['sizes'].items():
            if name in names and names[name]['tag']!='TAIL':
                raw[name]=max(count,raw.get(name,0))
        compressed.update(node['complete'].keys()&names.keys())
    local={f.stem for f in (WORK/'chunks').glob('*.mp4')} & names.keys()
    def frames(chunks):
        return sum(names[n]['last']-names[n]['first']+1 for n in chunks)
    def running(n):
        return {gpu:name for gpu,name in n['active'].items()}
    return dict(observed=datetime.now().astimezone().isoformat(timespec='seconds'),raw_native=sum(raw.values()),all_native=6764,
                compressed_frames=frames(compressed),local_frames=frames(local),all_frames=6884,local_chunks=len(local),all_chunks=len(rows),
                running={h:running(n) for h,n in online.items()},
                failures={h:{job:value for job,value in n['failures'].items() if value not in (0,75)} for h,n in online.items()})
if __name__=='__main__':
    import sys,time
    while True:
        data=collect()
        out=WORK/'progress.json'
        tmp=out.with_suffix('.'+str(__import__('os').getpid())+'.tmp')
        tmp.write_text(json.dumps(data,indent=2))
        tmp.replace(out)
        print(json.dumps(data,ensure_ascii=False),flush=True)
        if '--watch' not in sys.argv or (WORK/'delivery.json').exists():break
        time.sleep(35)
