#!/bin/bash
# full R5 rebuild: R4 -> pose -> camera/FX -> env ; run from round5/
set -euo pipefail
cd "$(dirname "$0")/.."
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
mkdir -p logs witness
"$B" -b ../round4/clash_R4_final.blend --disable-autoexec --python-exit-code 7 --python src/round5.py > logs/round5_pose.log 2>&1
"$B" -b clash_R5_pose.blend --disable-autoexec --python-exit-code 7 --python src/round5_cam.py -- "$PWD/clash_R5.blend" > logs/round5_cam.log 2>&1
"$B" -b clash_R5.blend --disable-autoexec --python-exit-code 1 --python src/apply_env.py -- "$PWD/clash_R5_env.blend" > logs/apply_env.log 2>&1
echo BUILD_OK
