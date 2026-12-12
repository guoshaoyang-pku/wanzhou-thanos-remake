"""Replace signed camera exposures in an already delivered Look8 cut."""
import copy
import hashlib
import json
import os
import shlex
import shutil
import sys
from pathlib import Path

import pipeline as p
from final_excerpt import extract

BASE_ID='d98a150004531024'
BASE=p.HERE/'assemblies'/BASE_ID
REVIEW=p.R10/'review'
ARCHIVE=REVIEW/'qa/look8/archive'/BASE_ID
UNDER={'SEG5':'SEG5-5072-5369-1d0b74f718ad952d','SEG3':'SEG3-3556-3685-b37472f402162885'}
FILM='R10-full-look8-4K60-HEVC.mp4'
HIGHLIGHTS='R10-look8-highlights-4K60.mp4'


def fingerprint(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()[:16]


def link(source,target):
    if target.exists():
        assert p.sha(source)==p.sha(target)
    else:
        os.link(source,target)


def assets(ident):
    run=p.HERE/'passes'/ident
    receipt=p.read(run/'verified.json')
    recipe=p.read(run/'config/pass.json')
    assert receipt['ident']==ident and receipt['recipe']==p.sha(run/'config/pass.json')
    frames={}
    for k,j in recipe['jobs'].items():
        piece=p.read(run/'pieces'/k/'pass-verified.json')
        assert piece['recipe']==receipt['recipe']
        assert set(map(int,piece['frames']))==set(range(j['lo'],j['hi']+1))
        assert all(s[3]==UNDER[recipe['tag']] for s in j['settings'].values())
        frames.setdefault(j['chunk'],{}).update(piece['frames'])
    return receipt['recipe'],frames


def ready(items):
    base_proof=p.read(BASE/'delivery.json')
    original=ARCHIVE/FILM
    assert p.sha(original)==base_proof['sha256']
    assert p.sha(BASE/'config/assembly.json')==base_proof['recipe']
    plan=copy.deepcopy(p.read(BASE/'config/assembly.json'))
    _,rows=p.catalog()
    source_packets=p.packets(original,'v:0')
    original_audio=p.packets(original,'a:0')
    origins={p.sha(config):config.parent.parent.name for config in (p.HERE/'assemblies').glob('*/config/assembly.json')}
    changed={}
    patches={}
    for ident in items:
        recipe,by_chunk=assets(ident)
        patches[ident]=recipe
        for key,frames in by_chunk.items():
            old=plan['jobs'][key]
            if key not in changed:
                media=p.output_part(BASE,key)
                note=p.read(BASE/'chunks'/key/'verified.json')
                assert media.name=='chunk.mp4' and p.sha(media)==note['sha256']
                source=f"{p.CLUSTER}/assemblies/{origins[note['recipe']]}/chunks/{key}"
                prior=dict(path=str(media),host=old['prior']['host'],remote=source,sha256=note['sha256'])
                changed[key]=dict(old,prior=prior,replacements={})
            assert not (set(changed[key]['replacements'])&set(frames))
            for tick in frames:assert old['replacements'][tick]['recipe']==plan['passes'][UNDER[old['tag']]]
            changed[key]['replacements'].update(frames)
            old['replacements'].update(frames)
    for row in changed.values():
        last=max(map(int,row['replacements']))
        intra=[t for t in range(row['first'],row['last']+1) if 'K' in source_packets[row['timeline_first']+t-row['first']]['flags']]
        row['copy_tail_from']=next((t for t in intra if t>last),row['last']+1)
    encoding=dict(base_master=base_proof['sha256'],passes=patches,jobs=changed,worker=p.sha(p.HERE/'worker.py'),pickup=True)
    encode_id=fingerprint(encoding)
    enc=p.HERE/'assemblies'/encode_id
    cfg=enc/'config';cfg.mkdir(exist_ok=True,parents=True)
    p.write(cfg/'assembly.json',encoding)
    shutil.copy2(p.HERE/'worker.py',cfg/'worker.py')
    p.compile_chunks(changed,enc,cfg,f'{p.CLUSTER}/assemblies/{encode_id}')

    plan['passes'].update(patches)
    plan['pickup']=dict(parent_assembly=BASE_ID,parent_master=base_proof['sha256'],encoding=encode_id,patches=patches)
    final_id=fingerprint(plan);root=p.HERE/'assemblies'/final_id
    cfg=root/'config';cfg.mkdir(exist_ok=True,parents=True);p.write(cfg/'assembly.json',plan)
    for key in plan['jobs']:
        dst=root/'chunks'/key;dst.mkdir(exist_ok=True,parents=True)
        home=enc if key in changed else BASE
        link(home/'chunks'/key/'chunk.mp4',dst/'chunk.mp4')
        for name in ['verified.json','retained.json','approved-stitch.mp4','retained.mp4']:
            if (home/'chunks'/key/name).exists():link(home/'chunks'/key/name,dst/name)
    lines=[];count=0;us=0
    for k,j in rows.items():
        assert j['timeline_first']==count
        media=p.output_part(root,k) if k in plan['jobs'] else Path(j['prior']['path'])
        count+=j['last']-j['first']+1;end=(count*1000000+30)//60
        lines.append(f"file '{media}'\nduration {(end-us)/1e6:.6f}\n");us=end
    assert count==6884;idx=root/'concat.txt';idx.write_text(''.join(lines))
    tmp=root/'R10-look8-check.mp4'
    p.call(['ffmpeg','-v','error','-xerror','-y','-f','concat','-safe','0','-i',str(idx),'-i',str(original),
            '-map','0:v','-map','1:a','-c','copy','-tag:v','hvc1','-video_track_timescale','15360','-movflags','+faststart',str(tmp)])
    new=p.packets(tmp,'v:0')
    assert p.packets(tmp,'a:0')==original_audio
    permissible=set();native_ticks=set()
    for j in changed.values():
        native_ticks.update(map(int,j['replacements']))
        permissible.update(range(min(map(int,j['replacements'])),j['copy_tail_from']))
    diff={i for i,(a,b) in enumerate(zip(source_packets,new,strict=True)) if a!=b}
    assert diff and diff<=permissible
    qa=p.verify_media(tmp,rows,plan['jobs'])
    frames={int(t):v for j in plan['jobs'].values() for t,v in j['replacements'].items()}
    qa.update(native_rendered_frames=len(frames),render_devices=sorted({(i['render_host'],i['gpu']) for i in frames.values()}),
              outgoing_cut_holds=[dict(tick=int(t),camera=v['camera'],tag=j['tag']) for j in plan['jobs'].values()
                                  for t,v in j['replacements'].items() if v['cut_guard']],
              baseline_source_frames_in_recoded_tails=base_proof['qa']['baseline_source_frames_in_recoded_tails'],
              unchanged_tail_psnr=base_proof['qa']['unchanged_tail_psnr'],
              adjacent_preview_packets=base_proof['qa']['adjacent_preview_packets'])
    qa['pickup']=dict(rendered_ticks=sorted(native_ticks),changed_video_packets=sorted(diff),
                      source=base_proof['sha256'],all_other_packets_bit_identical=len(new)-len(diff),
                      unchanged_tail_psnr=p.measure_unchanged_tails(enc,changed))
    hi=root/'new-highlights.mp4'
    qa['highlights']=p.highlights(root,rows,plan['jobs'],hi)
    assert [i['data_hash'] for i in p.packets(hi,'v:0')]==[new[t]['data_hash'] for a,b in qa['highlights']['source_ranges_60fps'] for t in range(a,b)]
    digest=p.sha(tmp);h='5090dv22';rd=f'{p.CLUSTER}/assemblies/{final_id}/delivery'
    p.remote(h,'mkdir -p '+rd)
    for file in (tmp,p.CLOUD/'uhd60/verify_full.py',p.HERE/'pickup_luma.py'):p.sync(file,h+':'+rd+'/')
    remote_video=rd+'/'+tmp.name
    assert p.remote(h,shlex.join(['sha256sum',remote_video]),capture_output=True).stdout.split()[0]==digest
    print('REMOTE_READY',h,remote_video,digest,flush=True)
    prevremote=f'{p.CLUSTER}/assemblies/{BASE_ID}/delivery/R10-look8-check.mp4'
    luma=p.remote(h,shlex.join(['python3',rd+'/pickup_luma.py',prevremote,remote_video,*map(str,sorted(native_ticks))]),capture_output=True,timeout=240)
    qa['pickup']['luma']=json.loads(luma.stdout)
    verify=p.remote(h,shlex.join(['python3',rd+'/verify_full.py',remote_video]),capture_output=True,timeout=3600)
    qa['remote_decode']=json.loads(verify.stdout)
    qa['highlights']['path']=str(REVIEW/HIGHLIGHTS)
    canon=f'{p.CLUSTER}/delivery/{FILM}'
    qa['render_node_delivery']=dict(host=h,path=canon)
    if p.sha(REVIEW/FILM) not in (base_proof['sha256'],digest):raise RuntimeError('Published master changed while the pickup was running')
    receipt=dict(path=str(REVIEW/FILM),sha256=digest,bytes=tmp.stat().st_size,qa=qa,
                 passes=plan['passes'],changed_chunks=len(plan['jobs']),recipe=p.sha(cfg/'assembly.json'))
    # Old master and its hashes are archived in an independent APFS clone.
    hi.replace(REVIEW/HIGHLIGHTS);tmp.replace(REVIEW/FILM)
    p.remote(h,shlex.join(['ln','-sfn',remote_video,canon]))
    p.write(root/'delivery.json',receipt)
    extract(root/'delivery.json')
    for name,first,last in [('shield-lock',5052,5372),('shield-lock-coplanar',5052,5372),
                            ('overhead-shield',3536,3696),('shield',3536,3696)]:
        extract(root/'delivery.json',first,last,name,name+'-final-context')
    print('PICKUP_DELIVERED',root,receipt['path'],digest,flush=True)
    return root


if __name__=='__main__':ready(sys.argv[1:])
