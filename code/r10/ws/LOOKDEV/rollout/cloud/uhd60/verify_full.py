"""Full-length decode and color checks run on a farm CPU after local stream copy."""
import hashlib
import json
import shlex
import struct
import subprocess
import sys
from pathlib import Path

def verify(path):
    path=Path(path)
    ff='/data/r10render/look3/tools/ffmpeg'
    run=lambda args:subprocess.run(['nice','-n','19',ff,'-v','error','-xerror','-nostats',*args],
        check=True,capture_output=True,text=True,timeout=3300).stdout.strip()
    progress=path.parent/'full-decode.log'
    run(['-threads','8','-i',str(path),'-map','0:v','-map','0:a','-progress',str(progress),'-f','null','-'])
    frames=[int(line[6:]) for line in progress.read_text().splitlines() if line.startswith('frame=')]
    assert frames[-1]==6884
    seeks={}
    for ts in ('0','29','47','77','112.733334','114.7'):
        result=run(['-ss',ts,'-threads','2','-i',str(path),'-map','0:v','-an','-frames:v','1','-vf',
            'scale=64:36:flags=area','-pix_fmt','rgb24','-f','framemd5','-'])
        seeks[ts]=next(line.rsplit(',',1)[-1].strip() for line in result.splitlines() if not line.startswith('#'))
    result=run(['-ss','112','-threads','4','-i',str(path),'-map','0:v','-an','-vf','trim=start_frame=44,scale=64:36:flags=area',
        '-pix_fmt','yuv420p10le','-f','framemd5','-'])
    tails=[line.rsplit(',',1)[-1].strip() for line in result.splitlines() if not line.startswith('#')]
    white=struct.pack('<H',940)*(64*36)+struct.pack('<H',512)*(64*36//2)
    assert len(tails)==120 and set(tails)=={hashlib.md5(white).hexdigest()}, tails[:2]
    return dict(frames=frames[-1],seeks=seeks,white_frames=len(tails),white_y=940,white_cbcr=512)

if __name__=='__main__':
    print(json.dumps(verify(sys.argv[1])))
