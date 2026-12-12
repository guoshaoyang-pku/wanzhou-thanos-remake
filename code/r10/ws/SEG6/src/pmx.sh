#!/bin/bash
# isolated prefs (own ws dir), project's pinned mmd_tools; autoexec disabled
set -euo pipefail
W=/Users/guoshaoyang/Desktop/workdir/Ideas/wanzhou-thanos-remake/r10/ws/SEG6; P=/Users/guoshaoyang/Desktop/workdir/video-replica-BV1cQCMzXET6
mkdir -p $W/work/prefs
BLENDER_USER_CONFIG=$W/work/prefs BLENDER_USER_SCRIPTS=$P/src/pmx/blender-scripts BLENDER_USER_EXTENSIONS=$P/src/pmx/extensions \
 $P/toolchain/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec -t 4 --python-exit-code 13 --python $W/src/import_pmx.py -- "$@"
