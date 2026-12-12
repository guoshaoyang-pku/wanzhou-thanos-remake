set -eu
cd /data/r10render
echo $(hostname) $(whoami) $(pwd)
findmnt -T /data/r10render -n -o TARGET,SOURCE,FSTYPE
df -hT /data/r10render
free -h|head -2
ls -ld tmp
nvidia-smi --query-gpu=index,name,memory.used,utilization.gpu,uuid --format=csv,noheader,nounits
nvidia-smi --query-compute-apps=gpu_uuid,pid --format=csv,noheader
sha256sum look3/tools/ffmpeg blender-4.5.17-linux-x64/blender
cd look3/look6-4k60/config
sha256sum --check checks.sha256
sha256sum recipe.json
python3 - <<'PY'
import json,pathlib,hashlib
j=json.load(open('recipe.json'))
for k,r in j['scenes'].items():
 p=pathlib.Path(r['remote'])
 assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
 print(k,p.stat().st_size,r['sha256'])
print("PREFLIGHT_OK")
PY
