#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
export TMPDIR="$PWD/cache" PYTHONDONTWRITEBYTECODE=1
"$B" -b SEG4-r3.blend --disable-autoexec -t 4 --python-exit-code 7 --python src/render.py -- --full > render.log 2>&1
ffmpeg -nostdin -v error -n -framerate 30 -start_number 1883 -i frames/f_%04d.png -frames:v 609 -an -c:v libx264 -threads 4 -preset fast -crf 17 -pix_fmt yuv420p -movflags +faststart SEG4-R10-960x540.mp4
ffprobe -v error -select_streams v:0 -count_frames -show_entries stream=width,height,nb_read_frames,r_frame_rate,duration -of json SEG4-R10-960x540.mp4 > video_receipt.json
"$HOME/miniconda3/bin/python3" -B src/compare.py --full > compare.log 2>&1
