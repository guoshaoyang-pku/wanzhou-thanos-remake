#!/bin/bash
# Single-frame remote preview of one segment with its current overrides.
# usage: rollout/src/preview.sh SEG f1,f2,...       e.g.  src/preview.sh SEG3 1500,1535
#   1) builds only the shots containing those frames (Mac, build_look.py --only-frames, overrides/<SEG>.json applied)
#   2) packs it, uploads just that blend + its libraries + scripts to the fast hosts
#   3) renders the frames on idle remote GPUs (1920x1080, EEVEE 64 spp, one frame per GPU), fetches PNGs
# -> rollout/preview/<SEG>/f_NNNN.png  (+ preview/<SEG>_pv.json shot table, logs/pv_*.log). Several segments may
# preview in parallel (different SEG); do not run two previews of the same SEG at once.
set -e; export PATH=/opt/homebrew/bin:$PATH
cd "$(dirname "$0")/.."; ROLL=$PWD; R10=$(cd ../../..; pwd); ROOT=$HOME/Desktop/workdir
B=~/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender
TAG=$1; FR=$2; [ -n "$TAG" ] && [ -n "$FR" ] || { echo "usage: $0 SEG f1,f2,..."; exit 2; }
IN=$(awk -v t=$TAG '$1==t{print $2}' src/inputs.txt); [ -n "$IN" ] || { echo "unknown SEG $TAG (src/inputs.txt)"; exit 2; }
mkdir -p preview/$TAG logs
echo "[1/3] build $TAG shots containing $FR"
nice -n 5 $B -b $R10/$IN --disable-autoexec --python-exit-code 1 --python src/build_look.py -- $TAG $ROLL/preview/${TAG}_pv.blend --only-frames $FR > logs/pv_build_$TAG.log 2>&1 || \
  grep -q BUILD_OK logs/pv_build_$TAG.log || { echo "build failed: logs/pv_build_$TAG.log"; exit 1; }
echo "[2/3] pack + upload"
cd cloud; N=${TAG}_pv
$B -b $ROLL/preview/${TAG}_pv.blend --disable-autoexec --python-exit-code 3 --python src/pack_blend.py -- $PWD/pack/$N.blend $PWD/pack/$N.deps > logs/pack_$N.log 2>&1
REL=${PWD#$ROOT/}; LIST=$(mktemp)
{ echo "$REL/pack/$N.blend"; echo "$REL/pack/$N.range"; for f in src/*.py; do echo "$REL/$f"; done; grep -v '^$' pack/$N.deps | sed "s#^$ROOT/##"; } | sort -u > $LIST
while read h RR speed; do [ -z "$h" ] && continue
  ( ssh -n -o BatchMode=yes -o ConnectTimeout=10 $h "mkdir -p $RR/proj $RR/out $RR/tmp" && rsync -a --files-from=$LIST $ROOT/ $h:$RR/proj/ ) </dev/null &
done < <(grep -v '^#' hosts.txt); wait; rm -f $LIST
echo "[3/3] render $FR on idle GPUs"
RUN=pv_${TAG}_$(date +%m%d%H%M%S)
python3 dispatch.py --run $RUN --no-encode --chunk 1 --frames $N:$FR > logs/dispatch_$RUN.log 2>&1 || true
cp out/$RUN/$N/*.png $ROLL/preview/$TAG/ 2>/dev/null || true
grep -E "all jobs|FAIL" logs/dispatch_$RUN.log | tail -2
ls $ROLL/preview/$TAG/ | sed "s#^#  preview/$TAG/#"
