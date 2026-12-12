#!/bin/bash
# 12 cloud-rendered look2 segments (OPEN A1-A4 + 8 segments) -> rollout/cloud/R10-look2-1080p.mp4 (video, then white tail + R10 mix via add_white_tail.sh)
set -e; cd "$(dirname "$0")"; R=$(cd ../../../..; pwd)
L=""; for n in A1 A2 A3 A4 SEG1 CLASH SEG2 SHIELD SEG3 SEG4 SEG5 SEG6; do L="$L $PWD/$n.mp4"; done
IN=""; FC=""; i=0; for f in $L; do [ -f $f ] || { echo "missing $f"; exit 1; }; IN="$IN -i $f"; FC="$FC[$i:v]scale=1920:1080,setsar=1,fps=30,setpts=PTS-STARTPTS[v$i];"; i=$((i+1)); done
CAT=""; for j in $(seq 0 $((i-1))); do CAT="$CAT[v$j]"; done
ffmpeg -v error -y $IN -filter_complex "${FC}${CAT}concat=n=$i:v=1:a=0[v]" -map "[v]" -c:v libx264 -crf 16 -pix_fmt yuv420p R10-look2-1080p-video.mp4
# ending: white tail + original BGM keeps playing ~2 s (r10/src/add_white_tail.sh, per user request)
bash $R/src/add_white_tail.sh $PWD/R10-look2-1080p-video.mp4 $PWD/R10-look2-1080p.mp4 2
ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 R10-look2-1080p.mp4
