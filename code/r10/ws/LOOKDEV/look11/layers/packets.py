"""Packet-level 4K60 and AAC validation using the farm's static FFmpeg binary."""
from pathlib import Path
import subprocess
from layers import w, atomic_json

def packets(path, stream):
    data=subprocess.check_output([w.FF,'-nostdin','-v','error','-xerror','-i',str(path),'-map','0:'+stream+':0','-c','copy','-f','framehash','-hash','sha256','-'],text=True)
    return [tuple(x.strip() for x in row.split(',')) for row in data.splitlines() if row and not row.startswith('#')]
def verify(source, out, original=None, changed=None):
    audio=packets(out,'a')
    assert audio==packets(source,'a') and len(audio)==5380
    v=packets(out,'v')
    time=tuple(p[1:4] for p in v)
    assert len(v)==6884 and all(t==(str(i*256),str(i*256),'256') for i,t in enumerate(time))
    audio_sha=subprocess.check_output([w.FF,'-v','error','-i',str(out),'-map','0:a:0','-c','copy','-f','hash','-hash','sha256','-'],text=True).strip().split('=')[-1]
    assert audio_sha=='d107f1cf213ffc3ac2d37ce016a7e479df95647db5e9462a14bdc7f33510fb48'
    result={'audio_sha256':audio_sha,'video_packets':len(v),'audio_packets_identical':len(audio),'input_sha256':w.sha(source),'sha256':w.sha(out),'all_pts_dts_60fps':True}
    if original:
        old=packets(original,'v')
        assert tuple(row[1:4] for row in old)==time
        delta=[i for i,(a,b) in enumerate(zip(old,v)) if a!=b]
        assert delta==list(range(*changed)),(delta[:12],delta[-12:],len(delta),changed)
        result.update(changed_interval=changed,unchanged_video_packets=len(v)-len(delta),base_master_sha256=w.sha(original))
    return result
if __name__=='__main__':
    import sys
    src,out,destination=map(Path,sys.argv[1:4])
    atomic_json(destination,verify(src,out))
