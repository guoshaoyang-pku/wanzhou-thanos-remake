#!/bin/bash
set -euo pipefail
base=/data/r10render
cfg=$base/look3/look6-4k60/config
file=$(python3 -c "import json;print(json.load(open('$cfg/recipe.json'))['scenes']['SEG5']['remote'])")
cd "$base/look11/stance"
args=("$base/blender-4.5.17-linux-x64/blender" -b "$file" --disable-autoexec -t 5 --python-exit-code 4 -P "$PWD/scene_check.py" -- "$@")
if [[ "$1" == render || "$1" == baseline ]];then
 while true; do
  for gpu in 0 1 2 3 4 5 6 7; do
   exec 9>"$base/look3/locks/gpu-$gpu.lock"
   flock -n 9 || continue
   idle(){
    [[ -z "$(nvidia-smi -i "$gpu" --query-compute-apps=pid --format=csv,noheader)" ]] && nvidia-smi -i "$gpu" --query-gpu=utilization.gpu,memory.used --format=csv,noheader,nounits | awk -F, '$1>=10||$2>=256{exit 1} END{if(NR!=1)exit 1}'
   }
   idle || continue
   sleep 1
   idle || continue
   exec bash "$cfg/on_gpu.sh" "$gpu" nice -n 13 "${args[@]}"
  done
  sleep 2
 done
else
 exec nice -n 16 "${args[@]}"
fi
