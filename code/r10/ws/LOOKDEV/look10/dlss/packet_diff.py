"""Ensure every video access unit outside the two Look10 shots is byte-identical."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
def packets(p):
    opts=['ffprobe','-v','error','-select_streams','v:0','-show_packets','-show_entries','packet=pts,dts,duration,data_hash','-show_data_hash','sha256','-of','json',str(p)]
    return json.loads(subprocess.check_output(opts))['packets']
one,two,out=map(Path,sys.argv[1:4]);a,b=map(packets,(one,two))
assert len(a)==len(b)==6884
different=[]
for i,(o,n) in enumerate(zip(a,b)):
    assert n['pts']==o['pts']==n['dts']==o['dts']==i*256 and n['duration']==o['duration']==256
    if o['data_hash']!=n['data_hash']:different.append(i)
assert len(different)>0 and set(different).issubset(range(5210,5598)),[i for i in different if i<5210 or i>=5598][:20]
proof=dict(frames=len(a),zone=[5210,5598],matching_payloads_outside=6496,changed_encoded_payloads_inside=len(different),first_different=different[0],last_different=different[-1])
out.write_text(json.dumps(proof,indent=1));print(proof)
