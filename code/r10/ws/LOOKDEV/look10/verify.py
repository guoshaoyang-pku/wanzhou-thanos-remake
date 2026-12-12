"""Re-check delivered versions without local rendering or transcoding."""
from pathlib import Path
import sys
import subprocess
import json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'look8'))
from check_delivery import sha, frame_data, probe
ROOT=HERE.parents[2]/'review'
QA=ROOT/'qa/look10'
INPUT='de4d259360cf53a26ad68d6d4204d550902f98dfd3cd714f2c1ec9ac305ebc7a'
SOUND='d107f1cf213ffc3ac2d37ce016a7e479df95647db5e9462a14bdc7f33510fb48'
A,B=5210,5598

def read(path):
    return json.loads(path.read_text())

def motion():
    data=read(HERE/'impact/validation.json')
    early=read(QA/'press/audit1.json')
    check=read(QA/'press/verification.json')
    assert check['audit_sha256']==sha(QA/'press/audit1.json')
    assert check['baked_motion_sha256']==sha(HERE/'press/press.json')
    assert check['script_sha256']==sha(HERE/'press/press.py')
    assert [row['tick'] for row in early]==list(range(A,5370))
    assert all(not any(row['hits']) and row['weapon_nonhand']==0 for row in early)
    assert all(0<=row['gap_m']<.008 for row in early)
    assert all(.06<u<.94 and .06<v<.94 for row in early for u,v in row['head_uv'])
    for path,digest in data['assets'].items(): assert sha(HERE/'impact'/path)==digest
    assert data['script']==sha(HERE/'impact/valid.py')
    late=data['rows']
    assert [r[0] for r in late]==list(range(5370,B))
    assert all(not any(r[1:9]) and min(r[9:12])>=0 for r in late)
    assert max(r[11] for r in late if r[0]>=5500)<.01
    plane=max([x['plane_axis_deg'] for x in early]+[r[14] for r in late])
    assert plane<.001
    assert read(HERE/'impact/fall.json')['far']==read(HERE.parent/'look9/hold/fall.json')['far']
    def fall_ticks(rows):
        high=next(r[0] for r in rows if r[15]<2.18)
        low=next(r[0] for r in rows if r[15]<.58)
        return dict(ticks=low-high,start=high,end=low)
    before=fall_ticks(read(HERE.parent/'look9/fall/validation.json')['rows'])
    after=fall_ticks(late)
    assert after['ticks']<before['ticks'] and after['end']==5472
    return dict(geometry_frames=len(early)+len(late),pairs_per_frame=8,overlaps=0,plane_max_deg=plane,
                head_z_crossing_thresholds_m=[2.18,.58],look9=before,look10=after)

def audio(f):
    capture=subprocess.check_output(['ffmpeg','-v','error','-i',str(f),'-map','0:a:0','-c','copy',
            '-f','hash','-hash','sha256','-'],text=True).strip().split('=')[-1]
    assert capture==SOUND
    return probe(f,'-select_streams','a:0','-show_packets','-show_entries',
                 'packet=pts,dts,duration,data_hash','-show_data_hash','sha256')['packets']

def check_dlaa(files):
    base=HERE/'dlss'
    original=read(base/'receipts.json')
    updated=read(base/'revision/receipts.json')
    assert updated['look9_input_sha256']==INPUT
    assert updated['look9_dlaa_sha256']==original['master_sha256']
    assert original['runner_sha256']==updated['runner_sha256']
    assert original['true_cuts']==read(base/'cuts.json')['cuts']
    assert {A,5370,B}.issubset(original['true_cuts'])
    assert updated['redone_native_frames']==B-A
    for name,path,records in (('look9',base,original),('look10',base/'revision',updated)):
        delivery=read(path/'delivery.json')
        assert records['input_sha256']==delivery['input_sha256']==files[name]['sha256']
        assert records['master_sha256']==delivery['output_sha256']==files[name+'-DLSS']['sha256']
        decoded=read(path/'full-decode.json')
        assert decoded['decoded_input_frames']==decoded['decoded_dlaa_frames']==6884
        assert decoded['tail_10bit']=={'frames':120,'range_y':[940,940],'range_chroma':[512,512]}
        pos=0
        assert len(records['parts'])==len(original['parts'])
        for part,prior in zip(records['parts'],original['parts']):
            assert part['start']==pos and part['end']>pos
            assert part['encoded_frames']==part['end']-pos
            assert part['eval_count']==part['end']-part['guide_start']
            assert 0<=pos-part['guide_start']<=16
            assert part['cuts']==[x for x in original['true_cuts'] if pos<=x<part['end']]
            assert part['runner_sha256']==original['runner_sha256']
            assert (part['width'],part['height'],part['fps'])==(3840,2160,60)
            if A<=pos<B:
                assert part['input_sha256']==files[name]['sha256'] and part['end']<=B
            else:
                assert part['input_sha256']==INPUT and part['file_sha256']==prior['file_sha256']
            pos=part['end']
        assert pos==6884
    return dict(shots=len(original['true_cuts']),parts=len(updated['parts']),runner_sha256=updated['runner_sha256'],
                revised_frames=B-A,preserved_frames=6884-(B-A),full_decodes=[9,10])

