#!/bin/bash
# full SEG6 rebuild: father asset -> scene blend -> sample frames
set -e
W=/Users/guoshaoyang/Desktop/workdir/Ideas/wanzhou-thanos-remake/r10/ws/SEG6; cd $W
B=/Users/guoshaoyang/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender
OUT=${1:-$W/SEG6.blend}
[ -f assets/father.blend ] || $B -b ../TITAN/round2/TITAN_rigged.blend --python src/father_build.py -- $W/assets/father.blend
$B -b --factory-startup --python src/build.py -- $OUT
B=/Users/guoshaoyang/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender; $B -b $OUT --python src/camera_drift.py
