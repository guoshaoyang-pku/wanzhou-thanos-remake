#!/usr/bin/env bash
set -euo pipefail
here=/data/r10render/look4/camera
cloud=/data/r10render/proj/Ideas/wanzhou-thanos-remake/r10/ws/LOOKDEV/rollout/cloud
config=/data/r10render/look3/look3/config
tag=$1
gpu=$2
frames=$3
exec 9>"/data/r10render/look3/locks/gpu-$gpu.lock"
flock -n 9 || exit 75
nvidia-smi -i "$gpu" --query-gpu=utilization.gpu,memory.used --format=csv,noheader,nounits | awk -F', ' '$1>=10 || $2>=4096 {exit 75}'
export TMPDIR=/data/r10render/tmp WANZHOU_SHOT_TABLE="$config/${tag}_look.json"
export CAMERA_TAG="$tag" CAMERA_FRAMES="$frames" CAMERA_OUT="${CAMERA_OUT:-$here/ab}"
mkdir -p "$CAMERA_OUT"
cd "$cloud"
"$config/on_gpu.sh" "$gpu" nice -n19 /data/r10render/blender-4.5.17-linux-x64/blender -b "pack/$tag.blend" -t 5 --disable-autoexec --python-exit-code 2 --python "$config/wanzhou_highlights.py" --python "$here/check.py" >"$CAMERA_OUT/$tag.log" 2>&1
grep VERIFIED "$CAMERA_OUT/$tag.log"
