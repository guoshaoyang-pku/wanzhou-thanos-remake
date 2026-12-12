#!/usr/bin/env bash
set -euo pipefail
root=/data/r10render
base=$root/proj/Ideas/wanzhou-thanos-remake/r10/ws/LOOKDEV
job=$root/look3/look4-4k/run-review/v3
mkdir -p "$job"
exec 9>"$root/look3/locks/gpu-6.lock"
flock -w 850 9
nvidia-smi -i 6 --query-gpu=memory.used --format=csv,noheader,nounits | awk '$1>=256{exit 1}'
for spec in '332 362 overhead' '363 404 tracking'; do
    read -r a b name <<< "$spec"
    mkdir -p "$job/qa-$name"
    "$root/look3/look4-4k/config/on_gpu.sh" 6 nice -n18 "$root/blender-4.5.17-linux-x64/blender" -b "$base/look5/scenes/SEG1-perf.blend" \
       --disable-autoexec -t 6 --python-exit-code 1 --python "$base/rollout/cloud/src/render_chunk.py" -- \
       "$job/qa-$name" 960 540 16 "$a-$b" > "$job/render-$name.log" 2>&1
    grep -q CHUNK_DONE "$job/render-$name.log"
    "$root/look3/tools/ffmpeg" -v error -y -filter_threads 1 -framerate 30 -start_number "$a" -i "$job/qa-$name/f_%04d.png" -frames:v "$((b-a+1))" \
       -c:v libx264 -preset fast -crf 16 -threads 3 -pix_fmt yuv420p -movflags +faststart "$job/run-$name.mp4"
    echo "RUN_PROXY $name"
done
