#!/usr/bin/env bash
set -euo pipefail
gpu=$1 tag=$2 first=$3 last=$4 base_sha=$5 scene_sha=$6
root=/data/r10render
run=$root/look3/look5-4k60
part=${tag}_${first}_${last}
base=$root/look3/look4-4k/results/$part
id=${part}-${base_sha:0:12}-${scene_sha:0:12}
dir=$run/results/$id
scene=$root/proj/Ideas/wanzhou-thanos-remake/r10/ws/LOOKDEV/look4-4k-catalog/scenes/$tag-$scene_sha.blend
mkdir -p "$dir/pairs" "$root/look3/locks"
exec 8>"$dir/job.lock"
flock -n 8 || exit 75
[[ ! -s "$dir/chunk.mp4" ]] || exit 0
exec 9>"$root/look3/locks/gpu-$gpu.lock"
flock -n 9 || exit 75
# Never share a physical GPU that another project has taken.
for i in 1 2; do
    timeout -k 2 25 nvidia-smi -i "$gpu" --query-gpu=utilization.gpu,memory.used --format=csv,noheader,nounits |
        awk -F', ' 'NF!=2 || $1>=10 || $2>=256 {exit 1} END {if (NR!=1) exit 1}' || exit 75
done
export OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=1
check_hash() { [[ $(sha256sum "$1" | cut -d' ' -f1) == "$2" ]]; }
check_hash "$base/chunk.mp4" "$base_sha" || exit 74
ff=$root/look3/tools/ffmpeg
count=$((2*(last-first+1)))
filter='scale=out_color_matrix=bt709:out_range=tv,format=yuv420p10le'
if [[ $tag == TAIL ]]; then
    inputs=(-f lavfi -i color=c=white:s=3840x2160:r=60)
    filter='format=yuv420p10le'
else
    check_hash "$scene" "$scene_sha" || exit 74
    bash "$run/config/on_gpu.sh" "$gpu" "$root/blender-4.5.17-linux-x64/blender" -b "$scene" --disable-autoexec -t 3 --python-exit-code 1 -P "$run/config/render_half.py" -- "$dir/pairs" "$base/frames" "$first" "$last" >"$dir/render.log" 2>&1
    if grep -qi 'Shadow buffer full' "$dir/render.log"; then mv "$dir/pairs" "$dir/pairs-overflow-$(date +%s)"; exit 79; fi
    check_hash "$base/chunk.mp4" "$base_sha" && check_hash "$scene" "$scene_sha" || exit 74
    inputs=(-framerate 60 -start_number $((2*first)) -i "$dir/pairs/p_%05d.png")
fi
flock -u 9
nice -n19 "$ff" -hide_banner -loglevel error -xerror -y -filter_threads 2 -threads 2 "${inputs[@]}" -frames:v "$count" \
    -vf "$filter" -c:v libx265 -pix_fmt yuv420p10le -preset medium -crf 18 -profile:v main10 \
    -x265-params 'pools=6:frame-threads=2:bframes=0:keyint=120:scenecut=0:log-level=error' \
    -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc iec61966-2-1 -tag:v hvc1 -video_track_timescale 15360 "$dir/candidate.mp4" >"$dir/encode.log" 2>&1
nice -n19 "$ff" -hide_banner -loglevel error -xerror -nostats -threads 2 -i "$dir/candidate.mp4" -map 0:v:0 -progress "$dir/verify.txt" -f null -
[[ $(awk -F= '/^frame=/{v=$2} END{print v}' "$dir/verify.txt") == "$count" ]]
sha256sum "$dir/candidate.mp4" | cut -d' ' -f1 > "$dir/chunk.sha256"
mv "$dir/candidate.mp4" "$dir/chunk.mp4"
