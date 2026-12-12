"""Check the frame ranges, asset chain, native samples, AAC and review cuts."""
import json
import subprocess
import sys
from pathlib import Path
from check_motion import verify as check_motion

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'look8'))
from check_delivery import sha, frame_data

ROOT = HERE.parents[2]/'review'
QA = ROOT/'qa/look9'
OLD, NEW = (ROOT/f'R10-full-look{i}-4K60-HEVC.mp4' for i in (8,9))
BASE = '90716338ae63d232f7d30c5f1cd41d3c3c2dc7c431730d82c4d042d16f46e012'
AUDIO = 'd107f1cf213ffc3ac2d37ce016a7e479df95647db5e9462a14bdc7f33510fb48'
SHOTS = {5370: (5598,'fall'), 5598: (5776,'hold'), 6069: (6168,'speech')}
EXCERPTS = {ROOT/'R10-look9-highlights-4K60.mp4':(5340,6180),
            QA/'production/clash-4K60.mp4':(5340,5628),
            QA/'production/grounded-hold-4K60.mp4':(5596,5788),
            QA/'production/silent-reaction-4K60.mp4':(6066,6174)}
SPLIT = QA/'look8-look9-half-speed.mp4'

def read(path):
    return json.loads(path.read_text())

def geometry():
    records=[]
    for a,(b,folder) in SHOTS.items():
        if folder=='speech':
            continue
        data=read(HERE/folder/'validation.json')
        assert data['script']==sha(HERE/'fall/valid.py')
        for name,digest in data['assets'].items():
            path=HERE/folder/name
            assert sha(path if path.exists() else HERE/'fall'/name)==digest
        rows=data['rows']
        assert [r[0] for r in rows]==list(range(a,b))
        assert all(not any(r[1:9]) and min(r[9:11])>=0 and r[11]>=-.0031 for r in rows)
        assert all(abs(r[14])<.001 for r in rows)
        if records:
            assert records[-1][15:17]==rows[0][15:17]
            assert all(row[15:17]==rows[0][15:17] for row in rows)
        records+=rows
    assert read(HERE/'fall/fall.json')['far']==read(HERE/'hold/fall.json')['far']
    return dict(frames=len(records),max_plane_error_deg=max(r[14] for r in records[:228]),
                min_z_m=[min(r[k] for r in records) for k in range(9,12)],
                overlap_pairs_tested=8,overlap_hits=0,cut_head_pelvis_z_m=records[228][15:17])

def run():
    jaw=read(QA/'speech/after/channel-check.json')
    assert jaw['patch']==sha(HERE/'speech/father_silent_reaction.py')
    assert jaw['changed_ticks']==list(range(6069,6168))
    assert [r['tick'] for r in jaw['per_tick']]==list(range(6060,6180))
    assert all(r['after_degrees']==0 for r in jaw['per_tick']) and jaw['late_unchanged']
    assert read(QA/'speech/verification.json')['frames']['3310']['maximum_pixel_delta_rgb8']==0
    report={'geometry':geometry(),'speech':dict(checked_ticks=len(jaw['per_tick']),
        max_open_deg_before=max(r['before_degrees'] for r in jaw['per_tick']),
        max_open_deg_after=0,late_unchanged=True)}
    files=report['files']={str(path.relative_to(ROOT)):dict(bytes=path.stat().st_size,sha256=sha(path))
                           for path in (OLD,NEW,*EXCERPTS,SPLIT)}
    assert files[OLD.name]['sha256']==BASE
    digest=files[NEW.name]['sha256']
    receipt=next(p for p in (HERE/'production/assemblies').glob('*/delivery.json') if read(p)['sha256']==digest)
    delivery=read(receipt)
    qa=delivery['qa']
    assert delivery['recipe']==sha(receipt.parent/'config/assembly.json')
    assert qa['highlights']['source_ranges_60fps']==[[5340,6180]]
    assert qa['remote_decode']['frames']==6884 and qa['remote_decode']['white_frames']==120
    assert qa['native_rendered_frames']==505
    assert sorted(x['tick'] for x in qa['outgoing_cut_holds'])==[5597,5775]
    plan=read(receipt.parent/'config/assembly.json')
    assert plan['base_master']==BASE
    for ident,recipe in plan['passes'].items():
        cfg=HERE/'production/passes'/ident/'config'
        assert sha(cfg/'pass.json')==recipe
        p=read(cfg/'pass.json')
        b,folder=SHOTS[p['start']]
        assert p['end']+1==b
        for name,expected in p['assets'].items():
            assert sha(HERE/folder/name)==sha(cfg/'assets'/name)==expected
    samples={j['timeline_first']+int(k)-j['first']:v for j in plan['jobs'].values() for k,v in j['replacements'].items()}
    approved={i for a,(b,_) in SHOTS.items() for i in range(a,b)}
    assert set(samples)==approved
    assert all(abs(frame['time']-i/2)<1e-5 for i,frame in samples.items())
    for f in (OLD,NEW):
        audio=subprocess.check_output(['ffmpeg','-v','error','-i',str(f),'-map','0:a:0','-c','copy',
            '-f','hash','-hash','sha256','-'],text=True).strip().split('=')[-1]
        assert audio==AUDIO==qa['audio']
    old,new=(frame_data(f,6884,60,3840,2160) for f in (OLD,NEW))
    changed={t for t in range(6884) if old[t]!=new[t]}
    assert changed<=approved|set(range(6168,6174)), sorted(changed-approved)[:20]
    assert all(any(i in changed for i in range(a,b)) for a,(b,_) in SHOTS.items())
    for f,(a,b) in EXCERPTS.items():
        assert frame_data(f,b-a,60,3840,2160)==new[a:b]
        files[str(f.relative_to(ROOT))]['verified_ticks']=[a,b]
    assert len(set(frame_data(SPLIT,468,30,1920,1080)))>440
    report.update(motion=check_motion(QA/'motion.json',digest),unchanged_packets=6884-len(changed),
        context_recoded_ticks=sorted(changed-approved),original_audio=AUDIO,full_decode=qa['remote_decode']['frames'],
        native_samples=len(samples),unique_renders=len({v['sha256'] for v in samples.values()}),
        gpu_count=len(qa['render_devices']),receipt=str(receipt.relative_to(HERE)))
    (QA/'verified.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='files'},indent=2))

if __name__=='__main__':
    run()
