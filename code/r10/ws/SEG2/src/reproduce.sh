#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
export TMPDIR="$PWD/cache" PYTHONDONTWRITEBYTECODE=1
mkdir -p cache witness reference/frames reference/masks render canary
shasum -a 256 -c input.render.sha
"$B" -b ../CLASH/round4/clash_R4_final.blend --disable-autoexec -t 2 --python-exit-code 7 --python src/probe.py
"$B" -b ../SHIELD/round4/SHIELD-r4.blend --disable-autoexec -t 2 --python-exit-code 7 --python src/probe.py
ffmpeg -nostdin -v error -y -i "$HOME/Downloads/video-replica-BV1cQCMzXET6-4K.mp4" -an -vf "select='between(round(t*30),729,990)',scale=480:270:flags=area" -fps_mode passthrough -start_number 729 reference/frames/f_%04d.png
ffmpeg -nostdin -v error -i "$HOME/Downloads/video-replica-BV1cQCMzXET6-4K.mp4" -an -vf "scale=480:270,select='gte(scene,0)',metadata=print:file=reference/scene_scores.txt" -t 33.1 -f null -
../CLASH/round2/cache/mask reference/frames reference/masks > witness/source_masks.jsonl
"$B" -b --factory-startup --disable-autoexec -t 2 --python-exit-code 7 --python src/source_analysis.py
"$B" -b ../SHIELD/round4/SHIELD-r4.blend --disable-autoexec -t 4 --python-exit-code 7 --python src/build.py
"$B" -b SEG2-blocking.blend --disable-autoexec -t 3 --python-exit-code 7 --python src/verify.py
cp witness/verify.json witness/verify_stage.json
cp witness/bake.json witness/bake_stage.json
"$B" -b SEG2-blocking.blend --disable-autoexec -t 4 --python-exit-code 7 --python src/refine.py
"$B" -b SEG2-final.blend --disable-autoexec -t 3 --python-exit-code 7 --python src/ground_patch.py
"$B" -b SEG2-final.blend --disable-autoexec -t 3 --python-exit-code 7 --python src/verify.py
"$B" -b SEG2-final.blend --disable-autoexec -t 4 --python-exit-code 7 --python src/render.py
ffmpeg -nostdin -v error -y -framerate 30 -start_number 730 -i render/f_%04d.png -frames:v 260 -an -c:v libx264 -threads 4 -preset fast -crf 17 -pix_fmt yuv420p -movflags +faststart SEG2-preview.mp4
"$B" -b --factory-startup --disable-autoexec -t 2 --python-exit-code 7 --python src/verify_encode.py
shasum -a 256 -c input.render.sha
