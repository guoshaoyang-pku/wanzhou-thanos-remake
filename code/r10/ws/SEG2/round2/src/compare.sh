#!/bin/bash
# top = source (local only), bottom = round2 render. Every 15 frames + per-shot key frames.
set -euo pipefail
cd "$(dirname "$0")/.."
SRC=../reference/frames; OUTD=reference/compare15; KD=reference/keyframes
mkdir -p $OUTD $KD
pair() { # f out label
  ffmpeg -nostdin -v error -y -i $SRC/f_$(printf %04d $1).png -i render/f_$(printf %04d $1).png \
    -filter_complex "[0]scale=640:360,drawtext=text='SOURCE f$1':x=8:y=8:fontsize=22:fontcolor=yellow[a];[1]scale=640:360,drawtext=text='R2 f$1 $3':x=8:y=8:fontsize=22:fontcolor=cyan[b];[a][b]vstack" "$2"
}
for f in $(seq 730 15 989); do pair $f $OUTD/c_$f.jpg ""; done
for kv in 731:S20 736:S20 741:S20 746:S20 765:S21 772:S21 783:S22 790:S22 800:S23 810:S23 820:S23 834:S23 843:S24 870:S25 900:S25 930:S25 970:B00; do
  f=${kv%%:*}; pair $f $KD/k_${f}_${kv##*:}.jpg ${kv##*:}; done
ffmpeg -nostdin -v error -y -pattern_type glob -i "$OUTD/c_*.jpg" -vf "scale=320:360,tile=6x3" -frames:v 1 reference/compare15_sheet.jpg
echo compare done
