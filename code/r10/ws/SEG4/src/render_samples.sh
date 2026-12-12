#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
export TMPDIR="$PWD/cache" PYTHONDONTWRITEBYTECODE=1
"$B" -b SEG4-r3.blend --disable-autoexec -t 4 --python-exit-code 7 --python src/render.py > samples.log 2>&1
"$HOME/miniconda3/bin/python3" -B src/compare.py
