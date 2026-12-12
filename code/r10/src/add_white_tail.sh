#!/bin/bash
# usage: add_white_tail.sh video_in.mp4 out.mp4 [tail_seconds=2]
# Appends a pure-white tail (like the source's white-out after the snap) and lays the R10 mix (source audio + SFX)
# under the whole thing, so the original BGM keeps playing over the white screen, with a short fade at the very end.
set -e; export PATH=/opt/homebrew/bin:$PATH
IN=$1; OUT=$2; T=${3:-2}; R=$(cd "$(dirname "$0")/.." && pwd)
W=$(ffprobe -v error -select_streams v -show_entries stream=width -of csv=p=0 $IN); H=$(ffprobe -v error -select_streams v -show_entries stream=height -of csv=p=0 $IN)
N=$(ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 $IN)
END=$((N + T*30))
python3 $R/src/audio_mix.py $R/audio/R10-mix-tail.wav $END
D=$(python3 -c "print($END/30)"); FO=$(python3 -c "print($END/30-0.6)")
ffmpeg -v error -y -i $IN -f lavfi -t $T -i "color=c=white:s=${W}x${H}:r=30" -i $R/audio/R10-mix-tail.wav \
  -filter_complex "[0:v]setsar=1,fps=30[a];[1:v]setsar=1,format=yuv420p[b];[a][b]concat=n=2:v=1:a=0[v];[2:a]afade=t=out:st=$FO:d=0.6[au]" \
  -map "[v]" -map "[au]" -c:v libx264 -crf 16 -pix_fmt yuv420p -c:a aac -b:a 256k -t $D $OUT
echo "WHITE_TAIL $OUT frames=$END"
