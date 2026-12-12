#!/usr/bin/env bash
# Run CPU-only compositing while all physical NVIDIA adapters remain reserved.
set -euo pipefail
export CUDA_VISIBLE_DEVICES=
export WANZHOU_FINISH_DEVICE=CPU
export LIBGL_ALWAYS_SOFTWARE=1
exec unshare -Urnm --propagation private bash -euc '
    shopt -s nullglob
    for node in /dev/nvidia[0-9]* /dev/nvidiactl /dev/nvidia-modeset /dev/nvidia-uvm* /dev/dri/card* /dev/dri/renderD*; do
        mount --bind /dev/null "$node"
    done
    exec "$@"
' cpu-compositor "$@"
