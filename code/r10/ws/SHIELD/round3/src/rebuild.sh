#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export TMPDIR="$PWD/"
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
P="$HOME/.cache/uv/archive-v0/WTCv1wqFzMwFHRbn/bin/python3.12"
F=/opt/homebrew/bin/ffmpeg
T=../../TITAN/round2
run(){ "$B" -b "$1" -t 2 --python-exit-code 1 -P "src/$2.py" > "$3.log" 2>&1; }
mkdir -p frames samples compare
run "$T/TITAN_rigged.blend" inspect_sword sword-probe
run "$T/pose_f1000.blend" grip_template template
run ../round2/SHIELD-r2.blend override_individual individual
run linked.blend retarget retarget-v2
run SHIELD-r3-pose.blend patch patch
run SHIELD-r3.blend render_full render
run SHIELD-r3.blend polish polish
"$F" -y -framerate 30 -start_number 990 -i frames/f%04d.png -frames:v 394 -c:v libx264 -pix_fmt yuv420p -crf 18 SHIELD-preview-r3.mp4
cp ../round2/camera_receipt-initial.json camera_receipt-initial.json
run SHIELD-r3.blend masks masks
"$P" -B src/motion.py
"$P" -B src/verify.py > verify.log
run SHIELD-r3.blend audit geometry-final
