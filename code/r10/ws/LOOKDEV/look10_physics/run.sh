#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
tag=$1;part=$2;lo=$3;hi=$4;slug=$5
root=/data/r10render
cfg=$root/look3/look6-4k60/config
src=$(python3 -c "import json;print(json.load(open('$cfg/recipe.json'))['scenes']['$tag']['remote'])")
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p logs
exec > "logs/$slug.log" 2>&1
echo "5090dv24 $(hostname) $$ $(date -Is) $*"
( cd "$cfg"; head -6 checks.sha256|sha256sum -c - )
sha256sum render.py motion.py run.sh
test ! -e "renders/$slug/receipt.json"
function idle_slot() {
  [[ -z "$(nvidia-smi -i "$gpu" --query-compute-apps=pid --format=csv,noheader)" ]] || return 1
  nvidia-smi -i "$gpu" --query-gpu=utilization.gpu,memory.used --format=csv,noheader,nounits | awk -F, '$1>=10||$2>=256 {exit 1} END{if(NR!=1)exit 1}'
}
for trial in {1..60};do
 for gpu in 2 4 6 0 1 3 5 7;do
   exec 9>>"$root/look3/locks/gpu-$gpu.lock"
   flock -n 9 || continue
   idle_slot || continue
   sleep 1
   idle_slot || continue
   echo "GPU $gpu"
   bash "$cfg/on_gpu.sh" "$gpu" nice -n 17 "$root/blender-4.5.17-linux-x64/blender" -b "$src" --disable-autoexec -t 5 --python-exit-code 2 -P "$PWD/render.py" -- "$@"
   test -f "renders/$slug/receipt.json"
   exit 0
 done
 exec 9>&-
 sleep 5
done
exit 21
