#!/bin/bash
# run.sh <itN> : preview all SEG4 check frames into lighting/SEG4/<itN>, metrics + sheets + contacts
cd /Users/guoshaoyang/Desktop/workdir/Ideas/wanzhou-thanos-remake/r10/ws/LOOKDEV/rollout
FR=${2:-1902,1925,1944,1950,1982,1995,2022,2035,2073,2115,2142,2150,2194,2240,2249,2285,2330,2352,2425,2453,2475,2485}
PVDIR=lighting/SEG4/$1 bash src/preview_remote.sh SEG4 $FR 2>&1 | tail -1
cp overrides/SEG4.json lighting/SEG4/$1/overrides_used.json
cd lighting/SEG4 && ~/miniconda3/bin/python3 metrics.py $1 2>&1 | sed 's/| L1B [^|]*//' && ~/miniconda3/bin/python3 sheet.py $1 $1/sheets >/dev/null && ~/miniconda3/bin/python3 - $1 <<'PY'
from PIL import Image
import glob,sys
fs=sorted(glob.glob(sys.argv[1]+'/sheets/*.jpg'))
W,H=1440,272
for part in range(0,len(fs),8):
    o=Image.new('RGB',(W,H*len(fs[part:part+8])))
    for i,f in enumerate(fs[part:part+8]): o.paste(Image.open(f).resize((W,H)),(0,i*H))
    o.save(f'{sys.argv[1]}/contact_{part//8}.jpg',quality=85)
PY
