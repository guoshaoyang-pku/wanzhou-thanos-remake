#!/bin/bash
# SEG4 round3 rebuild - the exact sequence that produced SEG4-r3.blend (reads ../round2/SEG4-r2.blend, writes only round3/).
# The anim passes are incremental (--only / --frames re-key just that shot or frame range on top of the previous blend).
set -euo pipefail
cd "$(dirname "$0")/.."
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
A="--disable-autoexec --python-exit-code 1 -P src/anim_r3.py --"
"$B" -b ../round2/SEG4-r2.blend $A --out SEG4-r3-anim.blend          > anim.log 2>&1      # C02 C04 C08 C09 C11 C12-14 + FX
"$B" -b SEG4-r3-anim.blend  $A --only C09 --out SEG4-r3-anim2.blend   > anim_c09.log 2>&1  # contact frames with deterministic resolver order
"$B" -b SEG4-r3-anim2.blend $A --only C11 --frames 2329-2331 --out SEG4-r3-anim3.blend > anim_p1.log 2>&1
"$B" -b SEG4-r3-anim3.blend $A --only C12 --frames 2403-2447 --out SEG4-r3-anim4.blend > anim_p2.log 2>&1
"$B" -b SEG4-r3-anim4.blend $A --only C04,C12 --frames 2004-2040 --out SEG4-r3-anim5.blend > anim_p3.log 2>&1
"$B" -b SEG4-r3-anim5.blend $A --only C12 --frames 2460-2491 --out SEG4-r3-anim6.blend > anim_p4.log 2>&1
"$B" -b SEG4-r3-anim6.blend $A --only C11 --out SEG4-r3-anim7.blend   > anim_p5.log 2>&1  # charge axis (1,.85), wide lunge
"$B" -b SEG4-r3-anim7.blend $A --only C12 --out SEG4-r3-anim8.blend   > anim_p6.log 2>&1  # tumble angle, C14 Lindverne
"$B" -b SEG4-r3-anim8.blend $A --only C12 --frames 2460-2491 --out SEG4-r3-anim9.blend > anim_p7.log 2>&1  # C14 Thanos placement
"$B" -b SEG4-r3-anim9.blend $A --only C08 --frames 2190-2212 --out SEG4-r3-anim10.blend > anim_p8.log 2>&1  # plunge blade clear of Thanos
"$B" -b SEG4-r3-anim10.blend --disable-autoexec --python-exit-code 1 -P src/cam4_r3.py -- --out "$PWD/SEG4-r3-cam.blend" > cam.log 2>&1
"$B" -b SEG4-r3-cam.blend --disable-autoexec --python-exit-code 1 -P ../../../src/sword_bronze.py -- "$PWD/SEG4-r3.blend" > bronze.log 2>&1
# (the delivered blend got its C04/C10/C11 cameras from later --only re-runs of cam4_r3.py on SEG4-r3.blend;
#  cam4_r3.py now holds those final specs with explicit directions, so the single pass above gives the same anchors)
"$B" -b SEG4-r3.blend --disable-autoexec -P src/masks4_r3.py > masks.log 2>&1
"$B" -b SEG4-r3.blend --disable-autoexec -t 2 -P src/qa4.py > geometry_qa.log 2>&1; python3 src/qa_summary.py
rm -rf frames && mkdir frames
"$B" -b SEG4-r3.blend --disable-autoexec -P ../../../src/render_seq.py -- "$PWD/frames" 960 540 12 > render.log 2>&1
/opt/homebrew/bin/ffmpeg -v error -y -framerate 30 -start_number 1883 -i frames/f_%04d.png -frames:v 609 -an -c:v libx264 -preset fast -crf 19 -pix_fmt yuv420p SEG4-r3-960x540.mp4
python3 src/motion4.py
python3 src/compare.py
