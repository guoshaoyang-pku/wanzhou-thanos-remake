#!/usr/bin/env bash
# Render and encode one independently verifiable piece on an assigned farm GPU.
set -euo pipefail
run=$1 gpu=$2 tag=$3 first=$4 last=$5
root=/data/r10render
cloud="$root/proj/Ideas/wanzhou-thanos-remake/r10/ws/LOOKDEV/rollout/cloud"
config="$root/look3/$run/config"
job="$root/look3/$run/results/${tag}_${first}_${last}"
mkdir -p "$job/frames" "$root/look3/locks"
exec 9>"$root/look3/locks/gpu-$gpu.lock"
flock -n 9 || exit 75
for i in 1 2 3; do
    nvidia-smi -i "$gpu" --query-gpu=utilization.gpu,memory.used --format=csv,noheader,nounits |
        awk -F", " '$1 >= 10 || $2 >= 256 || NF != 2 {exit 1} END{if(NR!=1)exit 1}' || exit 75
    [[ $i == 3 ]] || sleep 1
done
cd "$cloud"
export TMPDIR="$root/tmp" WANZHOU_SHOT_TABLE="$config/${tag}_look.json"
if [[ ! -s "$job/chunk.mp4" ]]; then
    blender="$root/blender-4.5.17-linux-x64/blender"
    blend="pack/$tag.blend"
    patch=(--python "$config/wanzhou_highlights.py")
    if [[ "$run" == look4* ]]; then
        scenes="$(realpath ../../)/$run/scenes"
        mkdir -p "$scenes"
        blend="$scenes/$tag-$run.blend"
        (
            flock -x 8
            if [[ ! -s "$blend" ]]; then
                export WANZHOU_REVIEW_SCENE="${blend%.blend}.partial.blend"
                "$config/on_gpu.sh" "$gpu" nice -n19 "$blender" -b "pack/$tag.blend" --disable-autoexec -t 6 \
                    --python-exit-code 1 --python "$config/save_review_scene.py" > "$scenes/$tag.build.log" 2>&1 || {
                        tail -40 "$scenes/$tag.build.log"; exit 1;
                    }
                grep -q REVIEW_SCENE_OK "$scenes/$tag.build.log"
                mv "$WANZHOU_REVIEW_SCENE" "$blend"
            fi
        ) 8>"$scenes/$tag.lock"
        patch=()
        if [[ "$tag" == A1 || "$tag" == A4 ]] && python3 - "$scenes/$tag.build.log" <<'PYREUSE'
import json, sys
with open(sys.argv[1]) as log:
    report = next(json.loads(line.split(" ", 2)[2]) for line in log if line.startswith("REVIEW_SCENE_OK "))
sys.exit(0 if not (report["cast"] or report["edges"]["materials"] or report["camera"]["cameras"]) else 1)
PYREUSE
        then
            read -r a b < "pack/$tag.range" || :
            if [[ $first == "$a" && $last == "$b" ]]; then
                cp "$config/$tag.mp4" "$job/temp.mp4"
                mv "$job/temp.mp4" "$job/chunk.mp4"
                sha256sum "$job/chunk.mp4"
                exit 0
            fi
        fi
    fi
    "$config/on_gpu.sh" "$gpu" nice -n19 "$blender" -b "$blend" --disable-autoexec -t 8 \
        --python-exit-code 1 "${patch[@]}" --python src/render_chunk.py -- \
        "$job/frames" 1920 1080 64 "$first-$last" > "$job/blender.log" 2>&1 || { tail -30 "$job/blender.log"; exit 1; }
    grep -q 'CHUNK_DONE' "$job/blender.log"
    n=$((last-first+1))
    nice -n19 "$root/look3/tools/ffmpeg" -hide_banner -loglevel error -xerror -y -threads 2 \
        -framerate 30 -start_number "$first" -i "$job/frames/f_%04d.png" -frames:v "$n" \
        -c:v libx264 -crf 15 -preset fast -threads 3 -pix_fmt yuv420p -video_track_timescale 15360 \
        "$job/temp.mp4"
    mv "$job/temp.mp4" "$job/chunk.mp4"
fi
sha256sum "$job/chunk.mp4"
