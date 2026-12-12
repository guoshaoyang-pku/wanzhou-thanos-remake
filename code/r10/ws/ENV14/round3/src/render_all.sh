#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
for sh in A1 A4; do
  mkdir -p "render/$sh"
  if [ "$sh" = A1 ]; then last=106; else last=103; fi
  "$B" -b "$PWD/${sh}_env.blend" --disable-autoexec -t 4 --python-exit-code 1 -o "$PWD/render/$sh/f_" -s 1 -e "$last" -a >"logs/$sh-render.log" 2>&1
  test "$(find "render/$sh" -name 'f_*.png' | wc -l | tr -d ' ')" = "$last"
  ffmpeg -v error -y -framerate 30 -start_number 1 -i "render/$sh/f_%04d.png" -frames:v "$last" -an -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart "${sh}_env.mp4"
  ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=codec_name,width,height,r_frame_rate,nb_read_frames -of json "${sh}_env.mp4" >"logs/$sh-probe.json"
done
