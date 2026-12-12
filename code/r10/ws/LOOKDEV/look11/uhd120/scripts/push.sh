#!/bin/bash
set -euo pipefail
dest=/data/r10render/look11/uhd120/v1
mkdir -p runs
python3 - <<'PY'
import json,hashlib
from pathlib import Path
f=[Path('plan.json'),Path('mapping/apply.py'),Path('mapping/map.json')]
f.extend(list(Path('mapping/base').rglob('*'))+list(Path('mapping/layers').rglob('*')))
f.extend(Path('scripts')/n for n in ('render.py','encode.sh','worker.py','gate.py'))
with open('runs/files.txt','w') as names,open('sums.sha256','w') as sums:
    for p in sorted(set(f)):
        if p.is_file() and p.suffix!='.pyc':
            print(p,file=names)
            print(hashlib.sha256(p.read_bytes()).hexdigest(),p,sep='  ',file=sums)
    print('sums.sha256',file=names)
PY
deploy_node() {
  local h=$1
  grep -q PREFLIGHT_OK "runs/hostcheck/$h.log"
  ssh -oBatchMode=yes -oConnectTimeout=8 "$h" "mkdir -p $dest"
  rsync --files-from=runs/files.txt -ani ./ "$h:$dest/" > "runs/$h-preview.log"
  rsync --files-from=runs/files.txt -a ./ "$h:$dest/"
  ssh -oBatchMode=yes -oConnectTimeout=8 "$h" "cd $dest && sha256sum -c --quiet sums.sha256 && python3 -B scripts/gate.py" && echo "READY $h"
}
for h in 5090dv{22..27};do deploy_node "$h" & done;wait
