#!/bin/bash
# Render LOOKDEV round-2 stills on 5090dv22 (idle GPUs only, nice 19, writes only /data/r10render/lookdev/).
# usage: remote.sh JOBFILE [W H SPP]     JOBFILE lines: TAG BLEND(pack/X.blend) VARIANT FRAME [JSON]
# Mirrors ~/Desktop/workdir/<rel> -> /data/r10render/lookdev/proj/<rel> for: round2/pack, round2/src, r10/src, TITAN lib.
set -e; cd "$(dirname "$0")/.."; R2=$PWD
H=5090dv22; RR=/data/r10render/lookdev; BL=/data/r10render/blender-4.5.17-linux-x64/blender
ROOT=$HOME/Desktop/workdir; REL=${R2#$ROOT/}; R10REL=${REL%/ws/LOOKDEV/round2}
W=${2:-1920}; HH=${3:-1080}; SPP=${4:-64}
LIST=$(mktemp)
{ ls pack/*.blend | sed "s#^#$REL/#"; ls src/*.py src/r1/*.py | sed "s#^#$REL/#"; ls $ROOT/$R10REL/src/{npr_heroines,epic_grade,epic_light}.py | sed "s#^$ROOT/##"
  cat pack/*.deps | grep -v '^$' | sed "s#^$ROOT/##"; } | sort -u > $LIST
ssh -o BatchMode=yes $H "mkdir -p $RR/proj $RR/out $RR/tmp"
rsync -a --files-from=$LIST $ROOT/ $H:$RR/proj/; rm -f $LIST
mkdir -p renders logs
pids=()
while read tag blend var frame json; do
  [ -z "$tag" ] || [[ "$tag" == \#* ]] && continue
  # wait for an idle GPU (3 samples, util<10%, mem<4096MiB, not ours)
  while :; do
    g=$(ssh -n -o BatchMode=yes $H "for i in 1 2 3; do nvidia-smi --query-gpu=index,utilization.gpu,memory.used --format=csv,noheader,nounits; sleep 1; done | awk -F', ' '{u[\$1]+=(\$2>=10||\$3>=4096)} END{for(k in u) if(!u[k]) print k}' | sort -n | while read k; do ls $RR/tmp/busy_\$k >/dev/null 2>&1 || { echo \$k; break; }; done")
    [ -n "$g" ] && break; sleep 20
  done
  jq=$(printf %q "$json")
  echo "$(date +%T) $tag -> gpu $g"
  ( ssh -n -o BatchMode=yes $H "touch $RR/tmp/busy_$g; export TMPDIR=$RR/tmp; cd $RR/proj/$REL && CUDA_VISIBLE_DEVICES=$g nice -n 19 $BL -b $blend --disable-autoexec --python-exit-code 1 --python src/render_variant2.py -- $var $frame $RR/out/$tag.png $W $HH $SPP ${jq} > $RR/out/$tag.log 2>&1; echo exit \$? >> $RR/out/$tag.log; rm -f $RR/tmp/busy_$g"
    rsync -a $H:$RR/out/$tag.png renders/ </dev/null 2>/dev/null; rsync -a $H:$RR/out/$tag.log logs/remote_$tag.log </dev/null
    echo "$(date +%T) $tag $(tail -1 logs/remote_$tag.log) $(grep -o '"render_s": [0-9.]*' logs/remote_$tag.log)" ) &
  pids+=($!); sleep 8
done < "$1"
wait
