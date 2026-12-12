#!/usr/bin/env bash
# Two disjoint frame slices, each bounded to eight host threads.
set -euo pipefail
root=/data/r10render/look4/dlss-experiment
tag=${1:?shot}
mode=${2:?method}
first=${3:?first frame}
last=${4:?last frame}
profile=/data/r10render/proj/Ideas/wanzhou-thanos-remake/r10/ws/LOOKDEV
case "$tag" in
    SEG2-dust) scene="$profile/dlss-test/scenes/SEG2-look5-dust.blend" ;;
    A3) scene="$profile/look4-4k/scenes/A3-look4.blend" ;;
    CLASH) scene="$profile/look4/scenes/CLASH-look4.blend" ;;
    *) exit 2 ;;
esac
cd "$root"
if [[ $mode == native ]]; then
    src="${NGX_INPUTS:-inputs1024}/$tag/reference/{frame:04d}/color.f32"
else
    src="runs/$tag-$mode/{frame:04d}.rgba32f"
fi
mkdir -p graded/receipts
# Concurrent callers may request the same finished sequence. Verify every
# input and output digest, the scene, the finish code, and the color config.
prefix="graded/receipts/$tag-$mode-$first-$last"
exec 8>"$prefix.lock"
flock 8
signature=$(
    {
        sha256sum "$scene" code/finish_graph.py code/scale_compositor.py "${BASH_SOURCE[0]}"
        sha256sum /data/r10render/blender-4.5.17-linux-x64/4.5/datafiles/colormanagement/config.ocio
        for ((index=first; index<=last; index++)); do
            printf -v number '%04d' "$index"
            path=${src/'{frame:04d}'/$number}
            sha256sum "$path"
        done
    } | sha256sum | cut -d' ' -f1
)
if [[ -f $prefix.signature && -f $prefix.outputs && $(cat "$prefix.signature") == "$signature" ]]; then
    if sha256sum --check --status "$prefix.outputs"; then exit 0; fi
fi
half=$(( (first+last)/2 ))
go() {
    local a=$1 b=$2
    code/cpu_only.sh /data/r10render/blender-4.5.17-linux-x64/blender \
      -b -t 8 "$scene" --disable-autoexec --python-exit-code 3 -P code/finish_graph.py \
      -- "$src" "graded/$tag-$mode" "$a" "$b" >"graded/$tag-$mode-$a-$b.log" 2>&1
}
go "$first" "$half" &
job=$!
go "$((half+1))" "$last"
wait "$job"
for ((index=first; index<=last; index++)); do
    printf -v number '%04d' "$index"
    sha256sum "graded/$tag-$mode/$number.png"
done >"$prefix.outputs.new"
mv "$prefix.outputs.new" "$prefix.outputs"
echo "$signature" >"$prefix.signature"
