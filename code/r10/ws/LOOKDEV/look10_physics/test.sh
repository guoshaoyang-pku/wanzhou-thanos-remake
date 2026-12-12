#!/bin/bash
set -euo pipefail
cfg=/data/r10render/look3/look6-4k60/config
function audit_shot(){
  tag=SEG4; if [[ "$1" == shield ]]; then tag=SHIELD; fi
  src=$(python3 -c "import json;print(json.load(open('$cfg/recipe.json'))['scenes']['$tag']['remote'])")
  export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
  VARIANT=$2 nice -n 18 /data/r10render/blender-4.5.17-linux-x64/blender -b "$src" --disable-autoexec -t 3 --python-exit-code 3 -P "$PWD/check.py" -- "$1" "$2" > "$1.$2.log" 2>&1 || { tail -14 "$1.$2.log"; return 1; }
  grep -a '^OK ' "$1.$2.log"
}
for shot in "$@"; do audit_shot "${shot%%.*}" "${shot#*.}" & done
wait
