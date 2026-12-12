B=~/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender
$B -b SEG4-r3.blend --disable-autoexec --python-exit-code 1 -P src/cam4_r3.py -- --only C11 --out "$PWD/SEG4-r3-cam2.blend" > cam3.log 2>&1 && mv SEG4-r3-cam2.blend SEG4-r3.blend
$B -b SEG4-r3.blend --disable-autoexec -P src/masks4_r3.py > masks.log 2>&1
$B -b SEG4-r3.blend --disable-autoexec -s 2302 -e 2402 -P ../../../src/render_seq.py -- "$PWD/frames" 960 540 12 > render_2269.log 2>&1
/opt/homebrew/bin/ffmpeg -v error -y -framerate 30 -start_number 1883 -i frames/f_%04d.png -frames:v 609 -an -c:v libx264 -preset fast -crf 19 -pix_fmt yuv420p SEG4-r3-960x540.mp4
python3 src/motion4.py > motion.log 2>&1
python3 src/compare.py > compare.log 2>&1
COLS=4 CAND=$PWD/frames python3 src/gridsrc.py tmp/c11.jpg 2303 2310 2318 2326 2330 2345
echo CFIN
