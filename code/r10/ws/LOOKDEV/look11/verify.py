"""Check poses, composition inputs, original audio, coded ranges and DLAA provenance."""
from pathlib import Path
import sys
import json
import subprocess

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'look8'))
from check_delivery import sha, frame_data, probe
ROOT = HERE.parents[2]/'review'
QA = ROOT/'qa/look11'
INPUT = '09e5de7d48fa2021fc70ddedbe7a42741482005b0a99bccd8a73af23af4ec243'
SOUND = 'd107f1cf213ffc3ac2d37ce016a7e479df95647db5e9462a14bdc7f33510fb48'

def read(path):
    return json.loads(path.read_text())

def ticks(ranges):
    return {n for a,b in ranges for n in range(a,b)}

def contact():
    folder = HERE/'impact'
    expected = {s.split()[1]:s.split()[0] for s in (folder/'script.sha256').read_text().splitlines()}
    result = {s.split()[1]:s.split()[0] for s in (folder/'result.sha256').read_text().splitlines()}
    for k in ['ignite.py','contacts.json','after_contact.py','drive.py','watch.py','launch.sh']:
        assert sha(folder/k)==expected[k]
    for k in ['ground9.py','clash.py','poses.json','fall.py','fall.json','valid.py']:
        assert sha(HERE.parent/'look10/impact'/k)==expected[k]
    assert sha(folder/'contact-check.json')==result['auditcheck5-check.json']
    rows = read(folder/'contact-check.json')
    assert [r[0] for r in rows]==list(range(5370,5598))
    assert [r[0] for r in rows if r[1]]==list(range(5372,5467))
    assert all(not any(r[3:11]) and r[11]>=0 and r[12]<.00001 for r in rows)
    # Validate final combined pose and new hand trajectory, not just the contact bake.
    plant = HERE/'plant'
    for name in ('script','result'):
        for line in (plant/(name+'.sha256')).read_text().splitlines():
            digest, f=line.split()
            if not f.endswith(('.json','.py','.sh')):continue
            path=next(x/f for x in (plant,folder,HERE.parent/'look10/impact') if (x/f).exists())
            assert sha(path)==digest, f
    hits=read(plant/'auditfinal4-check.json')
    feet=read(plant/'auditfinal4-plant-check.json')
    assert [v[0] for v in feet]==[v[0] for v in hits]==list(range(5370,5598))
    assert [v[0] for v in hits if v[1]]==list(range(5371,5454))
    for v,k in zip(hits,feet):
        assert not any(v[3:11]) and v[11]>=0 and v[12]<1e-5
        if v[0]>5453: assert not (v[2] or v[13])
        assert 0<=min(k[1],k[2])<=.0031
        if v[0]<=5444 or v[0]>=5480:
            assert max(k[1],k[2])<=.0031
        assert all(0<v<1 for xy in k[5:8] for v in xy[:2])
    brace=read(HERE/'stance/stance-audit.json')
    assert [v['tick'] for v in brace]==list(range(5210,5370))
    for row in brace:
        assert row['hub_error']<.0001 and row['phase_error_rad']<.0001
        for side,land in [('右',5220),('左',5230)]:
            boot=row['feet'][side]
            if row['tick']>=land: assert 0<=boot['z']<.0006
            assert all(0<x<1 for x in boot['uv'])
    return dict(stance_samples=len(brace),planted_at=[5220,5230],fall_samples=len(hits),
        chest_overlap_inclusive=[5371,5453],chest_overlap_frames=83,
        max_plane_sine=max(r[12] for r in hits),unexpected_intersections=0,
        boot_support_max_m=max(min(k[1:3]) for k in feet))

def pulse():
    folder=HERE/'pulse'
    for name in ('script','result'):
        for line in (folder/(name+'.sha256')).read_text().splitlines():
            digest, f=line.split()
            if f.endswith('.log'):continue
            path=next(x/f for x in (folder,HERE/'ground',HERE/'stance') if (x/f).exists())
            assert sha(path)==digest, f
    motion=read(folder/'auditkick2-reaction.json')
    mesh=read(folder/'audit1.json')
    assert [v['tick'] for v in mesh]==[r[0] for r in motion]==list(range(5210,5370))
    for row,v in zip(mesh,motion):
        assert len(row['hits'])==8 and not any(row['hits']) and not row['weapon_nonhand']
        assert .0038<row['gap_m']<.0062 and row['plane_axis_deg']<.0001
        assert row['hub_offset_m']<1e-5 and abs(row['wrist_grip_m']-.05794)<.00002
        assert all(0<x<1 for head in row['head_uv'] for x in head)
        assert max(v[3:7])<1e-5
        for side,land in [(7,5220),(8,5230)]:
            if v[0]>=land: assert 0<=v[side]<.0006
    beats=(5221,5232,5243,5254,5268,5280,5290,5304,5317,5329,5340,5354,5364)
    peak={t:max(v[1][0] for v in motion if t<=v[0]<=t+6) for t in beats}
    assert all(.04<peak[t]<.26 for t in beats)
    assert [t for t in beats if peak[t]>.18]==[5232,5254,5290,5340]
    return dict(pulse_samples=len(mesh),accents=len(beats),head_recoil_x_m=peak,
                max_hub_error_m=max(v[4] for v in motion),
                max_wrist_error_m=max(v[3] for v in motion))

