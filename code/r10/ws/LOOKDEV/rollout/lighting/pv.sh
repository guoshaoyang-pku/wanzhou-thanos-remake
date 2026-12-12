#!/bin/bash
# usage: lighting/pv.sh TAG "A1:20,53 A2:24" -> runs previews of different SEGs in parallel, logs lighting/<SEG>/pv_<TAG>.log
cd "$(dirname "$0")/.."; T=$1
for sf in $2; do S=${sf%%:*}; F=${sf#*:}; ( bash src/preview_remote.sh $S $F > lighting/$S/pv_$T.log 2>&1; echo "$S rc=$?" ) & done; wait
