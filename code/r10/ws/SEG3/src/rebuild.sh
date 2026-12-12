#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export TMPDIR="$PWD/" PYTHONDONTWRITEBYTECODE=1
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
PY="$HOME/.cache/uv/archive-v0/WTCv1wqFzMwFHRbn/bin/python3.12"
mkdir -p reference frames samples compare
"$PY" -B src/reference.py
"$PY" -B src/metrics.py
"$B" -b ../SHIELD/round4/SHIELD-r4.blend -t 4 --disable-autoexec --python-exit-code 1 -P src/build.py >build.log 2>&1
"$B" -b SEG3-blocking.blend -t 4 --disable-autoexec --python-exit-code 1 -P src/camera_polish.py >camera-polish.log 2>&1
"$B" -b SEG3-blocking.blend -t 4 --disable-autoexec --python-exit-code 1 -P src/render_samples.py -- --six >samples-final.log 2>&1
"$B" -b SEG3-blocking.blend -t 4 --disable-autoexec --python-exit-code 1 -P src/render_full.py >render.log 2>&1
/opt/homebrew/bin/ffmpeg -v error -nostdin -y -framerate 30 -start_number 1384 -i frames/f%04d.png -frames:v 499 -an -c:v libx264 -threads 4 -preset fast -crf 19 -pix_fmt yuv420p -movflags +faststart SEG3-preview.mp4
"$B" -b SEG3-blocking.blend -t 2 --disable-autoexec --python-exit-code 1 -P src/masks.py >masks.log 2>&1
"$PY" -B src/verify.py >verify.log 2>&1
"$B" -b SEG3-blocking.blend -t 4 --disable-autoexec --python-exit-code 1 -P src/audit.py >geometry.log 2>&1
