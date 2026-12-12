#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
PY="${SHIELD_PY:-$HOME/.cache/uv/archive-v0/WTCv1wqFzMwFHRbn/bin/python3.12}"
export TMPDIR="$PWD/"
export PYTHONDONTWRITEBYTECODE=1
mkdir -p frames samples compare
"$B" -b ../SHIELD-blocking.blend -t 4 --disable-autoexec --python-exit-code 1 -P src/pose.py > pose.log 2>&1
"$B" -b SHIELD-r2-pose.blend -t 4 --disable-autoexec --python-exit-code 1 -P src/cameras.py > cameras.log 2>&1
cp camera_receipt.json camera_receipt-initial.json
"$B" -b SHIELD-r2.blend -t 4 --disable-autoexec --python-exit-code 1 -P src/audit.py > geometry-pre.log 2>&1
cp geometry.json geometry-pre-fix.json
"$B" -b SHIELD-r2.blend -t 4 --disable-autoexec --python-exit-code 1 -P src/finalize.py > finalize.log 2>&1
"$B" -b SHIELD-r2.blend -t 4 --disable-autoexec --python-exit-code 1 -P src/last_contact.py > last-contact.log 2>&1
"$B" -b SHIELD-r2.blend -t 4 --disable-autoexec --python-exit-code 1 -P src/final_occupancy.py > occupancy-patch.log 2>&1
"$B" -b SHIELD-r2.blend -t 4 --disable-autoexec --python-exit-code 1 -P src/b02_last.py > b02-last.log 2>&1
"$B" -b SHIELD-r2.blend -t 4 --disable-autoexec --python-exit-code 1 -P src/render_full.py > render.log 2>&1
/opt/homebrew/bin/ffmpeg -v error -nostdin -y -framerate 30 -start_number 990 -i frames/f%04d.png -frames:v 394 -an -c:v libx264 -threads 4 -preset fast -crf 19 -pix_fmt yuv420p -movflags +faststart SHIELD-preview-r2.mp4
"$B" -b SHIELD-r2.blend -t 2 --disable-autoexec --python-exit-code 1 -P src/masks.py > masks.log 2>&1
"$PY" -B src/verify.py > verify.log 2>&1
"$B" -b SHIELD-r2.blend -t 4 --disable-autoexec --python-exit-code 1 -P src/audit.py > geometry-final.log 2>&1
