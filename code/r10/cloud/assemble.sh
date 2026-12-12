#!/bin/bash
# OPEN v6 + 8 cloud-rendered segments -> cloud/R10-full-1080p.mp4 (video + existing R10-mix-v1.wav)
set -e; cd "$(dirname "$0")"; R=$(cd ..; pwd)
L="$R/merge/open_v3/OPEN_v6_1080p_video.mp4"; for n in SEG1 CLASH SEG2 SHIELD SEG3 SEG4 SEG5 SEG6; do L="$L $PWD/$n.mp4"; done
IN=""; FC=""; i=0; for f in $L; do [ -f $f ] || { echo "missing $f"; exit 1; }; IN="$IN -i $f"; FC="$FC[$i:v]scale=1920:1080,setsar=1,fps=30,setpts=PTS-STARTPTS[v$i];"; i=$((i+1)); done
CAT=""; for j in $(seq 0 $((i-1))); do CAT="$CAT[v$j]"; done
ffmpeg -v error -y $IN -filter_complex "${FC}${CAT}concat=n=$i:v=1:a=0[v]" -map "[v]" -c:v libx264 -crf 16 -pix_fmt yuv420p R10-full-1080p-video.mp4
ffmpeg -v error -y -i R10-full-1080p-video.mp4 -i $R/audio/R10-mix-v1.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest R10-full-1080p.mp4
ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 R10-full-1080p.mp4
