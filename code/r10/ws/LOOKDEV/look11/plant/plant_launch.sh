#!/bin/bash
set -euo pipefail
tag=$1;slug=$2;shift 2
root=/data/r10render
cfg=$root/look3/look6-4k60/config
src=$(python3 -c "import json;print(json.load(open('$cfg/recipe.json'))['scenes']['$tag']['remote'])")
sha256sum -c script.sha256
args=("$root/blender-4.5.17-linux-x64/blender" -b "$src" --disable-autoexec -t 6 --python-exit-code 2 -P "$PWD/plant_watch.py" -- "$tag" "$slug" "$@")
echo "$(hostname) $(date -Is) $tag $slug $*" > "$slug.log"
if [[ "$slug" == survey* || "$slug" == audit* ]]; then
 nice -n 16 "${args[@]}" >>"$slug.log" 2>&1 || { tail -16 "$slug.log"; exit 1; }
else
 for trial in {1..100};do
 for gpu in 2 4 5 6 0 1 3 7; do
    exec 9>"$root/look3/locks/gpu-$gpu.lock"
    if ! flock -n 9; then continue; fi
    function available_device() {
      if [[ -n "$(nvidia-smi -i "$gpu" --query-compute-apps=pid --format=csv,noheader)" ]];then return 1;fi
      nvidia-smi -i "$gpu" --query-gpu=utilization.gpu,memory.used --format=csv,noheader,nounits | awk -F, '$1>=10||$2>=256 {exit 1} END{if(NR!=1)exit 1}'
    }
    available_device || continue
    sleep 1
    available_device || continue
    echo "GPU $gpu" >>"$slug.log"
    bash "$cfg/on_gpu.sh" "$gpu" nice -n 15 "${args[@]}" >> "$slug.log" 2>&1 || { tail -16 "$slug.log"; exit 1; }
    break 2
 done
 sleep 3
 done
fi
grep -aE '^DATA |^END_OK|^GPU |Shadow buffer full' "$slug.log" |cut -c1-450|tail -43
grep -aq '^END_OK' "$slug.log"
sha256sum "$slug".log "$slug"*png* "$slug"*json* 2>/dev/null > result.sha256 || :
