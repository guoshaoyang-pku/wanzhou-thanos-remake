set -euo pipefail
root=/data/r10render
cd "$1";shift
cfg="$root/look3/look6-4k60/config"
src=$(python3 -c "import json;print(json.load(open('$cfg/recipe.json'))['scenes']['A2']['remote'])")
sha256sum -c test.sha256
for g in 7 0 1 2 3 4 5 6; do
 exec 9>>"$root/look3/locks/gpu-$g.lock"
 flock -n 9||continue
 for t in 1 2;do
   [[ -z "$(nvidia-smi -i "$g" --query-compute-apps=pid --format=csv,noheader)" ]] || continue 2
   nvidia-smi -i "$g" --query-gpu=utilization.gpu,memory.used --format=csv,noheader,nounits|awk -F, '$1>=10||$2>=256{exit 1}END{if(NR!=1)exit 1}' || continue 2
   if [ "$t" = 1 ];then sleep 1;fi
 done
 bash "$cfg/on_gpu.sh" "$g" nice -n 16 "$root/blender-4.5.17-linux-x64/blender" -b "$src" --disable-autoexec -t 8 --python-exit-code 2 -P "$PWD/test.py" -- "$@" >test.log 2>&1 || { tail -18 test.log;exit 2; }
 grep -E '^(SWAPPED|CHECK|ALL_TESTED|TEXTURES|Time: )' test.log
 exit
done
exit 75
