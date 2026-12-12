#!/bin/bash
set -euo pipefail
gpu=$1
shot=$2
shift 2
arc=/data/r10render/look4/dlss-experiment
base=/data/r10render/look9/dlss
sc=/data/r10render/proj/Ideas/wanzhou-thanos-remake/r10/ws/LOOKDEV
finish=("$arc/code/finish_graph.py" --)
if [[ $shot == BEARD ]]; then
 src="$sc/look4-4k-catalog/scenes/SEG6-450dd59e54a269b8d0c542befe6d27c6dccea878bcce97b029e35b46c6a405f0.blend";first=3058;last=3063;finish=("$base/beard_scene.py" -- finish_beard.py)
elif [[ $shot == A3 ]]; then
 src="$sc/look4-4k/scenes/A3-look4.blend"; first=35;last=42
else
 src="$sc/look4/scenes/CLASH-look4.blend"; first=598;last=613
fi
exec 9>"/data/r10render/look3/locks/gpu-$gpu.lock"
flock -w 120 9
for i in 1 2; do
 if nvidia-smi -i "$gpu" --query-compute-apps=pid --format=csv,noheader | grep -q '[0-9]'; then exit 75; fi
 nvidia-smi -i "$gpu" --query-gpu=utilization.gpu,memory.used --format=csv,noheader,nounits | awk -F', *' 'NF!=2||$1>=10||$2>=256{exit 1}END{if(NR!=1)exit 1}'
 if test "$i" = 1; then sleep 1; fi
done
cd "$base/$shot"
for layer in "$@"; do
 if [[ $layer == 0 ]]; then input="$arc/inputs1024/$shot/reference/{frame:04d}/color.f32";else input="$base/$shot/layer$layer/{frame:04d}.rgba32f";fi
 if [[ $shot == BEARD && ( $layer == 0 || $layer == control ) ]]; then input="$base/BEARD/capture/reference/{frame:04d}/color.f32";fi
 if [[ $shot == BEARD && $layer == 0 && -L view0 ]]; then echo "Official baseline already present";continue;fi
 /data/r10render/look3/look6-4k60/config/on_gpu.sh "$gpu" nice -n 12 /data/r10render/blender-4.5.17-linux-x64/blender -b -t 4 "$src" --disable-autoexec --python-exit-code 3 -P "${finish[@]}" "$input" "$base/$shot/view$layer" "$first" "$last" >"view$layer.log" 2>&1
 test "$(grep -c '^COMPOSITED ' "view$layer.log")" = "$((last-first+1))"
 echo "Finish $shot level $layer"
done
