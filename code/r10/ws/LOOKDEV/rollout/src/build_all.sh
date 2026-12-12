#!/bin/bash
# Build <TAG>_look.blend for every input in src/inputs.txt (or the TAGs given), 3 in parallel.
cd "$(dirname "$0")/.."; R=$(cd ../../..; pwd); export B=~/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender R
grep -v '^#' src/inputs.txt | while read t f; do [ $# -gt 0 ] && [[ " $* " != *" $t "* ]] && continue; echo "$t $f"; done | \
  xargs -P 4 -L 1 bash -c 'nice -n 5 $B -b $R/$1 --disable-autoexec --python-exit-code 1 --python src/build_look.py -- $0 $PWD/$0_look.blend > logs/build_$0.log 2>&1; echo "$0 exit $? $(grep -o "BUILD_OK.*" logs/build_$0.log)"'
