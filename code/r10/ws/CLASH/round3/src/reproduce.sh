#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
export TMPDIR="$PWD/cache" PYTHONDONTWRITEBYTECODE=1
mkdir -p cache witness render canary reference/compare12
shasum -a 256 -c input.sha
# Source object tree + original in-memory baked F-curves (legacy hierarchy file is intermediate, not a deliverable).
"$B" -b ../../TITAN/round2/TITAN_rigged.blend --disable-autoexec -t 2 --python-exit-code 7 --python src/tree.py
R3_MODE=full "$B" -b ../round2/clash_round2_tuned.blend --disable-autoexec -t 3 --python-exit-code 7 --python src/pose.py
"$B" -b clash_R3_pose.blend --disable-autoexec -t 2 --python-exit-code 7 --python src/export_actions.py
"$B" -b ../round2/clash_round2_tuned.blend --disable-autoexec -t 3 --python-exit-code 7 --python src/link_actions.py
"$B" -b clash_R3_linked_pose.blend --disable-autoexec -t 3 --python-exit-code 7 --python src/environment.py
"$B" -b clash_R3.blend --disable-autoexec -t 3 --python-exit-code 7 --python src/verify.py
cp witness/verify.json witness/verify_before_elbow.json
"$B" -b clash_R3.blend --disable-autoexec -t 3 --python-exit-code 7 --python src/repair_own.py
"$B" -b clash_R3_refined.blend --disable-autoexec -t 3 --python-exit-code 7 --python src/verify.py
"$B" -b clash_R3_refined.blend --disable-autoexec -t 2 --python-exit-code 7 --python src/audit_link.py
"$B" -b clash_R3_refined.blend --disable-autoexec -t 2 --python-exit-code 7 --python src/extra_body_qa.py
"$B" -b clash_R3_refined.blend --disable-autoexec -t 4 --python-exit-code 7 --python src/render.py
ffmpeg -nostdin -v error -y -framerate 30 -start_number 487 -i render/f_%04d.png -frames:v 243 -an -c:v libx264 -threads 4 -preset fast -crf 17 -pix_fmt yuv420p -movflags +faststart CLASH-R10-round3-960x540.mp4
python3 -B src/verify_encode.py
shasum -a 256 -c input.sha
