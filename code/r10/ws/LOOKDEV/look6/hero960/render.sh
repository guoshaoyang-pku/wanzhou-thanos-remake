#!/usr/bin/env bash
set -euo pipefail
root=/data/r10render
dst="$root/look3/look6-4k60/overrides/sword960"
src="$root/proj/Ideas/wanzhou-thanos-remake/r10/ws/LOOKDEV/look4-4k-catalog/scenes/SEG2-5eb9dc888b5e5ced0236e8545e896aca89a3944d5860a696788e024af6f7e10c.blend"
first=$1; last=$2; shift 2
mkdir -p "$dst/frames"
exec 8>"$dst/part-$first.lock"
flock -n 8 || exit 0
[[ ! -s "$dst/odd-$first-$last.json" ]] || exit 0
while true; do
    for gpu in "$@"; do
        exec 9>"$root/look3/locks/gpu-$gpu.lock"
        if ! flock -n 9; then continue; fi
        free() {
            local apps stats
            apps=$(timeout 15 nvidia-smi -i "$gpu" --query-compute-apps=pid --format=csv,noheader) || return 1
            [[ -z "$apps" ]] || return 1
            stats=$(timeout 15 nvidia-smi -i "$gpu" --query-gpu=utilization.gpu,memory.used --format=csv,noheader,nounits) || return 1
            awk -F', *' 'NF!=2 || $1>=10 || $2>=256{exit 1} END{if(NR!=1)exit 1}' <<< "$stats"
        }
        if free && sleep 1 && free; then
            cfg="$root/look3/look6-4k60/config"
            log="$dst/render-$first-$last.log"
            echo "HERO_RUNNING $gpu $(date -Iseconds)"
            export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
            bash "$cfg/on_gpu.sh" "$gpu" nice -n18 "$root/blender-4.5.17-linux-x64/blender" -b "$src" --disable-autoexec -t 8 --python-exit-code 2 -P "$dst/restore_shot.py" -- "$dst/frames" "$first" "$last" > "$log" 2>&1
            grep -q 'HERO_SHOT_OK' "$log"; if grep -qi 'Shadow buffer full' "$log"; then exit 82; fi
            echo "HERO_DONE $gpu $(date -Iseconds)"; exit
        fi
        flock -u 9
    done
    sleep 4
done
