"""CPU-only delivery verification on dv25. Compare all 96 decoded insert images."""
import hashlib,json,subprocess,sys
from pathlib import Path
def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def call(args):
    return subprocess.run(['/data/r10render/look3/tools/ffmpeg','-nostdin','-v','error','-xerror',*args],
                         text=True,capture_output=True,check=True,timeout=3300).stdout
def frames(name,start=0):
    args=['-threads','3']
    if start:args+=['-ss',f'{start/60:.9f}']
    output=call(args+['-i',name,'-map','0:v','-frames:v','96','-an','-threads','1','-f','framemd5','pipe:1'])
    return [line.split(',')[-1].strip() for line in output.splitlines() if line and not line.startswith('#')]
assert sha('native.mp4')==sys.argv[1] and sha('A2.mp4')==sys.argv[2]
actual=frames('native.mp4',212);source=frames('A2.mp4')
assert len(actual)==96 and actual==source
progress=call(['-threads','3','-i','native.mp4','-map','0:v','-map','0:a','-threads','2','-f','null','-','-nostats','-progress','pipe:1'])
ns=[int(l.split('=')[1]) for l in progress.splitlines() if l.startswith('frame=')];assert ns[-1]==6884
print(json.dumps(dict(host='5090dv25',frames=ns[-1],insert_pixels_matched=96,insert_decoded_md5_digest=hashlib.sha256('\n'.join(actual).encode()).hexdigest())))
