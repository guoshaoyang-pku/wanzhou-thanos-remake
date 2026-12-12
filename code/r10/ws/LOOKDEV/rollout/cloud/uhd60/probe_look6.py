from pathlib import Path
import json,shutil,sys,time
from configure import p,HERE,PREV
host=sys.argv[1];gpu=int(sys.argv[2]);tag='A3'
root='/data/r10render'
out=p.CLOUD/'out/look6-native-preflight'
out.mkdir(exist_ok=True)
receipts=json.loads((PREV/'catalog-receipts.json').read_text())
base=json.loads((PREV/'manifest.json').read_text())['scenes'][tag+'-look4.blend']
scene=receipts[base]['path']
manifest=dict(probe=True,width=320,height=180,samples=4,scenes={tag:{'sha256':base}})
(out/'recipe.json').write_text(json.dumps(manifest))
shutil.copyfile(HERE/'render_look6.py',out/'render_look6.py')
shutil.copyfile(PREV/'config/scale_compositor.py',out/'scale_compositor.py')
d=root+'/look3/look6-native-preflight/'+str(time.time_ns())
p.remote(host,'mkdir -p '+d+'/frames')
rs=['rsync','-a','-e',' '.join(p.SSH)]
files=[str(out/n) for n in ('recipe.json','render_look6.py','scale_compositor.py')]+[host+':'+d+'/']
p.call([*rs,'-ni',*files]);p.call([*rs,*files])
cmd=f"""exec 9>{root}/look3/locks/gpu-{gpu}.lock
flock -w 300 9 || exit 75
set -eu
uuid=$(timeout -k 2 12 nvidia-smi -i {gpu} --query-gpu=uuid --format=csv,noheader)
running=$(timeout -k 2 12 nvidia-smi --query-compute-apps=gpu_uuid --format=csv,noheader)
if grep -Fxq "$uuid" <<< "$running"; then exit 75; fi
nvidia-smi -i {gpu} --query-gpu=memory.used,utilization.gpu --format=csv,noheader,nounits | awk -F, '$1>=256 || $2>=10 {{exit 1}}'
bash {root}/look3/look4-4k/config/on_gpu.sh {gpu} {root}/blender-4.5.17-linux-x64/blender -b {scene} --disable-autoexec -t 3 --python-exit-code 1 -P {d}/render_look6.py -- {d}/frames A3 74 78 > {d}/probe.log 2>&1 || {{ tail -19 {d}/probe.log; exit 1; }}
grep -E 'LOOK6_|Fra:.*Rendering 1 /' {d}/probe.log | tail -9
sha256sum {d}/frames/*.png
cat {d}/native.json"""
print('TIME_TEST',host,gpu,d,flush=True)
try: print(p.remote(host,cmd,timeout=480))
except Exception as e: print(getattr(e,'stdout',''),getattr(e,'stderr',''));raise
