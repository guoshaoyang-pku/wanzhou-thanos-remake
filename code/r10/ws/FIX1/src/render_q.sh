#!/bin/bash
# usage: render_q.sh blend outdir f0 f1  (960x540 12spp, logs next to outdir)
B=~/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender
S=$(cd "$(dirname "$0")" && pwd)
$B -b "$1" --disable-autoexec -t 8 --python $S/render_range.py -- "$2" 960 540 12 $3 $4 > "$2.log" 2>&1
echo "RENDER_DONE $2 $(ls "$2" | wc -l)"
