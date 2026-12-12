#!/bin/bash
set -euo pipefail
W="$(cd "$(dirname "$0")/.." && pwd)"
R="$(cd "$W/../../../.." && pwd)"
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
export PATH="$HOME/miniconda3/bin:/opt/homebrew/bin:$PATH"
cd "$R"
for a in A2 A3; do
 "$B" -b "$W/${a}_round2.blend" --disable-autoexec -t 4 --python-exit-code 1 --python r10/src/render_seq.py -- "$W/render/$a" 960 540 12 > "$W/logs/$a-render.log" 2>&1
 echo "$a rendered $(find "$W/render/$a" -name 'f_*.png' | wc -l)"
 ffmpeg -v error -y -framerate 30 -i "$W/render/$a/f_%04d.png" -c:v libx264 -crf 16 -pix_fmt yuv420p "$W/segments/$a.mp4"
done
# Exact R10v3 A1 and A4 original encoded segments. No original reference pixels used.
ffmpeg -v error -y -i r10/renders/v3/R10v3-0-11s-video.mp4 -map 0:v -c copy -f segment -segment_frames 106,154,229 -reset_timestamps 1 "$W/segments/old_%d.mp4"
printf "file '%s'\n" "$W/segments/old_0.mp4" "$W/segments/A2.mp4" "$W/segments/A3.mp4" "$W/segments/old_3.mp4" > "$W/segments/join.txt"
ffmpeg -v error -y -f concat -safe 0 -i "$W/segments/join.txt" -map 0:v -c copy "$W/LOOK-round2-0-11s.mp4"
python3 -B r10/src/verify_timing.py "$W/LOOK-round2-0-11s.mp4" LOOK-round2 > "$W/logs/timing-round2.json"
cat "$W/logs/timing-round2.json"
python3 -B "$W/src/measure.py" render > "$W/logs/roi-summary.txt"
ffprobe -v error -select_streams v:0 -show_entries stream=width,height,nb_frames,r_frame_rate,duration,start_time -of json "$W/LOOK-round2-0-11s.mp4" > "$W/logs/ffprobe.json"
for p in r10/renders/v3/R10v3-0-11s-video.mp4 "$W/LOOK-round2-0-11s.mp4"; do
 k=old; [[ "$p" = "$W/"* ]] && k=new
 ffmpeg -v error -i "$p" -map 0:v -f framemd5 - > "$W/logs/$k-framemd5.txt"
done
python3 -B - "$W" <<'PY'
from pathlib import Path
import sys,json
w=Path(sys.argv[1])
def hashes(p):return [l.rsplit(',',1)[-1].strip() for l in p.read_text().splitlines() if l and not l.startswith('#')]
a=hashes(w/'logs/old-framemd5.txt');b=hashes(w/'logs/new-framemd5.txt')
v={'frames':[len(a),len(b)],'A1_identical':sum(a[i]==b[i] for i in range(106)),'A4_identical':sum(a[i]==b[i] for i in range(229,332))}
print(v);(w/'logs/decoded-preservation.json').write_text(json.dumps(v))
PY
shasum -a 256 r10/ws/LOOK/A2_look.blend r10/ws/LOOK/A3_look_v3.blend r10/blend/A2_r10v3.blend r10/blend/A3_r10v3.blend > "$W/logs/input-sha-final.txt"
cmp "$W/logs/input-sha-before.txt" "$W/logs/input-sha-final.txt"
echo INPUT_UNCHANGED
