# usage: bash ov.sh VER frames...  -> VER/tri, VER/metrics.md, VER/overview.jpg
V=$1; shift
~/miniconda3/bin/python3 tri.py $PWD/$V "$@" | tail -n +3
mkdir -p $V/tri && mv tri_f*.jpg $V/tri/ && cp metrics.md $V/metrics.md
~/miniconda3/bin/python3 - $V "$@" <<'PY'
import sys
from PIL import Image
V=sys.argv[1]; fs=sys.argv[2:]
n=(len(fs)+1)//2; s=Image.new('RGB',(1440*2,300*n))
for i,f in enumerate(fs):
    s.paste(Image.open(f'{V}/tri/tri_f{f}.jpg').resize((1440,300)),((i%2)*1440,(i//2)*300))
s.save(f'{V}/overview.jpg',quality=85)
PY
