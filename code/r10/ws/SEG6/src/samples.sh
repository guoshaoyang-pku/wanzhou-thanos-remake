#!/bin/bash
# samples.sh blend tag spp frames... -> work/smp_tag + work/cmp_tag + work/cmp_tag_all.jpg
W=/Users/guoshaoyang/Desktop/workdir/Ideas/wanzhou-thanos-remake/r10/ws/SEG6; cd $W
B=/Users/guoshaoyang/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender
bl=$1; tag=$2; spp=$3; shift 3
$B -b $bl --python src/render_frames.py -- $W/work/smp_$tag $spp "$@" > work/smp_$tag.log 2>&1
python3 src/compare.py work/smp_$tag work/cmp_$tag "$@"
python3 - "$tag" "$@" <<'PY'
import sys
from PIL import Image
tag=sys.argv[1]; fs=sys.argv[2:]; n=7; rows=(len(fs)+n-1)//n
S=Image.new('RGB',(480*n,540*rows))
for i,f in enumerate(fs): S.paste(Image.open('work/cmp_%s/cmp_f%04d.jpg'%(tag,int(f))).resize((480,540)),((i%n)*480,(i//n)*540))
S.save('work/cmp_%s_all.jpg'%tag,quality=85)
PY
