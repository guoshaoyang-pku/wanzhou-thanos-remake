#!/bin/bash
# full round-2 pipeline (after cache/stage1.blend exists; see REPORT for stage0/1 commands)
cd "$(dirname "$0")/.."
B=~/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender
export TMPDIR=$PWD/cache
$B -b cache/stage1.blend --disable-autoexec -t 4 --python-exit-code 7 --python src/r2_build.py -- $PWD/SEG2-r2.blend > witness/build_r2.log 2>&1; echo BUILD $?
$B -b SEG2-r2.blend --disable-autoexec -t 4 --python-exit-code 7 --python src/r2_verify.py > witness/verify_r2.log 2>&1; echo VERIFY $?
