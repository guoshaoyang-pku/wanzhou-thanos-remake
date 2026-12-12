#!/bin/bash
# SEG3 round2 full rebuild (run from anywhere). Writes only into round2/.
set -euo pipefail
cd "$(dirname "$0")/.."
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
"$B" -b ../SEG3-blocking.blend --disable-autoexec --python-exit-code 1 -P src/fix_cross.py -- "$PWD/SEG3-r2-fix.blend" > fix_cross.log 2>&1
"$B" -b SEG3-r2-fix.blend --disable-autoexec --python-exit-code 1 -P src/cam_r2.py -- --out "$PWD/SEG3-r2-cam.blend" > build.log 2>&1
"$B" -b SEG3-r2-cam.blend --disable-autoexec --python-exit-code 1 -P ../../../src/sword_bronze.py -- "$PWD/SEG3-r2.blend" > bronze.log 2>&1
rm -f SEG3-r2-cam.blend SEG3-r2-fix.blend
"$B" -b SEG3-r2.blend --disable-autoexec -P src/masks_r2.py > masks.log 2>&1
"$B" -b SEG3-r2.blend --disable-autoexec -t 2 -P src/audit_r2.py > geometry.log 2>&1
rm -rf frames && mkdir frames
"$B" -b SEG3-r2.blend --disable-autoexec -P ../../../src/render_seq.py -- "$PWD/frames" 960 540 12 > render.log 2>&1
/opt/homebrew/bin/ffmpeg -v error -y -framerate 30 -start_number 1384 -i frames/f_%04d.png -frames:v 499 -an -c:v libx264 -preset fast -crf 19 -pix_fmt yuv420p SEG3-r2-960x540.mp4
python3 src/motion_r2.py frames 3 motion.json
python3 src/compare.py
