set -eu
cd /data/r10render/look11/uhd120/opening
rc=/data/r10render/look3/look6-4k60/config/recipe.json
for tag in A1 A2 A3 A4;do
  s=$(python3 -c "import json;print(json.load(open('$rc'))['scenes']['$tag']['remote'])")
  nice -n 18 /data/r10render/blender-4.5.17-linux-x64/blender -b "$s" --disable-autoexec -t 4 --python-exit-code 1 -P "$PWD/inspect_scene.py" -- 18 > "$tag.log" 2>&1
  grep -E '^(INSPECT|M |O )' "$tag.log" > "$tag.txt"
done
