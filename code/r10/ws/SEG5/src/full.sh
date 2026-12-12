#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export TMPDIR="$PWD/" PYTHONDONTWRITEBYTECODE=1
BL="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
"$BL" -b -Y -t 4 SEG5-r4.blend --python-exit-code 1 -P src/render.py -- full > full-render.log 2>&1
ffmpeg -v error -nostdin -y -framerate 30 -start_number 2492 -i frames/f%04d.png -frames:v 488 -an -c:v libx264 -threads 4 -preset fast -crf 19 -pix_fmt yuv420p -movflags +faststart SEG5-preview-r4.mp4
ffprobe -v error -count_frames -show_entries stream=width,height,r_frame_rate,nb_read_frames,duration -of json SEG5-preview-r4.mp4 > encode-receipt.json
