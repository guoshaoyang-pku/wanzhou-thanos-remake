from common_look6 import *
from concurrent.futures import ThreadPoolExecutor
def node(args):
 h,tags=args
 remote='/data/r10render/look3/look6-native-preflight/time'
 args=['rsync','-a','-e',' '.join(p.SSH)];paths=[str(HERE/'cut_map.py'),h+':'+remote+'/']
 p.call([*args,'-ni',*paths]);p.call([*args,*paths]);report={}
 for tag in tags:
  cmd=f'nice -n19 {p.REMOTE}/blender-4.5.17-linux-x64/blender -b {scenes[tag]["remote"]} --disable-autoexec -t 2 --python-exit-code 1 -P {remote}/cut_map.py'
  msg=p.remote(h,cmd,timeout=180)
  r=json.loads(next(l.split(' ',1)[1] for l in msg.splitlines() if l.startswith('CUT_MAP ')));report[tag]=r
 return report
scenes=frozen_scenes()
reports={}
with ThreadPoolExecutor(max_workers=6) as e:
 for v in e.map(node,[(h,p.ORDER[i::6]) for i,h in enumerate(p.HOSTS)]):reports.update(v)
out=p.CLOUD/'out/look6-native-preflight/cuts.json';out.write_text(json.dumps(reports,indent=2,ensure_ascii=False))
for t,r in reports.items():
 print(t,r['start'],r['end'],[x[0] for x in r['markers']])
