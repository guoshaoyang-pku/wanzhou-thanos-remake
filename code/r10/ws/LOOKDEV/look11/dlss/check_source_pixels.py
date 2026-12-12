"""On the farm, verify decoded 10-bit samples on predictively dependent packet tails."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

FF='/data/r10render/look3/tools/ffmpeg'
def hashes(path,a,b):
    cmd=[FF,'-nostdin','-v','error','-xerror','-ss',f'{a*1000000//60}us','-threads','6','-i',str(path),'-map','0:v:0','-an','-frames:v',str(b-a),'-c:v','rawvideo','-pix_fmt','yuv420p10le','-threads','1','-f','framehash','-hash','sha256','-']
    r=subprocess.check_output(cmd,text=True)
    output=[line.split(',')[-1].strip() for line in r.splitlines() if not line.startswith('#')]
    assert len(output)==b-a
    return output
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
if __name__=='__main__':
    from plan import intervals
    p=argparse.ArgumentParser();p.add_argument('old');p.add_argument('new');p.add_argument('ranges');p.add_argument('output',type=Path);a=p.parse_args()
    groups=json.loads(a.ranges)
    changed=[]
    for lo,hi in groups:
        x=hashes(a.old,lo,hi);y=hashes(a.new,lo,hi)
        changed.extend(lo+i for i,(one,two) in enumerate(zip(x,y)) if one!=two)
    a.output.write_text(json.dumps({'inspected':groups,'changed':intervals(changed),'before_sha256':sha(a.old),'after_sha256':sha(a.new)},indent=1))
