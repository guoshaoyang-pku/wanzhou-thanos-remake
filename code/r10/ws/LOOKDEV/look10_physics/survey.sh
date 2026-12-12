#!/bin/bash
set -eu
cfg=/data/r10render/look3/look6-4k60/config
for tag in "$@"; do
 src=$(python3 -c "import json;print(json.load(open('$cfg/recipe.json'))['scenes']['$tag']['remote'])")
 nice -n 18 /data/r10render/blender-4.5.17-linux-x64/blender -b "$src" --disable-autoexec -t 3 --python-exit-code 3 -P "$PWD/survey.py" -- "$tag" > "$tag.survey" 2>&1
 grep -a 'INS OK' "$tag.survey"
done