def reaction():
    flash=read(HERE/'recoil/final-pose.json')
    assert [r['t'] for r in flash]==list(range(4356,4463))
    start=flash[0]['left']
    by_tick={r['t']:r for r in flash}
    assert not by_tick[4398]['visible'] and by_tick[4409]['visible']
    retreat=by_tick[4436]['left'][0]-start[0]
    lift=max(by_tick[t]['left'][2] for t in range(4410,4436))-start[2]
    assert .4<retreat<.52 and .09<lift<.13
    assert all(60<r['elbow']<120 for r in flash)
    clearance=read(HERE/'recoil/clearance-arm.json')
    assert all(no==0 for row in clearance.values() for no,*_ in row)
    near=min((row[0][1],int(tick)) for tick,row in clearance.items())
    assert abs(near[1]-4409)<=1
    jump=read(QA/'launch/contact-audit.json')
    assert jump['new_ticks_inclusive']==[5072,5091]
    for sole in jump['sole_min_z_m'].values():
        assert len(sole)==20 and min(sole)>=0 and max(sole[:5])<.007 and sole[12]>.20
    assert max(jump['old_match_5092_through_5096'].values())<.00001
    return dict(ankle_retreat_m=round(retreat,4),ankle_rise_m=round(lift,4),
                flash_tick=4409,closest_sample_tick=near[1],launch=[5072,5091])

def soundtrack(f):
    digest = subprocess.check_output(['ffmpeg','-v','error','-i',str(f),'-map','0:a:0',
        '-c','copy','-f','hash','-hash','sha256','-'],text=True).strip().split('=')[-1]
    assert digest==SOUND
    return probe(f,'-select_streams','a:0','-show_packets','-show_entries',
                 'packet=pts,dts,duration,data_hash','-show_data_hash','sha256')['packets']

def native(master):
    record=next(p for p in (HERE/'production/assemblies').glob('*/delivery.json') if read(p)['sha256']==master)
    receipt=read(record)
    cfg=record.parent/'config/assembly.json'
    assert receipt['recipe']==sha(cfg)
    plan=read(cfg)
    qa=receipt['qa']
    assert plan['base_master']==INPUT and qa['remote_decode']['frames']==6884
    assert qa['remote_decode']['white_frames']==120
    authored=ticks(qa['native_60hz'])
    authorized=[[1486,1522],[2770,2866],[2958,3028],[4356,4462],[5072,5092],[5210,5598]]
    assert authored==ticks(authorized) and len(authored)==716
    assert len(authored)==qa['native_rendered_frames']
    actual=set()
    for chunk in plan['jobs'].values():
        for n,image in chunk['replacements'].items():
            tick=chunk['timeline_first']+int(n)-chunk['first']
            assert tick not in actual and abs(image['time']-int(n)/2)<.0001
            actual.add(tick)
    assert actual==authored
    kick=0
    for name,digest in plan['passes'].items():
        conf=HERE/'production/passes'/name/'config/pass.json'
        assert sha(conf)==digest
        spec=read(conf)
        if spec['start']==5210:
            assert spec['end']==5369 and spec['patch']=='kick.py'
            assert {'kick.py','kick.json','teeth.py'}<=set(spec['assets'])
            kick+=1
        for f,h in spec['assets'].items():
            assert sha(conf.parent/'assets'/f)==h
            if f in ('kick.py','kick.json','teeth.py'):
                assert sha(HERE/'pulse'/f)==h
            if 'plant.py' in spec['assets'] and f in ('ignite.py','contacts.json','after_contact.py'):
                assert sha(HERE/'impact'/f)==h
            if f in ('plant.py','plant.json','stance.py','stance.json','recoil.py','recoil_keys.json','launch.json','launch.py'):
                assert sha(HERE/f.split('_')[0].split('.')[0]/f)==h
    assert kick==1
    return qa,record

def dlss(files,qa):
    folder=HERE/'dlss'
    d=read(folder/'delivery.json')
    r=read(folder/'receipts.json')
    dec=read(folder/'full-decode.json')
    assert files['native']['sha']==d['input_sha256']==r['input_sha256']
    assert files['dlss']['sha']==d['output_sha256']==r['master_sha256']
    assert r['baseline_dlaa_sha256']==files['prior_dlss']['sha']
    assert dec['decoded_input_frames']==dec['decoded_dlaa_frames']==6884
    assert dec['tail_10bit']==dict(frames=120,range_y=[940,940],range_chroma=[512,512])
    assert ticks(r['approved_ranges'])==ticks(qa['native_60hz'])
    p=0
    for part in r['parts']:
        assert part['start']==p
        p=part['end']
        if part['method']=='NGX':
            a=part['source']
            assert a['runner_sha256']==r['runner_sha256'] and a['input_sha256']==d['input_sha256']
            assert a['start']==part['start'] and a['end']==p
            assert a['eval_count']==p-part['guide_start']
    assert p==6884
    return r['dlaa_output_intervals']

