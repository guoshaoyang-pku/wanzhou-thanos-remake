"""Decode changed intervals on the render host. Check for blackouts and changes in luma around the cuts."""
from pathlib import Path
import json, sys, subprocess

WINDOWS = [(5364,5782),(6060,6180)]

def scan(movie):
    signature=subprocess.check_output(['sha256sum', str(movie)],text=True).split()[0]
    rows=[]
    for a,b in WINDOWS:
        buf=subprocess.check_output(['/data/r10render/look3/tools/ffmpeg','-v','error','-xerror',
            '-ss',f'{a*1000000//60}us','-threads','4','-i',str(movie),'-an','-sn','-filter_threads','1',
            '-vf','scale=192:108:flags=area','-frames:v',str(b-a),'-pix_fmt','gray','-threads','1','-f','rawvideo','-'])
        size=192*108
        assert len(buf)==(b-a)*size
        prev=None
        for tick in range(a,b):
            y=buf[(tick-a)*size:(tick-a+1)*size]
            # Report changes within each shot separately from the known cuts.
            delta=sum(abs(x-z) for x,z in zip(y,prev))/size if prev else None
            dark=sum(y.count(i) for i in range(16))/size
            rows.append(dict(t=tick,luma=round(sum(y)/size,3),dark=round(dark,5),
                             step=round(delta,3) if prev else None))
            prev=y
        print(a,b,"darkest",min(r['luma'] for r in rows if r['t']>=a),flush=True)
    Path('motion.json').write_text(json.dumps(dict(sha256=signature,rows=rows))+'\n')
    return verify(Path('motion.json'),signature)

def verify(path,signature):
    data=json.loads(path.read_text())
    assert data['sha256']==signature
    rows={r['t']:r for r in data['rows']}
    assert sorted(rows)==[t for a,b in WINDOWS for t in range(a,b)]
    dark=[i for i,r in rows.items() if r['dark']>.98 and r['luma']<12]
    assert not dark,dark
    peaks=[]
    for a,b in [(5370,5598),(5598,5776),(6060,6180)]:
        peak=max(range(a+1,b),key=lambda i:rows[i]['step'])
        peaks.append(dict(start=a,end=b,peak_tick=peak,peak_delta=rows[peak]['step']))
    return dict(frames=len(rows),near_black_frames=len(dark),peaks=peaks)

if __name__=='__main__':
    print(scan(Path(sys.argv[1])))
