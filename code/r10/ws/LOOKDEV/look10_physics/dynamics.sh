#!/bin/bash
set -eu
cfg=/data/r10render/look3/look6-4k60/config
function inspect_motion(){
  case $1 in
    run) tag=SEG1;; lock) tag=CLASH;; block) tag=SHIELD;; cross) tag=SEG3;; rebound) tag=SEG2;; *) tag=SEG4;;
  esac
  src=$(python3 -c "import json;print(json.load(open('$cfg/recipe.json'))['scenes']['$tag']['remote'])")
  export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
  nice -n 18 /data/r10render/blender-4.5.17-linux-x64/blender -b "$src" --disable-autoexec -t 3 --python-exit-code 3 -P "$PWD/dynamics.py" -- "$1" "$2" > "$1.$2.log" 2>&1 || { tail -13 "$1.$2.log"; return 1; }
  grep -a '^OK ' "$1.$2.log"
}
for shot in "$@"; do inspect_motion "${shot%%.*}" "${shot#*.}" & done
wait
