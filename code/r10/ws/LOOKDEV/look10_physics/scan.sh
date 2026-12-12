#!/bin/bash
set -eo pipefail
cfg=/data/r10render/look3/look6-4k60/config
mkdir -p survey
for tag in "$@"; do
 src=$(python3 -c "import json;print(json.load(open('$cfg/recipe.json'))['scenes']['$tag']['remote'])")
 nice -n 19 /data/r10render/blender-4.5.17-linux-x64/blender -b "$src" --disable-autoexec -t 3 --python-exit-code 3 -P "$PWD/scan.py" -- "$tag" > "survey/$tag.log" 2>&1 || { tail -10 "survey/$tag.log";continue; }
 grep '^OK' "survey/$tag.log"
done
