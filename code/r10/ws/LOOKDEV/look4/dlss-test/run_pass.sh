#!/usr/bin/env bash
# Select exactly one Vulkan adapter by PCI bus address. Protect the farm slot
# using the same lock as the EEVEE workers.
set -euo pipefail
root=/data/r10render/look4/dlss-experiment
gpu=${NGX_GPU:?export NGX_GPU to an approved free index}
exec 9>"/data/r10render/look3/locks/gpu-$gpu.lock"
flock -w "${NGX_LOCK_WAIT:-120}" 9
idle=0
for attempt in {1..12}; do
    if nvidia-smi -i "$gpu" --query-gpu=utilization.gpu,memory.used --format=csv,noheader,nounits |
            awk -F', ' '$1>=10 || $2>=512 {exit 75}'; then
        ((idle+=1))
        if (( idle == 2 )); then break; fi
    else
        idle=0
    fi
    sleep 1
done
(( idle == 2 )) || exit 75
export RENDER_BUS
RENDER_BUS=$(nvidia-smi -i "$gpu" --query-gpu=pci.bus_id --format=csv,noheader | tr '[:upper:]' '[:lower:]' | sed 's/^00000000:/0000:/')
export CUDA_VISIBLE_DEVICES
CUDA_VISIBLE_DEVICES=$(nvidia-smi -i "$gpu" --query-gpu=uuid --format=csv,noheader)
export VK_ICD_FILENAMES=/etc/vulkan/icd.d/nvidia_icd.json
export LD_LIBRARY_PATH="$root/sdk/lib:${LD_LIBRARY_PATH:-}"
exec "${NGX_RUNNER:-$root/bin/ngx_sr}" "$@" "$root/sdk/lib"
