"""Assemble Look10 after four revised chunks, verify both native and DLAA deltas."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import time

here=Path(__file__).resolve().parent
r10=here.parents[3]
outdir=here/'revision';outdir.mkdir(exist_ok=True)
rbase='/data/r10render/look10/dlss'
source=json.loads((outdir/'source.json').read_text())
old=r10/'review/R10-full-look9-4K60-HEVC.mp4'
new=r10/'review/R10-full-look10-4K60-HEVC.mp4'
while not new.is_file():
    time.sleep(5)
with new.open('rb') as fd:
    assert hashlib.file_digest(fd,'sha256').hexdigest()==source['sha256']
native=outdir/'source-packets.json'
subprocess.run(['python3',str(here/'packet_diff.py'),str(old),str(new),str(native)],check=True)
while True:
    s=subprocess.check_output(['ssh','5090dv22',f"find {rbase}/revision/parts -name done.json | wc -l"],text=True).strip()
    if s=='4':break
    time.sleep(12)
subprocess.run(['ssh','5090dv22',f'cd {rbase}/code && OPENBLAS_NUM_THREADS=1 nice -n 12 /data/env/fp4/bin/python revision.py join'],check=True)
o='R10-full-look10-DLSS-4K60-HEVC.mp4'
remote=rbase+'/revision/delivery'
qa=subprocess.Popen(['ssh','5090dv22',f"cd {rbase}/code && OPENBLAS_NUM_THREADS=1 nice -n 16 /data/env/fp4/bin/python check_full.py {source['remote_path']} {remote}/{o} {remote}"])
tmp=r10/'review'/('.'+o+'.partial.mp4')
subprocess.run(['rsync','-a','--partial',f'5090dv22:{remote}/{o}',str(tmp)],check=True)
subprocess.run(['rsync','-a',f'5090dv22:{remote}/receipts.json',str(outdir/'receipts.json')],check=True)
subprocess.run(['python3',str(here/'validate.py'),str(new),str(tmp),str(outdir)],check=True)
subprocess.run(['python3',str(here/'packet_diff.py'),str(r10/'review/R10-full-look9-DLSS-4K60-HEVC.mp4'),str(tmp),str(outdir/'dlaa-packets.json')],check=True)
assert qa.wait()==0
subprocess.run(['rsync','-a',f'5090dv22:{remote}/full-decode.json',str(outdir/'full-decode.json')],check=True)
tmp.replace(r10/'review'/o)
print('LOOK10_DELIVERED',r10/'review'/o,flush=True)
