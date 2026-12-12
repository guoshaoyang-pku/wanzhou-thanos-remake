#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
PY="${SHIELD_PY:-$HOME/.cache/uv/archive-v0/WTCv1wqFzMwFHRbn/bin/python3.12}"
export TMPDIR="$PWD/"
export PYTHONDONTWRITEBYTECODE=1
mkdir -p reference samples frames
"$PY" -B src/reference.py
"$PY" -B src/source_metrics.py
"$B" -b -t 4 --disable-autoexec --python-exit-code 1 -P src/build.py > build.log 2>&1
"$B" -b SHIELD-blocking.blend -t 4 --disable-autoexec --python-exit-code 1 -P src/render.py -- sample > sample.log 2>&1
"$B" -b SHIELD-blocking.blend -t 4 --disable-autoexec --python-exit-code 1 -P src/final_camera.py > camera-patch.log 2>&1
"$B" -b SHIELD-blocking.blend -t 4 --disable-autoexec --python-exit-code 1 -P src/audit_geometry.py > geometry-pre-fix.log 2>&1
"$B" -b SHIELD-blocking.blend -t 4 --disable-autoexec --python-exit-code 1 -P src/local_fix.py > local-fix.log 2>&1
"$B" -b SHIELD-blocking.blend -t 4 --disable-autoexec --python-exit-code 1 -P src/camera_polish.py > camera-polish.log 2>&1
"$B" -b SHIELD-blocking.blend -t 4 --disable-autoexec --python-exit-code 1 -P src/render.py -- full > render.log 2>&1
/opt/homebrew/bin/ffmpeg -v error -nostdin -y -framerate 30 -start_number 990 -i frames/f%04d.png -frames:v 394 -an -c:v libx264 -threads 4 -preset fast -crf 19 -pix_fmt yuv420p -movflags +faststart SHIELD-preview.mp4
"$PY" -B src/verify_preview.py > preview-verify.log 2>&1
"$B" -b SHIELD-blocking.blend -t 4 --disable-autoexec --python-exit-code 1 -P src/audit_geometry.py > geometry-final.log 2>&1
