#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export TMPDIR="$PWD/" PYTHONDONTWRITEBYTECODE=1
BL="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
PY="$HOME/miniconda3/bin/python"
mkdir -p ref samples frames compare
if [ "$(find ref -maxdepth 1 -name 'f*.jpg' | wc -l | tr -d ' ')" != 488 ]; then
  ffmpeg -v info -ss 82.95 -copyts -i "$HOME/Downloads/video-replica-BV1cQCMzXET6-4K.mp4" -an -vf "select='between(t,83.0665,99.3329)',scale=480:270,select='gte(scene,0)',metadata=print:file=ref/scene.txt,showinfo" -fps_mode passthrough -start_number 2492 -q:v 4 ref/f%04d.jpg > ref/extract.log 2>&1
fi
"$PY" -B src/analyze.py
"$BL" -b -Y -t 4 ../SHIELD/round4/SHIELD-r4.blend --python-exit-code 1 -P src/build.py > build.log 2>&1
"$BL" -b -Y -t 4 SEG5-r1.blend --python-exit-code 1 -P src/refine.py > refine.log 2>&1
"$BL" -b -Y -t 4 SEG5-r2.blend --python-exit-code 1 -P src/camera_fit.py > camera-fit.log 2>&1
"$BL" -b -Y -t 4 SEG5-r3.blend --python-exit-code 1 -P src/finalize.py > finalize.log 2>&1
"$BL" -b -Y -t 4 SEG5-r4.blend --python-exit-code 1 -P src/render.py -- sample > sample-r4.log 2>&1
# Inspect samples before full render in a new environment; R4 is a blocking candidate, NOT accepted.
bash src/full.sh
"$BL" -b -Y -t 3 SEG5-r4.blend --python-exit-code 1 -P src/audit_geometry.py > geometry.log 2>&1
"$PY" -B src/verify.py > verify.log
