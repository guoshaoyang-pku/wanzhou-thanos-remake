#!/bin/bash
# Remote-build single-frame preview (Lor 2026-12-10). Same result as preview.sh, but the build_look step
# (incl. its calibration renders) runs on an idle remote 5090 instead of the overloaded Mac.
# usage: rollout/src/preview_remote.sh SEG f1,f2,...      -> rollout/preview/<SEG>/f_NNNN.png
# Packs the raw input once (cached until the input changes), syncs scripts/overrides each call.
set -e; export PATH=/opt/homebrew/bin:$PATH
cd "$(dirname "$0")/.."; ROLL=$PWD; R10=$(cd ../../..; pwd); ROOT=$HOME/Desktop/workdir
B=~/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender
TAG=$1; FR=$2; [ -n "$TAG" ] && [ -n "$FR" ] || { echo "usage: $0 SEG f1,f2,..."; exit 2; }
IN=$(awk -v t=$TAG '$1==t{print $2}' src/inputs.txt); [ -n "$IN" ] || { echo "unknown SEG $TAG"; exit 2; }
OUTD=${PVDIR:-preview/$TAG}; mkdir -p $OUTD logs cloud/pack
P=cloud/pack/${TAG}_in.blend
if [ ! -f $P ] || [ $R10/$IN -nt $P ]; then
  echo "[1/4] pack input $IN"
  $B -b $R10/$IN --disable-autoexec --python-exit-code 3 --python cloud/src/pack_blend.py -- $ROLL/$P $ROLL/cloud/pack/${TAG}_in.deps > logs/rpv_pack_$TAG.log 2>&1
fi
# choose an idle GPU (util<10%, mem<4GB) on the fast hosts
HOST=""; GPU=""
for h in $(grep -v '^#' cloud/hosts.txt | awk '$3=="fast"{print $1}' | sort -R); do
  g=$(ssh -n -o BatchMode=yes -o ConnectTimeout=8 $h "nvidia-smi --query-gpu=index,utilization.gpu,memory.used --format=csv,noheader,nounits" 2>/dev/null | \
      awk -F', ' '$2<10 && $3<4000{print $1}' | sort -R | head -1)
  [ -n "$g" ] && { HOST=$h; GPU=$g; break; }
done
[ -n "$HOST" ] || { echo "no idle GPU right now"; exit 3; }
RR=$(awk -v h=$HOST '$1==h{print $2}' cloud/hosts.txt)
echo "[2/4] sync to $HOST (gpu $GPU)"
REL=${ROLL#$ROOT/}; R10REL=${R10#$ROOT/}; LIST=$(mktemp)
{ echo "$REL/$P"; for f in src/*.py src/*.txt overrides/*.json; do [ -f "$f" ] && echo "$REL/$f"; done
  for f in $R10/src/*.py; do echo "$R10REL/src/$(basename $f)"; done
  grep -v '^$' cloud/pack/${TAG}_in.deps | sed "s#^$ROOT/##"; } | sort -u > $LIST
ssh -n -o BatchMode=yes $HOST "mkdir -p $RR/proj $RR/tmp $RR/rpv"
rsync -a --files-from=$LIST $ROOT/ $HOST:$RR/proj/; rm -f $LIST
RUN=rpv_${TAG}_$(date +%m%d%H%M%S); RB=$RR/blender-4.5.17-linux-x64/blender
echo "[3/4] remote build + render $FR"
ssh -o BatchMode=yes $HOST "cd $RR/proj/$REL && export TMPDIR=$RR/tmp CUDA_VISIBLE_DEVICES=$GPU && \
  nice -n 19 $RB -b $P --disable-autoexec --python-exit-code 1 --python src/build_look.py -- $TAG $RR/rpv/$RUN.blend --only-frames $FR > $RR/rpv/$RUN.build.log 2>&1; \
  grep -q BUILD_OK $RR/rpv/$RUN.build.log && nice -n 19 $RB -b $RR/rpv/$RUN.blend --disable-autoexec --python cloud/src/render_chunk.py -- $RR/rpv/$RUN 1920 1080 64 $FR > $RR/rpv/$RUN.render.log 2>&1; \
  tail -2 $RR/rpv/$RUN.build.log | grep -o 'BUILD_OK.*'" || true
echo "[4/4] fetch"
scp -q "$HOST:$RR/rpv/$RUN/*.png" $OUTD/ 2>/dev/null || { echo "no frames; logs: $HOST:$RR/rpv/$RUN.*.log"; scp -q $HOST:$RR/rpv/$RUN.build.log logs/ 2>/dev/null; exit 1; }
scp -q $HOST:$RR/rpv/$RUN.json preview/${TAG}_pv.json 2>/dev/null || true
ls $OUTD/
