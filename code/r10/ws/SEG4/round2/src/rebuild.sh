#!/bin/bash
# SEG4 round2 rebuild; writes only into round2/.
set -euo pipefail
cd "$(dirname "$0")/.."
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
"$B" -b ../SEG4-r3.blend --disable-autoexec --python-exit-code 1 -P src/cam4_r2.py -- --out "$PWD/SEG4-r2-cam.blend" > build.log 2>&1
"$B" -b SEG4-r2-cam.blend --disable-autoexec --python-exit-code 1 -P ../../../src/sword_bronze.py -- "$PWD/SEG4-r2.blend" > bronze.log 2>&1
rm -f SEG4-r2-cam.blend SEG4-r2*.blend1
"$B" -b SEG4-r2.blend --disable-autoexec -P src/masks4_r2.py > masks.log 2>&1
rm -rf frames && mkdir frames
"$B" -b SEG4-r2.blend --disable-autoexec -P ../../../src/render_seq.py -- "$PWD/frames" 960 540 12 > render.log 2>&1
/opt/homebrew/bin/ffmpeg -v error -y -framerate 30 -start_number 1883 -i frames/f_%04d.png -frames:v 609 -an -c:v libx264 -preset fast -crf 19 -pix_fmt yuv420p SEG4-r2-960x540.mp4
python3 src/motion4.py
python3 src/compare.py
