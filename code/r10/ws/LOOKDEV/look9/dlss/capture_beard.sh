#!/bin/bash
set -euo pipefail
gpu=$1; frame=$2
d=/data/r10render/look9/dlss
arc=/data/r10render/look4/dlss-experiment
scene=/data/r10render/proj/Ideas/wanzhou-thanos-remake/r10/ws/LOOKDEV/look4-4k-catalog/scenes/SEG6-450dd59e54a269b8d0c542befe6d27c6dccea878bcce97b029e35b46c6a405f0.blend
exec 9>"/data/r10render/look3/locks/gpu-$gpu.lock"
flock -w 45 9
for n in 1 2; do
 if nvidia-smi -i "$gpu" --query-compute-apps=pid --format=csv,noheader | grep -q '[0-9]'; then exit 75; fi
 nvidia-smi -i "$gpu" --query-gpu=utilization.gpu,memory.used --format=csv,noheader,nounits | awk -F', *' 'NF!=2 || $1>=10 || $2>=256{exit 1} END{if(NR!=1)exit 1}'
 [ "$n" = 2 ] || sleep 1
done
cd "$d"; mkdir -p BEARD/capture
for type in input ref; do
 opt=(); [[ $type == ref ]] && opt=(--reference)
 /data/r10render/look3/look6-4k60/config/on_gpu.sh "$gpu" nice -n 15 /data/r10render/blender-4.5.17-linux-x64/blender -b -t 5 "$scene" --disable-autoexec --python-exit-code 3 -P beard_scene.py -- render_passes.py "$d/BEARD/capture" "$frame" "$frame" --width 3840 --height 2160 --first 3058 --samples 64 "${opt[@]}" >"BEARD/$frame-$type.log" 2>&1
 grep -q "^PASSES_OK $frame " "BEARD/$frame-$type.log"
done
