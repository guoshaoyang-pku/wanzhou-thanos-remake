#!/bin/bash
set -euo pipefail
W="$(cd "$(dirname "$0")/.." && pwd)"
R="$(cd "$W/../../.." && pwd)"
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
export PATH="$HOME/miniconda3/bin:/opt/homebrew/bin:$PATH"
cd "$R"
for a in A2 A3; do
 "$B" -b "$W/${a}_look.blend" --disable-autoexec -t 4 --python-exit-code 1 --python r10/src/render_seq.py -- "$W/render/$a" 960 540 12 > "$W/logs/$a-render.log" 2>&1
 echo "$a rendered $(find "$W/render/$a" -name 'f_*.png' | wc -l)"
done
ffmpeg -v error -y -framerate 30 -i r10/renders/v3/A1/f_%04d.png -framerate 30 -i "$W/render/A2/f_%04d.png" -framerate 30 -i "$W/render/A3/f_%04d.png" -framerate 30 -i r10/renders/v3/A4/f_%04d.png -filter_complex '[0][1][2][3]concat=n=4:v=1:a=0[v]' -map '[v]' -c:v libx264 -crf 16 -pix_fmt yuv420p "$W/LOOK-0-11s.mp4"
python3 -B r10/src/verify_timing.py "$W/LOOK-0-11s.mp4" LOOK > "$W/logs/timing-look.json"
cat "$W/logs/timing-look.json"
shasum -a 256 r10/blend/A2_r10v3.blend r10/blend/A3_r10v3.blend > "$W/logs/input-sha-after.txt"
cmp "$W/logs/input-sha-before.txt" "$W/logs/input-sha-after.txt"
ffprobe -v error -select_streams v:0 -show_entries stream=width,height,nb_frames,r_frame_rate,duration -of json "$W/LOOK-0-11s.mp4" > "$W/logs/ffprobe.json"
