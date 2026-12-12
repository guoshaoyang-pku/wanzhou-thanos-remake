#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
B=~/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender
V=${1:-v1}
for a in A1 A2 A3 A4; do
  rm -rf renders/$V/$a; mkdir -p renders/$V/$a
  /usr/bin/time -p $B -b blend/${a}_r10${V}.blend --python src/render_seq.py -- $PWD/renders/$V/$a 960 540 12 > renders/$V/$a.log 2>&1
  echo "$a done $(ls renders/$V/$a | wc -l) frames"
done
ffmpeg -v error -y $(for a in A1 A2 A3 A4; do echo -framerate 30 -i renders/$V/$a/f_%04d.png; done) \
  -filter_complex "[0][1][2][3]concat=n=4:v=1:a=0[v]" -map "[v]" -c:v libx264 -crf 16 -pix_fmt yuv420p renders/$V/R10${V}-0-11s-video.mp4
ffmpeg -v error -y -i renders/$V/R10${V}-0-11s-video.mp4 -i ~/Downloads/video-replica-BV1cQCMzXET6-4K.mp4 -map 0:v -map 1:a -c:v copy -c:a aac -shortest renders/$V/R10${V}-0-11s-internal-srcaudio.mp4
echo ALL_DONE