def run():
    info=motion()
    files={}
    indexes={}
    packets={}
    for ver in (9,10):
        for variant in ('','-DLSS'):
            name=f'look{ver}{variant}'
            f=ROOT/f'R10-full-{name}-4K60-HEVC.mp4'
            stream=next(k for k in probe(f,'-show_streams')['streams'] if k['codec_type']=='video')
            assert (stream['codec_name'],stream['pix_fmt'],stream['codec_tag_string'])==('hevc','yuv420p10le','hvc1')
            files[name]=dict(path=f.name,sha256=sha(f),bytes=f.stat().st_size)
            indexes[name]=frame_data(f,6884,60,3840,2160)
            packets[name]=audio(f)
            assert packets[name]==packets['look9']
    assert files['look9']['sha256']==INPUT
    info['dlaa']=check_dlaa(files)
    excerpt=read(QA/'excerpt.json')
    excerpt_path=ROOT/'R10-look10-DLSS-highlights-4K60.mp4'
    assert excerpt['master_sha256']==files['look10-DLSS']['sha256']
    assert frame_data(excerpt_path,704,60,3840,2160)==indexes['look10-DLSS'][5072:5776]
    assert sha(excerpt_path)==excerpt['sha256']
    files[excerpt_path.stem]=dict(path=excerpt_path.name,sha256=excerpt['sha256'],source_ticks=[5072,5776])
    changes={}
    for variant in ('','-DLSS'):
        left,right=indexes['look9'+variant],indexes['look10'+variant]
        changed=[i for i,(x,y) in enumerate(zip(left,right)) if x!=y]
        assert changed==list(range(A,B))
        changes[variant or 'native']=len(changed)
    for name in ('action','detail'):
        proof=read(QA/(name+'.json'))
        f=QA/proof['movie']
        assert sha(f)==proof['sha256']
        right='look10' if name=='action' else 'look9-DLSS'
        assert proof['sources']==[INPUT,files[right]['sha256']]
        assert len(set(frame_data(f,proof['frames'],30,1920,1080)))>.90*proof['frames']
        files[name]={'path':str(f.relative_to(ROOT)),'sha256':proof['sha256']}
    master=files['look10']['sha256']
    receipt=next(p for p in (HERE/'production/assemblies').glob('*/delivery.json') if read(p)['sha256']==master)
    meta=read(receipt)
    plan=receipt.parent/'config/assembly.json'
    assert meta['recipe']==sha(plan)
    qa=meta['qa']
    assert qa['remote_decode']['frames']==6884 and qa['remote_decode']['white_frames']==120
    assert qa['native_rendered_frames']==B-A
    assert sorted(k['tick'] for k in qa['outgoing_cut_holds'])==[5369,5597]
    samples={j['timeline_first']+int(k)-j['first']:v for j in read(plan)['jobs'].values() for k,v in j['replacements'].items()}
    assert sorted(samples)==list(range(A,B))
    assert all(abs(frame['time']-i/2)<1e-5 for i,frame in samples.items())
    for name,checksum in read(plan)['passes'].items():
        path=HERE/'production/passes'/name/'config/pass.json'
        assert sha(path)==checksum
        patch=read(path)
        folder='press' if patch['start']==A else 'impact'
        assert all(sha(HERE/folder/p)==sig for p,sig in patch['assets'].items())
    for f,start,end in ((ROOT/'R10-look10-highlights-4K60.mp4',5040,5760),
                        (QA/'production/wrestling-4K60.mp4',5180,5372),
                        (QA/'production/fall-4K60.mp4',5340,5628)):
        assert frame_data(f,end-start,60,3840,2160)==indexes['look10'][start:end]
        files[f.stem]=dict(path=str(f.relative_to(ROOT)),sha256=sha(f),source_ticks=[start,end])
    info.update(files=files,frame_count=6884,audio_packets=len(packets['look9']),original_audio=SOUND,
        changed=changes,render_devices=len(qa['render_devices']),receipt=str(receipt.relative_to(HERE)))
    (QA/'verified.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n')
    print({k:v for k,v in info.items() if k!='files'})
if __name__=='__main__':
    run()
