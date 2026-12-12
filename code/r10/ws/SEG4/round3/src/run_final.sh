B=~/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender
rm -rf frames && mkdir frames
$B -b SEG4-r3.blend --disable-autoexec -P ../../../src/render_seq.py -- "$PWD/frames" 960 540 12 > render.log 2>&1
/opt/homebrew/bin/ffmpeg -v error -y -framerate 30 -start_number 1883 -i frames/f_%04d.png -frames:v 609 -an -c:v libx264 -preset fast -crf 19 -pix_fmt yuv420p SEG4-r3-960x540.mp4
python3 src/motion4.py > motion.log 2>&1
python3 src/compare.py > compare.log 2>&1
echo RFIN
