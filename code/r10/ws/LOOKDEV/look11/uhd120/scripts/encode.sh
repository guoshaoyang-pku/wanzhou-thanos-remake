#!/bin/bash
set -euo pipefail
out=$1 n=$2 first=$3 folder=$4
f=/data/r10render/look3/tools/ffmpeg
if [ "$folder" = "WHITE" ];then
    input=(-f lavfi -i 'color=c=white:s=7680x4320:r=120,format=yuv420p10le')
    filter='format=yuv420p10le'
else
    input=(-framerate 120 -start_number "$first" -i "$folder/f_%05d.png")
    filter='scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p10le'
fi
nice -n 18 "$f" -hide_banner -loglevel warning -nostdin -xerror -y -threads 3 -filter_threads 4 "${input[@]}" -frames:v "$n" -an \
    -vf "$filter" -c:v libx265 -pix_fmt yuv420p10le -preset medium -crf 15.5 -profile:v main10 \
    -x265-params 'pools=10:frame-threads=3:bframes=0:keyint=240:scenecut=0:log-level=error:repeat-headers=1' \
    -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc iec61966-2-1 -tag:v hvc1 \
    -video_track_timescale 15360 -movflags +faststart "$out/movie.mp4"
nice -n 18 "$f" -nostdin -hide_banner -xerror -nostats -threads 5 -i "$out/movie.mp4" -map 0:v:0 -progress "$out/decoded.txt" -f null - >"$out/decode.log" 2>&1
grep -Eq 'Video: hevc \(Main 10\).*hvc1.*yuv420p10le.*7680x4320.*120 fps' "$out/decode.log"
[[ "$(awk -F= '/^frame=/{v=$2}END{print v}' "$out/decoded.txt")" = "$n" ]]
