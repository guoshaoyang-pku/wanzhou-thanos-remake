#!/usr/bin/env bash
set -euo pipefail
root=/data/r10render
gpu=$1
target=$root/rpv/halfproof
cfg=$root/look3/look5-4k60/config
mkdir -p "$target/pairs" "$target/int"
exec 9>"$root/look3/locks/gpu-$gpu.lock"
flock -n 9 || exit 75
timeout -k 2 18 nvidia-smi -i "$gpu" --query-gpu=utilization.gpu,memory.used --format=csv,noheader,nounits | awk -F', ' 'NF!=2||$1>=10||$2>=256{exit 1} END{if(NR!=1)exit 1}' || exit 75
export WANZHOU_TEST_WIDTH=960 WANZHOU_TEST_SAMPLES=8 OPENBLAS_NUM_THREADS=1
scene=$root/proj/Ideas/wanzhou-thanos-remake/r10/ws/LOOKDEV/look4-4k/scenes/A3-look4.blend
bash "$cfg/on_gpu.sh" "$gpu" "$root/blender-4.5.17-linux-x64/blender" -b "$scene" --disable-autoexec -t 3 --python-exit-code 1 -P "$cfg/render_half.py" -- "$target/pairs" "$target/int" 37 39 >"$target/test.log" 2>&1
grep HALF_EXPOSURE "$target/test.log"
