#!/bin/bash
set -euo pipefail
W="$(cd "$(dirname "$0")/.." && pwd)"
R="$(cd "$W/../../../.." && pwd)"
P="$R/r10/ws/LOOK/round2"
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
export PATH="$HOME/miniconda3/bin:/opt/homebrew/bin:$PATH"
cd "$R"
"$B" -b "$W/A3_round3.blend" --disable-autoexec -t 4 --python-exit-code 1 --python r10/src/render_seq.py -- "$W/render/A3" 960 540 12 > "$W/logs/A3-render.log" 2>&1
echo "A3 rendered $(find "$W/render/A3" -name 'f_*.png' | wc -l)"
ffmpeg -v error -y -framerate 30 -i "$W/render/A3/f_%04d.png" -c:v libx264 -crf 16 -pix_fmt yuv420p "$W/segments/A3.mp4"
# Preserve original encoded A1/A4 and the accepted R2 A2.
ffmpeg -v error -y -i r10/renders/v3/R10v3-0-11s-video.mp4 -map 0:v -c copy -f segment -segment_frames 106,154,229 -reset_timestamps 1 "$W/segments/old_%d.mp4"
printf "file '%s'\n" "$W/segments/old_0.mp4" "$P/segments/A2.mp4" "$W/segments/A3.mp4" "$W/segments/old_3.mp4" > "$W/segments/join.txt"
ffmpeg -v error -y -f concat -safe 0 -i "$W/segments/join.txt" -map 0:v -c copy "$W/LOOK-round3-0-11s.mp4"
python3 -B r10/src/verify_timing.py "$W/LOOK-round3-0-11s.mp4" LOOK-round3 > "$W/logs/timing.json"
cat "$W/logs/timing.json"
ffprobe -v error -select_streams v:0 -show_entries stream=width,height,nb_frames,r_frame_rate,duration,start_time -of json "$W/LOOK-round3-0-11s.mp4" > "$W/logs/ffprobe.json"
for k in old r2 r3; do
 case "$k" in old) p=r10/renders/v3/R10v3-0-11s-video.mp4;; r2) p="$P/LOOK-round2-0-11s.mp4";; r3) p="$W/LOOK-round3-0-11s.mp4";; esac
 ffmpeg -v error -i "$p" -map 0:v -f framemd5 - > "$W/logs/$k-framemd5.txt"
done
python3 -B - "$W" <<'PY'
from pathlib import Path
import sys,json
w=Path(sys.argv[1])
def hashes(p):return [l.rsplit(',',1)[-1].strip() for l in p.read_text().splitlines() if l and not l.startswith('#')]
a,b,c=[hashes(w/f'logs/{k}-framemd5.txt') for k in ['old','r2','r3']]
v={'frames':[len(a),len(b),len(c)],'A1_identical':sum(a[i]==c[i] for i in range(106)),'A2_identical':sum(b[i]==c[i] for i in range(106,154)),'A4_identical':sum(a[i]==c[i] for i in range(229,332))}
print(v);(w/'logs/decoded-preservation.json').write_text(json.dumps(v))
PY
shasum -a 256 "$P/A3_round2.blend" "$P/LOOK-round2-0-11s.mp4" r10/blend/A3_r10v3.blend r10/renders/v3/R10v3-0-11s-video.mp4 > "$W/logs/input-sha-final.txt"
cmp "$W/logs/input-sha-before.txt" "$W/logs/input-sha-final.txt"
echo INPUT_UNCHANGED
