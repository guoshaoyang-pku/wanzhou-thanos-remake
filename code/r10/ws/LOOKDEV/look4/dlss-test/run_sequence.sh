#!/usr/bin/env bash
# Run from the isolated farm experiment directory. Each NGX invocation owns a
# fresh feature and its temporal history; process the whole shot in frame order.
set -euo pipefail
tag=${1:?shot}
mode=${2:?mode}
first=${3:?first frame}
last=${4:?last frame}
root=/data/r10render/look4/dlss-experiment
scene_root=/data/r10render/proj/Ideas/wanzhou-thanos-remake/r10/ws/LOOKDEV/look4/scenes
scene_file=${NGX_FINISH_SCENE:-$scene_root/$tag-look4.blend}
cd "$root"
mkdir -p runs graded
input="${NGX_INPUTS:-inputs}/$tag"
stem="runs/$tag"
if [[ $mode == dlaa64-only ]]; then
    input="${NGX_INPUTS:-inputs}/$tag-64-dlaa"
elif [[ $mode == dlaa-only ]]; then
    input="${NGX_INPUTS:-inputs}/$tag-dlaa"
elif [[ $mode == quality* ]]; then
    input="${NGX_INPUTS:-inputs}/$tag-quality"
fi

run_ngx() {
    code/run_pass.sh "$@" >"$2.log" 2>&1
    grep 'RUN_DONE' "$2.log"
}

finish() {
    local template=$1 output=$2
    (
        flock -w 120 9
        local ready=0
        for attempt in {1..12}; do
            if nvidia-smi -i "$NGX_GPU" --query-gpu=utilization.gpu,memory.used --format=csv,noheader,nounits |
                    awk -F', ' '$1>=10 || $2>=512 {exit 75}'; then
                ready=1
                break
            fi
            sleep 2
        done
        (( ready == 1 ))
        /data/r10render/look3/look4-4k/config/on_gpu.sh "$NGX_GPU" \
            /data/r10render/blender-4.5.17-linux-x64/blender -b -t 4 "$scene_file" \
            --python-exit-code 3 -P code/finish_graph.py -- "$template" "$output" "$first" "$last"
    ) 9>"/data/r10render/look3/locks/gpu-$NGX_GPU.lock" >"$output.log" 2>&1
    grep 'COMPOSITED' "$output.log" | tail -1
}

case "$mode" in
sr|sr-only)
    count=$(wc -l <"$input/frames.tsv")
    (( count == last-first+1 ))
    run_ngx "$input" "$stem-direct" 1280 720 3840 2160
    run_ngx "$input" "$stem-mid" 1280 720 2560 1440
    /data/env/fp4/bin/python code/prepare_cascade.py "$input" "$stem-mid" "$input-stage2" 1280 720 2560 1440
    run_ngx "$input-stage2" "$stem-double" 2560 1440 3840 2160
    [[ $mode != sr-only ]] || exit 0
    ;&
finishsr)
    finish "$stem-direct/{frame:04d}.rgba32f" "graded/$tag-direct"
    finish "$stem-double/{frame:04d}.rgba32f" "graded/$tag-double"
    ;;
native)
    finish "$input/reference/{frame:04d}/color.f32" "graded/$tag-native"
    ;;
dlaa64-only)
    run_ngx "$input" "$stem-dlaa64" 3840 2160 3840 2160
    ;;
dlaa-only)
    run_ngx "$input" "$stem-dlaa" 3840 2160 3840 2160
    ;;
quality|quality-only)
    run_ngx "$input" "$stem-quality" 2560 1440 3840 2160
    [[ $mode != quality-only ]] || exit 0
    finish "$stem-quality/{frame:04d}.rgba32f" "graded/$tag-quality"
    ;;
*) exit 2 ;;
esac
