#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
PY="${SHIELD_PY:-$HOME/.cache/uv/archive-v0/WTCv1wqFzMwFHRbn/bin/python3.12}"
export TMPDIR="$PWD/"
export PYTHONDONTWRITEBYTECODE=1
mkdir -p frames samples compare
cp ../round3/grip-template.json ../round3/retarget_receipt.json ../round3/camera_receipt-initial.json .
run(){ "$B" -b "$1" -t 4 --disable-autoexec --python-exit-code 1 -P "src/$2.py" > "$3.log" 2>&1; }
run ../../TITAN/round2/pose_f1000.blend calibrate calibrate
run ../round3/SHIELD-r3.blend solve solve
run SHIELD-r4-pose.blend residual residual
run SHIELD-r4-pose-fixed.blend camera_patch camera-patch
run SHIELD-r4.blend render_full render
/opt/homebrew/bin/ffmpeg -v error -nostdin -y -framerate 30 -start_number 990 -i frames/f%04d.png -frames:v 394 -an -c:v libx264 -threads 4 -preset fast -crf 19 -pix_fmt yuv420p -movflags +faststart SHIELD-preview-r4.mp4
run SHIELD-r4.blend masks masks
"$PY" -B src/verify.py > verify.log
run SHIELD-r4.blend audit geometry-final
"$B" -b ../round3/SHIELD-r3.blend -t 2 --disable-autoexec --python-exit-code 1 -P src/scope_check.py -- r3 > scope-r3.log 2>&1
"$B" -b SHIELD-r4.blend -t 2 --disable-autoexec --python-exit-code 1 -P src/scope_check.py -- r4 > scope-r4.log 2>&1
