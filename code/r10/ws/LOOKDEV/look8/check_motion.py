"""Decode changed intervals on the render host. Check for blackouts and overhead roll flips."""
from pathlib import Path
import json, sys, subprocess

def scan(movie):
    signature=subprocess.check_output(['sha256sum', str(movie)],text=True).split()[0]
    rows=[]
    for a,b in [(3536,3686),(5072,5598),(5598,5776),(6060,6180),(6488,6764)]:
        buf=subprocess.check_output(['/data/r10render/look3/tools/ffmpeg','-v','error','-xerror',
            '-ss',f'{a*1000000//60}us','-threads','4','-i',str(movie),'-an','-sn','-filter_threads','1',
            '-vf','scale=192:108:flags=area','-frames:v',str(b-a),'-pix_fmt','gray','-threads','1','-f','rawvideo','-'])
        size=192*108
        assert len(buf)==(b-a)*size
        prev=None
        for tick in range(a,b):
            y=buf[(tick-a)*size:(tick-a+1)*size]
            # Pixel differences at the overhead cut catch a 180 degree camera flip.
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
    assert sorted(rows)==[t for a,b in [(3536,3686),(5072,5776),(6060,6180),(6488,6764)] for t in range(a,b)]
    dark=[i for i,r in rows.items() if r['dark']>.98 and r['luma']<12]
    assert not dark,dark
    jumps=[rows[t]['step'] for t in range(3619,3623)]
    assert max(jumps)<4,jumps
    fixed=[rows[t]['luma'] for t in (5106,5107,5210,5211)]
    assert min(fixed)>35,fixed
    return dict(frames=len(rows),near_black_frames=len(dark),overhead_frame_differences=jumps,restored_luma=fixed)

if __name__=='__main__':
    print(scan(Path(sys.argv[1])))
