#!/bin/bash
# render full segment (r10/src/render_seq.py, 960x540 12spp), encode mp4, compare plates, speed + verify
set -e
W=/Users/guoshaoyang/Desktop/workdir/Ideas/wanzhou-thanos-remake/r10/ws/SEG6; cd $W
B=/Users/guoshaoyang/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender
rm -rf frames; mkdir -p frames
$B -b SEG6.blend --python ../../src/render_seq.py -- $W/frames 960 540 12 > work/render_full.log 2>&1 || echo "blender exit $? (check frames; exit-time OIIO crash is known)"
for f in frames/f_*.png; do n=${f#frames/f_}; mv "$f" "frames/f$n"; done
ls frames | wc -l
ffmpeg -v error -y -framerate 30 -start_number 2980 -i frames/f%04d.png -c:v libx264 -pix_fmt yuv420p -crf 18 -r 30 SEG6-960x540.mp4
# every 15 frames + shot key frames
F=$(python3 -c "print(' '.join(str(x) for x in range(2980,3382,15)))")
K="3000 3060 3100 3135 3215 3320"
python3 src/compare.py frames compare $F $K
python3 src/speed.py frames work/speed.json
$B -b SEG6.blend --python src/verify.py -- $W/work/verify.json 1 > work/verify.log 2>&1 || true
