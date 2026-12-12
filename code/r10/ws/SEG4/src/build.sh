#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
export TMPDIR="$PWD/cache" PYTHONDONTWRITEBYTECODE=1
"$B" -b ../SHIELD/round4/SHIELD-r4.blend --disable-autoexec -t 4 --python-exit-code 7 --python src/build.py > build.log 2>&1
"$B" -b SEG4-blocking-prebronze.blend --disable-autoexec -t 4 --python-exit-code 7 --python src/sword_bronze.py -- "$PWD/SEG4-blocking.blend" > bronze.log 2>&1
