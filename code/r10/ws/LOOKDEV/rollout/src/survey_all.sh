#!/bin/bash
cd "$(dirname "$0")/.."; R=$(cd ../../..; pwd); B=~/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender
grep -v '^#' src/inputs.txt | xargs -P 4 -L 1 bash -c 'nice -n 10 '$B' -b '$R'/$1 --disable-autoexec --python src/shots.py > logs/shots_$0.log 2>&1; echo "$0 $(grep -o "\"n\": [0-9]*" logs/shots_$0.log)"'
