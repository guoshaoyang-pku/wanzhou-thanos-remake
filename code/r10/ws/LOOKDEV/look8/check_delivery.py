"""Validate film, review reel and frame attribution without transcoding the masters."""
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
REVIEW = HERE.parents[2]/'review'
OLD = REVIEW/'R10-full-look7-4K60-HEVC.mp4'
NEW = REVIEW/'R10-full-look8-4K60-HEVC.mp4'
REEL = REVIEW/'R10-look8-highlights-4K60.mp4'
SPLIT = REVIEW/'qa/look8/look7-look8-half-speed.mp4'
ANGLE = REVIEW/'qa/look8/alignment/disc-before-after.mp4'
SHOT = REVIEW/'qa/look8/clash-4K60.mp4'
SHOTS = [(3536,3686),(5072,5210),(5210,5370),(5370,5598),(5598,5776),(6060,6180),(6488,6764)]
CONTEXT = [(3536,3696),(5052,5788),(6054,6186),(6486,6764)]
CUT_HOLDS = [5209,5369,5597,5775,6179,6763]


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def probe(path, *opts):
    return json.loads(subprocess.check_output(['ffprobe','-v','error',*opts,'-of','json',str(path)]))


def frame_data(path, frames, fps, width, height):
    s = probe(path,'-show_streams')['streams']
    v = next(item for item in s if item['codec_type']=='video')
    assert (int(v['nb_frames']),v['avg_frame_rate'],v['width'],v['height'])==(frames,f'{fps}/1',width,height)
    assert v['time_base']=='1/15360'
    records = probe(path,'-select_streams','v:0','-show_packets','-show_entries','packet=pts,duration,data_hash',
                    '-show_data_hash','sha256')['packets']
    step = 15360//fps
    assert len(records)==frames and all(int(r['pts'])==k*step and int(r['duration'])==step for k,r in enumerate(records))
    return [p['data_hash'] for p in records]


if __name__=='__main__':
    report = {'files':{f.name:{'sha256':sha(f),'bytes':f.stat().st_size} for f in (OLD,NEW,REEL,SPLIT,ANGLE,SHOT)}}
    delivery = next(p for p in (HERE/'production/assemblies').glob('*/delivery.json')
                    if json.loads(p.read_text())['sha256']==report['files'][NEW.name]['sha256'])
    qa = json.loads(delivery.read_text())['qa']
    assert qa['remote_decode']['frames']==6884 and qa['remote_decode']['white_frames']==120
    assert qa['native_rendered_frames']==1250
    assert sorted(g['tick'] for g in qa['outgoing_cut_holds'])==CUT_HOLDS
    old = frame_data(OLD,6884,60,3840,2160)
    new = frame_data(NEW,6884,60,3840,2160)
    reel = frame_data(REEL,sum(b-a for a,b in CONTEXT),60,3840,2160)
    split = frame_data(SPLIT,978,30,1920,1080)
    short = frame_data(SHOT,288,60,3840,2160)
    assert short==new[5340:5628]
    report['matched_clash_packets']=len(short)
    zoom = frame_data(ANGLE,228,30,1920,1080)
    assert len(set(zoom))>=220
    assert reel==[data for a,b in CONTEXT for data in new[a:b]]
    assert list(map(list,CONTEXT))==qa['highlights']['source_ranges_60fps']
    approved = {t for a,b in SHOTS for t in range(a,b)}
    assert len(approved)==1250
    assert len(set(split))>930
    changes = {i for i,(x,y) in enumerate(zip(old,new)) if x!=y}
    windows = [(3536,3696),(5072,5776),(6060,6186),(6488,6764)]
    assert changes.issubset({t for a,b in windows for t in range(a,b)})
    for file in (OLD, NEW):
        digest = subprocess.check_output(['ffmpeg','-v','error','-i',str(file),'-map','0:a:0',
                                          '-c','copy','-f','hash','-hash','sha256','-'],text=True)
        assert digest.strip().split('=')[-1]==qa['audio']
    plan = json.loads((delivery.parent/'config/assembly.json').read_text())
    from verify_alignment import check
    report["alignment"]=check(plan)
    from check_motion import verify
    report["motion"]=verify(delivery.parent/"motion.json", report["files"][NEW.name]["sha256"])
    samples = {k['timeline_first']+int(t)-k['first']:v
               for k in plan['jobs'].values() for t,v in k['replacements'].items()}
    assert set(samples)==approved
    assert all(abs(frame['time']-i/2)<1e-5 for i,frame in samples.items())
    assert len({v['sha256'] for v in samples.values()})>1200
    report['devices']=len(qa['render_devices'])
    report['native_samples']=len(samples)
    report['unique_render_hashes']=len({v['sha256'] for v in samples.values()})
    report['white_tail_frames']=qa['remote_decode']['white_frames']
    report['shots'] = [dict(first=a,end_exclusive=b,rendered=b-a,changed_packets=sum(i in changes for i in range(a,b)))
                       for a,b in SHOTS]
    assert all(r['changed_packets']>0 for r in report['shots'])
    report.update(original_audio=qa['audio'],unchanged_packets=6884-len(changes),
                  recoded_context_packets=len(changes-approved),matched_highlight_packets=len(reel),
                  full_decode=qa['remote_decode']['frames'],half_speed_frames=len(split),
                  delivery=str(delivery.relative_to(HERE)))
    (REVIEW/'qa/look8/verified.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
