"""Validate film, review reel and frame attribution without transcoding the masters."""
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
REVIEW = HERE.parents[2]/'review'
OLD = REVIEW/'R10-full-look6-4K60-HEVC.mp4'
NEW = REVIEW/'R10-full-look7-4K60-HEVC.mp4'
REEL = REVIEW/'R10-look7-highlights-4K60.mp4'
SPLIT = REVIEW/'qa/look7/look6-look7-half-speed.mp4'
SHOTS = [(1704,1910),(2815,2866),(5776,5838),(5960,6060)]
CONTEXT = [(1684,1914),(2800,2896),(5756,5852),(5960,6066)]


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
    report = {'files':{f.name:{'sha256':sha(f),'bytes':f.stat().st_size} for f in (OLD,NEW,REEL,SPLIT)}}
    delivery = next(p for p in (HERE/'production/assemblies').glob('*/delivery.json')
                    if json.loads(p.read_text())['sha256']==report['files'][NEW.name]['sha256'])
    qa = json.loads(delivery.read_text())['qa']
    assert qa['remote_decode']['frames']==6884 and qa['remote_decode']['white_frames']==120
    assert qa['native_rendered_frames']==419
    assert sorted(g['tick'] for g in qa['outgoing_cut_holds'])==[b-1 for a,b in SHOTS]
    old = frame_data(OLD,6884,60,3840,2160)
    new = frame_data(NEW,6884,60,3840,2160)
    reel = frame_data(REEL,528,60,3840,2160)
    split = frame_data(SPLIT,419,30,1920,1080)
    assert reel==[data for a,b in CONTEXT for data in new[a:b]]
    assert list(map(list,CONTEXT))==qa['highlights']['source_ranges_60fps']
    approved = {t for a,b in SHOTS for t in range(a,b)}
    assert len(approved)==419
    assert len(set(split))>400
    changes = {i for i,(x,y) in enumerate(zip(old,new)) if x!=y}
    assert changes.issubset({t for (a,_),(_,b) in zip(SHOTS,CONTEXT) for t in range(a,b)})
    report['shots'] = [dict(first=a,end_exclusive=b,rendered=b-a,changed_packets=sum(i in changes for i in range(a,b)))
                       for a,b in SHOTS]
    assert all(r['changed_packets']>0 for r in report['shots'])
    report.update(original_audio=qa['audio'],unchanged_packets=6884-len(changes),
                  recoded_context_packets=len(changes-approved),matched_highlight_packets=len(reel),
                  full_decode=qa['remote_decode']['frames'],half_speed_frames=len(split),
                  delivery=str(delivery.relative_to(HERE)))
    (REVIEW/'qa/look7/verified.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
