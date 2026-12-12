from common_look6 import *
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shlex,time
scenes=frozen_scenes()
out=p.CLOUD/'out/look6-native-preflight'
out.mkdir(exist_ok=True)
def check(h,tags):
    remote='/data/r10render/look3/look6-native-preflight/time'
    p.remote(h,'mkdir -p '+remote)
    src=HERE/'time_audit.py'
    cmd=['rsync','-a','-e',' '.join(p.SSH)]
    paths=[str(src),f'{h}:{remote}/'];p.call([*cmd,'-ni',*paths]);p.call([*cmd,*paths])
    for tag in tags:
        c=f'nice -n18 /data/r10render/blender-4.5.17-linux-x64/blender -b {scenes[tag]["remote"]} --disable-autoexec -t 2 --python-exit-code 1 --python {remote}/time_audit.py'
        msg=p.remote(h,c,timeout=250)
        data=json.loads(next(line.split(' ',1)[1] for line in msg.splitlines() if line.startswith('TIME_AUDIT ')))
        (out/f'{tag}-time.json').write_text(json.dumps(data,indent=2))
        print(tag,len(data),'samples',max(x['changed'] for x in data),'deltas',flush=True)
with ThreadPoolExecutor(max_workers=6) as ex:
    fs=[ex.submit(check,h,p.ORDER[i::len(p.HOSTS)]) for i,h in enumerate(p.HOSTS)]
    for f in fs:f.result()
