#!/bin/bash
# Renders orig / A / A+B stills (1920x1080, 64 spp EEVEE) for the three representative shots.
cd "$(dirname "$0")/.."; B=~/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender
R=../..
run() { # tag blend frame
  for v in ${VARIANTS:-orig A AB}; do
    nice -n 10 $B -b "$2" --disable-autoexec --python-exit-code 1 --python src/render_variant.py -- $v $3 $PWD/renders/$1_$v.png 1920 1080 64 > logs/render_$1_$v.log 2>&1
    echo "$1 $v exit $?"
  done
}
run A3_f200 $R/ws/LOOK/round3/A3_round3.blend 47 &
run SHIELD_f1052 $R/ws/ENV14/shield/round2/SHIELD_env.blend 1052 &
run SEG3_f1535 $R/merge/seg3_envfx/seg3_envfx.blend 1535 &
wait
