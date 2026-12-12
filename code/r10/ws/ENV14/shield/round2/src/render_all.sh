#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
mkdir -p render
"$B" -b "$PWD/SHIELD_env.blend" --disable-autoexec -t 4 --python-exit-code 1 -o "$PWD/render/f" -s 990 -e 1383 -a >logs/render.log 2>&1
test "$(find render -name 'f*.png' | wc -l | tr -d ' ')" = 394
ffmpeg -v error -y -framerate 30 -start_number 990 -i render/f%04d.png -frames:v 394 -an -c:v libx264 -preset fast -crf 16 -pix_fmt yuv420p -movflags +faststart SHIELD_env.mp4
ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=codec_name,width,height,r_frame_rate,nb_read_frames -of json SHIELD_env.mp4 >logs/probe.json
ffmpeg -v error -xerror -i SHIELD_env.mp4 -map 0:v -f null -
echo SHIELD_RENDER_DONE
