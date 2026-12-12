"""Extract the original-speed recoil in camera context from the signed native master."""
from verify import HERE, ROOT, QA, native, sha
import sys
import json

sys.path.insert(0,str(HERE / 'production'))
from context_clips import extract

if __name__=='__main__':
    source=ROOT/'R10-full-look11-4K60-HEVC.mp4'
    signature=sha(source)
    qa,_=native(signature)
    print('Verified master and inputs',signature,qa['native_60hz'])
    path=ROOT/'R10-look11-recoil-4K60.mp4'
    proof=extract(source,path,4318,4538)
    proof['master_sha256']=signature
    (QA/'recoil-native.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(proof)
