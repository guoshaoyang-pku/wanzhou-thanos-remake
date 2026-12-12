#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
export TMPDIR="$PWD/cache" PYTHONDONTWRITEBYTECODE=1
mkdir -p cache witness render canary reference/compare12
shasum -a 256 -c input.sha
cp ../round3/witness/{bake.json,link_names.json} witness/
"$B" -b ../round3/clash_R3_refined.blend --disable-autoexec -t 4 --python-exit-code 7 --python src/round4.py
"$B" -b clash_R4_stage.blend --disable-autoexec -t 3 --python-exit-code 7 --python src/refine.py
"$B" -b clash_R4_refined.blend --disable-autoexec -t 3 --python-exit-code 7 --python src/avoid_final.py
"$B" -b clash_R4_final.blend --disable-autoexec -t 3 --python-exit-code 7 --python src/verify.py
"$B" -b clash_R4_final.blend --disable-autoexec -t 2 --python-exit-code 7 --python src/extra_body_qa.py
"$B" -b clash_R4_final.blend --disable-autoexec -t 2 --python-exit-code 7 --python src/audit_link.py
"$B" -b clash_R4_final.blend --disable-autoexec -t 2 --python-exit-code 7 --python src/shots_readback.py
"$B" -b clash_R4_final.blend --disable-autoexec -t 4 --python-exit-code 7 --python src/render.py
ffmpeg -nostdin -v error -y -framerate 30 -start_number 487 -i render/f_%04d.png -frames:v 243 -an -c:v libx264 -threads 4 -preset fast -crf 17 -pix_fmt yuv420p -movflags +faststart CLASH-R10-round4-960x540.mp4
python3 -B src/verify_encode.py
# source_masks.jsonl / source frames were generated on this Mac from source PTS; kept in reference/
python3 -B src/shot_compare.py
shasum -a 256 -c input.sha
