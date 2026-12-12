#!/bin/bash
# round2: father look only. Rebuild father (r2 script) -> relink SEG6.blend -> full render -> mp4 -> plates
set -e
W=/Users/guoshaoyang/Desktop/workdir/Ideas/wanzhou-thanos-remake/r10/ws/SEG6; R=$W/round2; cd $W
B=/Users/guoshaoyang/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender
$B -b ../TITAN/round2/TITAN_rigged.blend --python $R/src/father_build_r2.py -- $R/assets/father.blend
$B -b SEG6.blend --python $R/src/relink.py -- $R/SEG6.blend $R/assets/father.blend
rm -rf $R/frames; mkdir -p $R/frames
$B -b $R/SEG6.blend --python ../../src/render_seq.py -- $R/frames 960 540 12 > $R/render.log 2>&1 || echo "blender exit $?"
for f in $R/frames/f_*.png; do n=${f##*/f_}; mv "$f" "$R/frames/f$n"; done
ffmpeg -v error -y -framerate 30 -start_number 2980 -i $R/frames/f%04d.png -c:v libx264 -pix_fmt yuv420p -crf 18 -r 30 $R/SEG6-960x540.mp4
F=$(python3 -c "print(' '.join(str(x) for x in range(2980,3382,15)))")
python3 src/compare.py $R/frames $R/compare $F 3000 3060 3100 3135 3215 3320
