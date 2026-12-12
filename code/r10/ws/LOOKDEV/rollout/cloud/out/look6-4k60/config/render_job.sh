#!/usr/bin/env bash
set -euo pipefail
run=$1 gpu=$2 tag=$3 first=$4 last=$5
[[ $run == look6-4k60 ]]
root=/data/r10render
cfg="$root/look3/$run/config"
job="$root/look3/$run/results/${tag}_${first}_${last}"
mkdir -p "$job/frames" "$root/look3/locks"
exec 8>"$job/job.lock"
flock -n 8 || exit 75
recipe=$(cat "$cfg/recipe.sha256")
if [[ -s "$job/chunk.mp4" ]]; then
    grep -Fxq "$recipe" "$job/chunk.recipe"
    sha256sum "$job/chunk.mp4"; exit 0
fi
exec 9>"$root/look3/locks/gpu-$gpu.lock"
flock -n 9 || exit 75
uuid=$(timeout -k 2 12 nvidia-smi -i "$gpu" --query-gpu=uuid --format=csv,noheader) || exit 75
for i in 1 2; do
    used=$(timeout -k 2 15 nvidia-smi --query-compute-apps=gpu_uuid --format=csv,noheader) || exit 75
    grep -Fxq "$uuid" <<< "$used" && exit 75
    timeout -k 2 15 nvidia-smi -i "$gpu" --query-gpu=utilization.gpu,memory.used --format=csv,noheader,nounits |
        awk -F, '$1>=10 || $2>=256 || NF!=2{exit 1} END{if(NR!=1)exit 1}' || exit 75
    [[ $i == 2 ]] || sleep 1
done
export TMPDIR="$root/tmp" OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1
ff="$root/look3/tools/ffmpeg"; count=$((last-first+1))
if [[ $tag == TAIL ]]; then
    input=(-f lavfi -i 'color=c=white:s=3840x2160:r=60')
    filter='format=yuv420p10le'
else
    scene=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["scenes"][sys.argv[2]]["remote"])' "$cfg/recipe.json" "$tag")
    if [[ ! -s "$job/native.ok" ]]; then
        for factor in 1 0.88 0.76 0.65; do
            export WANZHOU_SHADOW_FACTOR=$factor
            log="$job/render-$factor.log"
            bash "$cfg/on_gpu.sh" "$gpu" nice -n18 "$root/blender-4.5.17-linux-x64/blender" -b "$scene" --disable-autoexec -t 8 \
                --python-exit-code 1 -P "$cfg/render_look6.py" -- "$job/frames" "$tag" "$first" "$last" >"$log" 2>&1 || { tail -35 "$log"; exit 1; }
            grep -q 'LOOK6_EXPOSURES_OK' "$log"
            if ! grep -qi 'Shadow buffer full' "$log"; then
                printf '%s\n%s\n' "$recipe" "$factor" > "$job/native.ok"
                break
            fi
            echo "SHADOW_BUDGET_RETRY $factor"
        done
    fi
    [[ -s "$job/native.ok" ]] || exit 2
    grep -Fxq "$recipe" "$job/native.ok"
    input=(-framerate 60 -start_number "$first" -i "$job/frames/f_%05d.png")
    filter='scale=out_color_matrix=bt709:out_range=tv,format=yuv420p10le'
fi
flock -u 9
nice -n19 "$ff" -hide_banner -loglevel error -xerror -y -threads 2 -filter_threads 2 "${input[@]}" -frames:v "$count" \
    -vf "$filter" -c:v libx265 -pix_fmt yuv420p10le -preset medium -crf 18 -profile:v main10 \
    -x265-params 'pools=6:frame-threads=2:bframes=0:keyint=120:scenecut=0:log-level=error' \
    -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc iec61966-2-1 -tag:v hvc1 \
    -video_track_timescale 15360 "$job/candidate.mp4" >"$job/encode.log" 2>&1 || { tail -30 "$job/encode.log"; exit 1; }
nice -n19 "$ff" -hide_banner -xerror -nostats -threads 2 -i "$job/candidate.mp4" -map 0:v:0 -progress "$job/verify.txt" -f null - > "$job/verify.log" 2>&1
grep -Eq 'Video: hevc \(Main 10\).*hvc1.*yuv420p10le.*3840x2160' "$job/verify.log"
[[ $(awk -F= '/^frame=/{v=$2} END{print v}' "$job/verify.txt") == "$count" ]]
echo "$recipe" > "$job/chunk.recipe"
sha256sum "$job/candidate.mp4" | cut -d' ' -f1 > "$job/chunk.sha256"
mv "$job/candidate.mp4" "$job/chunk.mp4"
echo "FULL_NATIVE_OK $tag $first $last"
