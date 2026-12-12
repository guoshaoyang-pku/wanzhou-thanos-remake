#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
mkdir -p renders reference compare
"$B" -b --factory-startup --python-exit-code 1 --python src/rig.py > build.log 2>&1
"$B" -b --factory-startup --python-exit-code 1 --python src/qa_follow.py > follow.log 2>&1
"$B" -b --factory-startup --python-exit-code 1 --python src/edge_audit.py > edge.log 2>&1
"$B" -b --factory-startup --python-exit-code 1 --python src/qa_face.py > face.log 2>&1
# Reference used ONLY for local comparisons. Not loaded into any .blend.
R="$HOME/Downloads/video-replica-BV1cQCMzXET6-4K.mp4"
for f in 0 60 248 1000; do
  range=$(python3 -c "f=$f; print(f'{f/30-.00015:.8f},{f/30+.00015:.8f}')")
  ffmpeg -nostdin -hide_banner -loglevel info -y -i "$R" -vf "select='between(t,$range)',showinfo,scale=960:540:flags=lanczos" -frames:v 1 "reference/f${f}.png" 2>"reference/f${f}_pts.log"
  ffmpeg -nostdin -v error -y -i "reference/f${f}.png" -i "renders/f${f}.png" -filter_complex hstack -frames:v 1 "compare/f${f}.png"
done
