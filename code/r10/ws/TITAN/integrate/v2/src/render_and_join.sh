#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
R10="$(cd ../../../.. && pwd)"
mkdir -p renders/A1 renders/A4 qa compare reference
for shot in A1 A4; do
 "$B" -b "$PWD/${shot}_titan.blend" --python-exit-code 1 --python "$R10/src/render_seq.py" -- "$PWD/renders/$shot" 960 540 12 > "qa/${shot}_render.log" 2>&1
 echo "$shot complete $(find "renders/$shot" -name 'f_*.png' | wc -l) frames"
done
python3 - <<'PY'
from pathlib import Path
import struct
for s,n in [('A1',106),('A4',103)]:
 p=Path('renders')/s
 files=sorted(p.glob('f_*.png'))
 assert [x.name for x in files]==[f'f_{k:04d}.png' for k in range(1,n+1)],s
 assert all(struct.unpack('>II',x.read_bytes()[16:24])==(960,540) for x in files),s
print('SEQUENCES_OK')
PY
ffmpeg -nostdin -v error -y -framerate 30 -start_number 1 -i renders/A1/f_%04d.png -i "$R10/ws/LOOK/LOOK-v3-0-11s.mp4" -framerate 30 -start_number 1 -i renders/A4/f_%04d.png -filter_complex '[0:v]trim=end_frame=106,setpts=PTS-STARTPTS,format=yuv420p[a];[1:v]trim=start_frame=106:end_frame=229,setpts=PTS-STARTPTS,format=yuv420p[b];[2:v]trim=end_frame=103,setpts=PTS-STARTPTS,format=yuv420p[c];[a][b][c]concat=n=3:v=1:a=0[v]' -map '[v]' -c:v libx264 -crf 16 -pix_fmt yuv420p -r 30 -frames:v 332 OPEN-0-11s.mp4
"$HOME/miniconda3/bin/python3" "$R10/src/verify_timing.py" OPEN-0-11s.mp4 TITAN-R10-open-v2 > qa/timing.json
cat qa/timing.json
ffprobe -v error -show_entries stream=width,height,r_frame_rate,nb_frames,duration -of json OPEN-0-11s.mp4 >qa/ffprobe.json
cat qa/ffprobe.json
# use frame-index based selection on the two independently confirmed 30fps streams, then stack locally
ffmpeg -nostdin -v error -y -i "$HOME/Downloads/video-replica-BV1cQCMzXET6-4K.mp4" -i OPEN-0-11s.mp4 -filter_complex "[0:v]trim=end_frame=332,select='not(mod(n,12))',scale=960:540:flags=lanczos,setpts=N/(30*TB)[r];[1:v]select='not(mod(n,12))',setpts=N/(30*TB)[v];[r][v]vstack=inputs=2" -frames:v 28 -fps_mode passthrough compare/step12_%03d.png
echo "COMPARE_COUNT $(find compare -name 'step12_*.png' | wc -l)"
