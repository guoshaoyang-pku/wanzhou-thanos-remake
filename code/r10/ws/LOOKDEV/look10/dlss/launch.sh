#!/bin/bash
set -eu
cd /data/r10render/look10/dlss
node=$1
shift
mkdir -p logs
for gpu in "$@"; do
    nohup env OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 nice -n 12 /data/env/fp4/bin/python -u code/worker.py "$gpu" --shard "$node" >"logs/gpu-$gpu.log" 2>&1 </dev/null &
done
