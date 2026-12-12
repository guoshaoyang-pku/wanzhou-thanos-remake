#!/bin/bash
# Pack each segment blend (images packed, library paths relative) into cloud/pack/<SEG>.blend
# usage: ./pack.sh [SEG ...]   (default: all in segs.txt). Re-packs only if source is newer.
set -e; cd "$(dirname "$0")"; C=$PWD; R=$(cd ..; pwd)
B=~/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender
mkdir -p pack logs
grep -v "^#" segs.txt | while read n f rest; do
  [ -z "$n" ] && continue; [ $# -gt 0 ] && [[ " $* " != *" $n "* ]] && continue
  if [ pack/$n.blend -nt $R/$f ] && [ -s pack/$n.deps ]; then echo "pack $n up-to-date"; continue; fi
  $B -b $R/$f --disable-autoexec --python-exit-code 3 --python src/pack_blend.py -- $C/pack/$n.blend $C/pack/$n.deps > logs/pack_$n.log 2>&1 || { echo "PACK FAIL $n (logs/pack_$n.log)"; exit 1; }
  echo "$R/$f" > pack/$n.src; grep -E 'PACK_(LIB|OK)' logs/pack_$n.log
done
