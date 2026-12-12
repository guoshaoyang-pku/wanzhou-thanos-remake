#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
export TMPDIR="$PWD/cache" PYTHONDONTWRITEBYTECODE=1
mkdir -p reference/compare candidate_low candidate_masks
ffmpeg -nostdin -v error -y -i SEG1-R10-960x540.mp4 -vf scale=480:270:flags=area -start_number 332 candidate_low/f_%04d.png
../CLASH/round2/cache/mask candidate_low candidate_masks > witness/candidate_masks.jsonl
ffmpeg -nostdin -v error -i SEG1-R10-960x540.mp4 -vf "scale=480:270,select='gte(scene,0)',metadata=print:file=witness/scene-candidate.txt" -an -f null -
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
"$B" -b -t 2 --python-exit-code 1 --python src/compare.py > witness/compare.log 2>&1
for f in 332 345 347 358 362 363 371 376 384 397 404 405 410 423 427 436 449 457 462 475 486; do
 n=$(printf '%04d' "$f")
 ffmpeg -nostdin -v error -y -i reference/f_$n.jpg -i render/f_$n.png -filter_complex '[0:v][1:v]vstack=inputs=2' -frames:v 1 reference/compare/R3_f_$n.jpg
done
