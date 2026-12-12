#!/bin/bash
# Pull rendered PNGs of a run from all hosts and (re)encode complete segments to cloud/<SEG>.mp4
# usage: ./fetch.sh [RUN=full1080] [SEG ...]
cd "$(dirname "$0")"; RUN=${1:-look2}; shift; SEGS=${*:-A1 A2 A3 A4 SEG1 CLASH SEG2 SHIELD SEG3 SEG4 SEG5 SEG6}
grep -v '^#' hosts.txt | while read h R speed; do [ -z "$h" ] && continue; for s in $SEGS; do mkdir -p out/$RUN/$s
  rsync -a -e "ssh -o BatchMode=yes -o ConnectTimeout=10" $h:$R/out/$RUN/$s/ out/$RUN/$s/ </dev/null 2>/dev/null; done; done
python3 -c "
import dispatch as d
for s in '$SEGS'.split(): d.encode('$RUN', s)"
