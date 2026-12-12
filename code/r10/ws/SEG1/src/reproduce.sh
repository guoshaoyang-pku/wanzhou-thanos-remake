#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
export TMPDIR="$PWD/cache" PYTHONDONTWRITEBYTECODE=1
P="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6"
S="$HOME/Downloads/video-replica-BV1cQCMzXET6-4K.mp4"
B="$P/toolchain/Blender.app/Contents/MacOS/Blender"
mkdir -p reference/png reference/masks witness cache render canary
ffmpeg -nostdin -v error -y -i "$S" -vf "select='between(round(t*30),331,487)',scale=960:540:flags=area" -fps_mode passthrough -start_number 331 reference/f_%04d.jpg
ffmpeg -nostdin -v error -y -i "$S" -vf "select='between(round(t*30),331,487)',scale=480:270:flags=area" -fps_mode passthrough -start_number 331 reference/png/f_%04d.png
../CLASH/round2/cache/mask reference/png reference/masks > witness/source_masks.jsonl
ffmpeg -nostdin -v error -i "$S" -vf "select='between(round(t*30),331,487)',scale=480:270,select='gte(scene,0)',metadata=print:file=witness/scene-source.txt" -an -f null -
"$B" -b -t 2 --python-exit-code 1 --python src/measure.py > witness/source_phase.log 2>&1
"$B" -b "$P/outputs/hd_dialogue_emphasis_v3.blend" -t 4 --python-exit-code 1 --python src/build.py > witness/build-linked.log 2>&1
"$B" -b SEG1-R10-linked.blend -t 4 --python-exit-code 1 --python src/refine.py -- pilot > witness/sword_pilot_linked.log 2>&1
"$B" -b SEG1-R10-linked.blend -t 4 --python-exit-code 1 --python src/refine.py -- all > witness/refine.log 2>&1
"$B" -b SEG1-R10-final.blend -t 4 --python-exit-code 1 --python src/r2_camera.py > witness/r2_camera.log 2>&1
"$B" -b SEG1-R10-r2.blend -t 4 --python-exit-code 1 --python src/r3_finish.py > witness/r3.log 2>&1
"$B" -b SEG1-R10-r3.blend -t 4 --python-exit-code 1 --python src/render.py -- canary > witness/canary-r3.log 2>&1
"$B" -b SEG1-R10-r3.blend -t 2 --python-exit-code 1 --python src/verify.py > witness/verify-r3.log 2>&1
"$B" -b SEG1-R10-r3.blend -t 4 --python-exit-code 1 --python src/render.py -- full > witness/render.log 2>&1
ffmpeg -nostdin -v error -y -framerate 30 -start_number 332 -i render/f_%04d.png -frames:v 155 -an -c:v libx264 -threads 4 -preset fast -crf 17 -pix_fmt yuv420p -movflags +faststart SEG1-R10-960x540.mp4
ffprobe -v error -count_frames -show_entries stream=width,height,r_frame_rate,nb_read_frames,duration -of json SEG1-R10-960x540.mp4 > witness/video.json
bash src/compare.sh > witness/compare-sh.log 2>&1
