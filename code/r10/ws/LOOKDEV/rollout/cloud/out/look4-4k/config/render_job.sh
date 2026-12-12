#!/usr/bin/env bash
# The authoritative, frozen scenes live in the dedicated look4-4k staging tree.
set -euo pipefail
run=$1 gpu=$2 tag=$3 first=$4 last=$5
[[ "$run" == look4-4k ]]
root=/data/r10render
config="$root/look3/$run/config"
job="$root/look3/$run/results/${tag}_${first}_${last}"
mkdir -p "$job/frames" "$root/look3/locks"
exec 9>"$root/look3/locks/gpu-$gpu.lock"
flock -n 9 || exit 75
uuid=$(timeout -k 2 12 nvidia-smi -i "$gpu" --query-gpu=uuid --format=csv,noheader) || exit 75
running=$(timeout -k 2 12 nvidia-smi --query-compute-apps=gpu_uuid --format=csv,noheader) || exit 75
if grep -Fxq "$uuid" <<< "$running"; then exit 75; fi
for i in 1 2 3; do
    timeout -k 2 12 nvidia-smi -i "$gpu" --query-gpu=utilization.gpu,memory.used --format=csv,noheader,nounits |
        awk -F", " '$1 >= 10 || $2 >= 256 || NF != 2 {exit 1} END{if(NR!=1)exit 1}' || exit 75
    [[ $i == 3 ]] || sleep 1
done
[[ -s "$job/chunk.mp4" ]] && { sha256sum "$job/chunk.mp4"; exit 0; }
export TMPDIR="$root/tmp"
cloud="$root/proj/Ideas/wanzhou-thanos-remake/r10/ws/LOOKDEV"
n=$((last-first+1))
ff="$root/look3/tools/ffmpeg"
if [[ $tag == TAIL ]]; then
    inputs=(-f lavfi -i "color=c=white:s=3840x2160:r=30")
    filter='format=yuv420p10le'
else
    blend="$cloud/$run/scenes/$tag-look4.blend"
    if [[ ! -f "$job/native.ok" ]]; then
        "$config/on_gpu.sh" "$gpu" nice -n19 "$root/blender-4.5.17-linux-x64/blender" -b "$blend" \
            --disable-autoexec -t 8 --python-exit-code 1 --python "$config/render_native.py" -- "$job/frames" "$first" "$last" \
            > "$job/blender.log" 2>&1 || { tail -50 "$job/blender.log"; exit 1; }
        grep -q 'NATIVE_UHD_DONE' "$job/blender.log"
        if grep -qi 'Shadow buffer full' "$job/blender.log"; then echo SHADOW_BUFFER_OVERFLOW; exit 2; fi
        grep '^NATIVE_UHD_' "$job/blender.log" > "$job/native.ok"
    fi
    inputs=(-framerate 30 -start_number "$first" -i "$job/frames/f_%04d.png")
    filter='scale=out_color_matrix=bt709:out_range=tv,format=yuv420p10le'
fi
nice -n19 "$ff" -hide_banner -loglevel error -xerror -y -filter_threads 2 -threads 2 "${inputs[@]}" -frames:v "$n" \
    -vf "$filter" -c:v libx265 -pix_fmt yuv420p10le -preset medium -crf 18 -profile:v main10 \
    -x265-params 'pools=6:frame-threads=2:bframes=0:keyint=60:scenecut=0:log-level=error' \
    -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc iec61966-2-1 \
    -tag:v hvc1 -video_track_timescale 15360 "$job/temp.mp4" > "$job/encoder.log" 2>&1 || { tail -25 "$job/encoder.log"; exit 1; }
# Verify the encoded picture format, dimensions and decoded frame count on the worker.
nice -n19 "$ff" -hide_banner -xerror -nostats -threads 2 -i "$job/temp.mp4" -map 0:v:0 \
    -progress "$job/decode-progress.txt" -f null - >"$job/verify.log" 2>&1
grep -Eq 'Video: hevc \(Main 10\).*hvc1.*yuv420p10le.*3840x2160' "$job/verify.log"
[[ $(awk -F= '/^frame=/{v=$2} END{print v}' "$job/decode-progress.txt") == "$n" ]]
printf '%s\n' "$run $tag $first $last gpu=$gpu 3840x2160 yuv420p10le Main10 hvc1 frames=$n" > "$job/chunk.receipt"
mv "$job/temp.mp4" "$job/chunk.mp4"
sha256sum "$job/chunk.mp4"