def run():
    info=contact()
    info.update(reaction())
    info.update(pulse())
    files={};frames={};original=None
    for label,version in [('prior','look10'),('native','look11'),('prior_dlss','look10-DLSS'),('dlss','look11-DLSS')]:
        f=ROOT/f'R10-full-{version}-4K60-HEVC.mp4'
        v=probe(f,'-select_streams','v:0','-show_streams')['streams'][0]
        assert (v['codec_tag_string'],v['pix_fmt'],v['color_transfer'])==('hvc1','yuv420p10le','iec61966-2-1')
        frames[label]=frame_data(f,6884,60,3840,2160)
        payload=soundtrack(f)
        if original is None:original=payload
        assert payload==original
        files[label]=dict(file=f.name,sha=sha(f),size=f.stat().st_size)
    assert files['prior']['sha']==INPUT
    qa,record=native(files['native']['sha'])
    intervals=dlss(files,qa)
    for old,new,allowed in [('prior','native',qa['compression_60hz']),('prior_dlss','dlss',intervals)]:
        changed={i for i,(x,y) in enumerate(zip(frames[old],frames[new])) if x!=y}
        assert changed<=ticks(allowed) and set(range(5372,5467))<=changed
        files[new].update(changed=len(changed),identical=6884-len(changed))
    excerpt=read(QA/'excerpt.json')
    assert excerpt['master_sha256']==files['dlss']['sha']
    for key,proof in [('native',qa['highlights']),('dlss',excerpt)]:
        f=Path(proof['path'])
        a,b=proof['source_ranges_60fps'][0]
        assert sha(f)==proof['sha256'] and frame_data(f,b-a,60,3840,2160)==frames[key][a:b]
        files[key+'_excerpt']=dict(file=f.name,sha=sha(f))
    raw=read(QA/'recoil-native.json')
    rawclip=Path(raw['path'])
    assert raw['master_sha256']==files['native']['sha'] and sha(rawclip)==raw['sha256']
    assert frame_data(rawclip,220,60,3840,2160)==frames['native'][4318:4538]
    files['native_recoil']=dict(file=rawclip.name,sha=sha(rawclip))
    recoil=read(QA/'recoil-excerpt.json')
    assert recoil['master_sha256']==files['dlss']['sha']
    cut=Path(recoil['path'])
    assert sha(cut)==recoil['sha256']
    assert frame_data(cut,220,60,3840,2160)==frames['dlss'][4318:4538]
    comparison=read(QA/'recoil.json')
    assert comparison['sources']==[INPUT,files['native']['sha']]
    short=QA/comparison['movie']
    assert sha(short)==comparison['sha256']
    assert len(set(frame_data(short,106,30,1920,1080)))>100
    files['recoil_excerpt']=dict(file=cut.name,sha=sha(cut))
    files['recoil_split']=dict(file=short.name,sha=sha(short))
    excerpt=read(QA/'combo-excerpt.json')
    take=Path(excerpt['path'])
    assert excerpt['master_sha256']==files['dlss']['sha'] and sha(take)==excerpt['sha256']
    assert frame_data(take,388,60,3840,2160)==frames['dlss'][5210:5598]
    files['combo_excerpt']=dict(file=take.name,sha=sha(take))
    combo=read(QA/'combo.json')
    test=QA/combo['movie']
    sources=[QA/'production'/sub/'press-4K60.mp4' for sub in ('s3-first','s3-combo')]
    assert combo['sha256']==sha(test) and combo['sources']==[sha(p) for p in sources]
    assert frame_data(sources[1],192,60,3840,2160)[30:190]==frames['native'][5210:5370]
    assert len(set(frame_data(test,160,30,1920,1080)))>155
    files['combo_split']=dict(file=test.name,sha=sha(test))
    split=read(QA/'contact.json')
    assert split['sources']==[INPUT,files['native']['sha']]
    movie=QA/split['movie']
    assert split['sha256']==sha(movie)
    assert len(set(frame_data(movie,388,30,1920,1080)))>376
    info.update(frames=6884,audio_packets=len(original),audio_sha256=SOUND,rendered=qa['native_rendered_frames'],
                devices=len(qa['render_devices']),native_ranges=qa['native_60hz'],coded_ranges=qa['compression_60hz'],
                dlaa_ranges=intervals,manifest=str(record.relative_to(HERE)),comparison=sha(movie))
    print(info)
    (QA/'verified.json').write_text(json.dumps(dict(**info,files=files),indent=2)+'\n')
if __name__=='__main__':run()
