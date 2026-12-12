#!/bin/bash
# One command: pack -> sync(+remote check) -> dispatch on idle GPUs -> fetch+encode -> assemble.
# usage: ./run_cloud.sh [RUN] [SEG ...]     e.g. ./run_cloud.sh full1080   or   ./run_cloud.sh r6fix CLASH
# A new RUN name renders from scratch; reusing a RUN resumes (only missing frames are rendered).
set -e; cd "$(dirname "$0")"
RUN=${1:-look2}; shift || true; SEGS=${*:-A1 A2 A3 A4 SEG1 CLASH SEG2 SHIELD SEG3 SEG4 SEG5 SEG6}
./pack.sh $SEGS
./sync.sh | tee logs/sync_$RUN.log; ! grep -q CHECK_FAIL logs/sync_$RUN.log
python3 dispatch.py --run $RUN --chunk 60 $SEGS 2>&1 | tee -a logs/dispatch_$RUN.log
[ "$SEGS" = "A1 A2 A3 A4 SEG1 CLASH SEG2 SHIELD SEG3 SEG4 SEG5 SEG6" ] && ./assemble.sh || echo "partial run: segment mp4s updated; run ./assemble.sh for the full cut"
