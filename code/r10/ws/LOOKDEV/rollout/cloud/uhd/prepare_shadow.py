"""Build the tested quality override on a farm CPU before staging across the pool."""
import sys
import json
from pathlib import Path
from stage import p,ROOT,RUN,STAGE,WORK,RECEIPTS
h,tag,scale,start,end=sys.argv[1:]
start,end=int(start),int(end)
assert h in p.HOSTS and tag in p.ORDER
assert .5<=float(scale)<=1
src=Path(__file__).resolve().with_name('shadow_scene.py')
dest=f'{p.REMOTE}/look3/{RUN}/shadow-source'
suffix=f'{tag}-look5-UHD-{start}-{end}.blend'
scene=f'{ROOT}/look5/scenes/{suffix}'
p.remote(h,'mkdir -p '+dest)
args=['rsync','-a','-e',' '.join(p.SSH)]
p.call([*args,'-ni',str(src),f'{h}:{dest}/'],timeout=50)
p.call([*args,str(src),f'{h}:{dest}/'],timeout=60)
key=tag+'-look4.blend'
r=WORK/'scene-revisions.json'
active=json.loads(r.read_text()) if r.exists() else {}
assert p.remote(h,'sha256sum '+STAGE+'/'+key).split()[0]==active.get(key,RECEIPTS[key])['sha256']
log=p.remote(h,f'WANZHOU_SHADOW_WINDOW={start}-{end} WANZHOU_SHADOW_SCALE={scale} WANZHOU_REVIEW_SCENE={scene} nice -n18 {p.REMOTE}/blender-4.5.17-linux-x64/blender -b {STAGE}/{tag}-look4.blend --disable-autoexec -t 3 --python-exit-code 1 --python {dest}/shadow_scene.py',timeout=180)
assert 'SHADOW_SCENE ' in log
sha=p.remote(h,'sha256sum '+scene).split()[0]
local=p.CLOUD.parents[1]/'look5/scenes'/suffix
p.call([*args,'-ni',f'{h}:{scene}',str(local)],timeout=60)
p.call([*args,f'{h}:{scene}',str(local)],timeout=250)
assert p.digest(local)==sha
print('READY',local,sha)

from revise_scene import promote
promote(tag,local,sha,True,False,[[start,end]])
