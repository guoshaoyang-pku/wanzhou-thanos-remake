#!/usr/bin/env bash
# Run a headless OpenGL render with only the selected physical GPU visible.
# Linux NVIDIA minors and DRM render nodes do not necessarily follow nvidia-smi indices.
set -euo pipefail
gpu=$1
shift
bus=$(nvidia-smi -i "$gpu" --query-gpu=pci.bus_id --format=csv,noheader | tr '[:upper:]' '[:lower:]' | sed 's/^00000000:/0000:/')
minor=$(awk '/Device Minor:/ {print $NF}' "/proc/driver/nvidia/gpus/$bus/information")
export RENDER_MINOR="$minor" RENDER_BUS="$bus" CUDA_VISIBLE_DEVICES="$gpu"
exec unshare -Urnm --propagation private bash -euc '
    shopt -s nullglob
    for node in /dev/nvidia[0-9]*; do
        [[ "$node" == "/dev/nvidia$RENDER_MINOR" ]] || mount --bind /dev/null "$node"
    done
    for symlink in /dev/dri/by-path/pci-*; do
        [[ "$symlink" == "/dev/dri/by-path/pci-$RENDER_BUS-"* ]] || mount --bind /dev/null "$(readlink -f "$symlink")"
    done
    exec "$@"
' device-isolation "$@"
