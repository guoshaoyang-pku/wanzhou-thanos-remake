set -eu
cd /data/r10render/look11/uhd120/base
root=/data/r10render
src="$root/look3/look6-4k60/config"
g=$1;tag=$2;lo=$3;hi=$4
out="../pilotgpu/$tag-$lo";mkdir -p "$out/frames"
exec 9>>"$root/look3/locks/gpu-$g.lock"
flock -n 9 || exit 75
for q in 1 2;do
  test -z "$(nvidia-smi -i "$g" --query-compute-apps=pid --format=csv,noheader)" || exit 75
  nvidia-smi -i "$g" --query-gpu=memory.used,utilization.gpu --format=csv,noheader,nounits |awk -F, '$1>=256 || $2>=10{exit 1}END{if(NR!=1)exit 1}' || exit 75
  if [ "$q" = 1 ];then sleep 1;fi
done
s=$(python3 -c "import json;print(json.load(open('$src/recipe.json'))['scenes']['$tag']['remote'])")
export TMPDIR=$root/tmp OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1
date -Is; echo "START $tag $lo $hi $g"; nvidia-smi -i "$g" --query-gpu=name,uuid --format=csv,noheader
bash "$src/on_gpu.sh" "$g" nice -n18 "$root/blender-4.5.17-linux-x64/blender" -b "$s" --disable-autoexec -t 8 --python-exit-code 2 -P "$PWD/r_gpu.py" -- "$out/frames" "$tag" "$lo" "$hi" >"$out/render.log" 2>&1 || { tail -25 "$out/render.log";exit 2; }
tail -10 "$out/render.log";date -Is
