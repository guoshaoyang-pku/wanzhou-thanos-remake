"""Render bounded edits from frozen 30 Hz Blender scenes and splice them into the 60 Hz master."""
import argparse
import importlib.util
import math
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import time

sys.dont_write_bytecode=True

HERE=Path(__file__).resolve().parent
R10=HERE.parents[3]
CLOUD=R10/'ws/LOOKDEV/rollout/cloud'
OLD=CLOUD/'out/look6-4k60'
PREVIOUS=HERE.parents[1]/'look10/production'
PREVIOUS_DELIVERY=PREVIOUS/'assemblies/e9eef7cc96be2e6b'
PREVIOUS_CLUSTER='/data/r10render/look3/look10-4k60'
CLUSTER='/data/r10render/look3/look11-4k60'
SSH=['ssh','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=15','-o','ServerAliveCountMax=4']
MASTER=R10/'review/R10-full-look10-4K60-HEVC.mp4'
MASTER_SHA='09e5de7d48fa2021fc70ddedbe7a42741482005b0a99bccd8a73af23af4ec243'
AUDIO_SHA='d107f1cf213ffc3ac2d37ce016a7e479df95647db5e9462a14bdc7f33510fb48'
HOSTS={f'5090dv{i}' for i in range(22,28)}

def read(p):
    return json.loads(p.read_text())

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def write(path,body):
    path.write_text(json.dumps(body,sort_keys=True,indent=1)+'\n')

def call(args,**kwargs):
    return subprocess.run(args,check=True,text=True,**kwargs)

def network_call(args,**kwargs):
    for attempt in range(6):
        try:
            return call(args,**kwargs)
        except subprocess.CalledProcessError as exc:
            if exc.returncode not in (12,255) or attempt==5:raise
            time.sleep(2*(attempt+1))

def remote(h,cmd,**kwargs):
    assert h in HOSTS
    return network_call([*SSH,h,cmd],**kwargs)

def sync(src,dst):
    args=['rsync','-a','--partial-dir=.rsync-partial','-e',' '.join(SSH)]
    network_call([*args,'-ni',str(src),str(dst)],stdout=subprocess.DEVNULL,timeout=120)
    network_call([*args,str(src),str(dst)],timeout=1800)

def catalog():
    from baseline import catalog as load_look10
    return load_look10(sys.modules[__name__])

def run_parallel(values,action,limit=32):
    with ThreadPoolExecutor(max_workers=limit) as pool:
        return list(pool.map(action,values))

def install(local,remote_dir,hosts):
    files=sorted(p for p in local.rglob('*') if p.is_file() and p.name!='sha256.txt')
    (local/'sha256.txt').write_text(''.join(f'{sha(p)}  {p.relative_to(local)}\n' for p in files))
    def node(h):
        call(['ssh','-G',h],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        remote(h,'set -eu; hostname; whoami; pwd; findmnt -n -o TARGET,SOURCE,FSTYPE -T /data/r10render; df -hT /data/r10render | tail -1; nvidia-smi -L | head -1; test -x /data/r10render/blender-4.5.17-linux-x64/blender && mkdir -p '+remote_dir,timeout=70)
        shared='/cfs/guoshaoyang/wanzhou-thanos-remake/r10'
        mount=remote(h,'findmnt -n -o FSTYPE -T '+shared+' 2>/dev/null || true',capture_output=True).stdout.strip()
        if mount in ('nfs','nfs4'):
            remote(h,'test -w '+shared+' && mkdir -p '+shared+'/look11-transfer')
        sync(str(local)+'/',h+':'+remote_dir+'/')
        remote(h,'cd '+remote_dir+' && sha256sum -c sha256.txt >/dev/null')
    run_parallel(sorted(hosts),node)

def place(jobs,scene,avoid_hosts):
    def inspect(host):
        cmd='test -s '+shlex.quote(scene['remote'])+' && nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader,nounits'
        try:
            lines=remote(host,cmd,capture_output=True,timeout=12).stdout.splitlines()
        except (subprocess.CalledProcessError,subprocess.TimeoutExpired):
            return host,0
        count=sum(int(util)<10 and int(memory)<256 for util,memory in (line.split(',') for line in lines))
        return host,count
    available_hosts=sorted(HOSTS-set(avoid_hosts))
    if not available_hosts:raise ValueError('At least one render host is required')
    capacity=dict(run_parallel(available_hosts,inspect))
    assigned=dict.fromkeys(capacity,0)
    for row in jobs.values():
        home=row['home']
        if home in assigned and assigned[home]<capacity[home]:
            host=home
        else:
            host=max(capacity,key=lambda h:(capacity[h]-assigned[h],h==home))
        row['host']=host
        assigned[host]+=1
    print('CAPACITY',capacity,'PLACED',assigned,flush=True)

def forward(home,host,remote_base,receipt):
    # The native archives use node-local storage. Send spare-card output directly
    # along a streaming SSH pipe into the encoder's archive, without Mac scratch files.
    base=Path(remote_base)
    names=[str(Path(image['path']).relative_to(base)) for image in receipt['frames'].values()]
    shared=Path('/cfs/guoshaoyang/wanzhou-thanos-remake/r10/look11-transfer')
    archive=shared/base.parents[1].name/(base.name+f'-{host}-{os.getpid()}.tar')
    probe=shlex.join(['test','-w',str(shared)])+' && '+shlex.join(['findmnt','-T',str(shared),'-n','-o','FSTYPE'])
    def mounted(node):
        try:return remote(node,probe,capture_output=True,timeout=15).stdout.strip() in ('nfs','nfs4')
        except (subprocess.CalledProcessError,subprocess.TimeoutExpired):return False
    if all(run_parallel([home,host],mounted,2)):
        # Each input stays on its source disk and the encoder receives a local
        # copy. A private project directory on the farm NFS holds only the transfer.
        tmp=str(archive)+'.part'
        remote(host,' && '.join([shlex.join(['mkdir','-p',str(archive.parent)]),
                                 shlex.join(['tar','-C',str(base),'-cf',tmp,*names]),
                                 shlex.join(['mv','-f',tmp,str(archive)])]),timeout=600)
        remote(home,' && '.join([shlex.join(['mkdir','-p',str(base)]),
                                 shlex.join(['tar','-C',str(base),'-xf',str(archive)])]),timeout=600)
        remote(host,shlex.join(['rm','-f',str(archive)]))
        return
    src=shlex.join(['tar','-C',str(base),'-cf','-',*names])
    dest=f'mkdir -p {shlex.quote(str(base))} && tar -C {shlex.quote(str(base))} -xf -'
    for attempt in range(6):
        with subprocess.Popen([*SSH,host,src],stdout=subprocess.PIPE) as pull:
            with subprocess.Popen([*SSH,home,dest],stdin=pull.stdout) as push:
                pull.stdout.close()
                target_rc=push.wait(timeout=600)
            source_rc=pull.wait(timeout=600)
        if source_rc==target_rc==0:return
        if attempt==5:raise RuntimeError(f'Frame transfer failed: {host} to {home}')
        time.sleep(2*(attempt+1))

def dispatch(phase,root,remote_root,owners):
    jobs=read(root/'config/pass.json')['jobs'] if phase=='render' else {}
    def job(pair):
        key,h=pair
        print('JOB',phase,key,h,flush=True)
        cmd=shlex.join(['python3',remote_root+'/config/worker.py',phase,key])
        amendment=root/'relocation.json'
        def shifted():
            return phase=='render' and amendment.is_file() and key in read(amendment)['jobs']
        for attempt in range(6):
            if shifted():return
            try:
                call([*SSH,h,cmd],timeout=10800)
                break
            except subprocess.CalledProcessError as exc:
                if shifted():return
                if exc.returncode not in (12,255) or attempt==5:raise
                time.sleep(2*(attempt+1))
        if shifted():return
        folder='pieces' if phase=='render' else 'chunks'
        local=root/folder/key;local.mkdir(exist_ok=True,parents=True)
        remote_piece=f'{h}:{remote_root}/{folder}/{key}/'
        if phase=='render':
            tmp=local/'receipt.pending.json'
            sync(remote_piece+'pass-verified.json',tmp)
            if jobs[key]['home']!=h:
                forward(jobs[key]['home'],h,f'{remote_root}/{folder}/{key}',read(tmp))
            tmp.replace(local/'pass-verified.json')
        else:
            sync(remote_piece+'verified.json',local/'verified.json')
            sync(remote_piece+'chunk.mp4',local/'chunk.mp4')
            assert sha(local/'chunk.mp4')==read(local/'verified.json')['sha256']
        print('HARVEST',phase,key,h,flush=True)
    run_parallel(sorted(owners.items()),job,limit=8*len(HOSTS))

def render(args):
    baseline,rows=catalog()
    old_cues=read(OLD/'shot-overrides/config/overrides.json')['chunks']
    scene=baseline['scenes'][args.tag]
    assert scene['native_range'][0]*2<=args.start<=args.end<=scene['native_range'][1]*2+1
    assets=[Path(f).resolve(strict=True) for f in [args.patch,*args.asset]]
    assert len({p.name for p in assets})==len(assets) and assets[0].suffix=='.py'
    early=[]
    if args.before:
        early=[Path(f).resolve(strict=True) for f in [args.before,*args.before_asset]]
        assert early[0].suffix=='.py' and len({x.name for x in early})==len(early)
    elif args.before_asset:
        raise ValueError('--before-asset requires --before')
    extra_guards=set(args.guard)
    assert all(args.start<=t<=args.end and t%2 for t in extra_guards)
    under={}
    supersedes={}
    for ident in [*args.under_pass,*args.replace_pass]:
        previous=HERE/'passes'/ident
        proof=read(previous/'verified.json')
        recipe=read(previous/'config/pass.json')
        assert recipe['tag']==args.tag and sha(previous/'config/pass.json')==proof['recipe']
        supersedes[ident]=proof['recipe']
        if ident in args.under_pass:
            for job in recipe['jobs'].values():
                for tick in range(job['lo'],job['hi']+1):
                    if not args.start<=tick<=args.end:continue
                    setting=job['settings'][str(tick)]
                    assert tick not in under and not setting[3]
                    under[tick]=(ident,setting[1])
    jobs={}
    for name,row in rows.items():
        if row['tag']!=args.tag or row['first']>args.end or row['last']<args.start:continue
        lo=max(args.start,row['first']);hi=min(args.end,row['last'])
        changes=old_cues.get(name,{}).get('ticks',{})
        count=hi-lo+1
        n=math.ceil(count/8)
        for i in range(n):
            first=lo+count*i//n
            last=lo+count*(i+1)//n-1
            settings={}
            for t in range(first,last+1):
                cue=changes.get(str(t),{})
                inherited=row['inherited'].get(str(t))
                if args.omit_layer:
                    layers=(inherited or '').split('~')
                    assert layers[-1]==args.omit_layer, ('Unexpected ancestral top layer',t,layers)
                    inherited='~'.join(layers[:-1]) or None
                guard=cue.get('cut',False) or t in extra_guards or t in row['inherited_guards']
                if t in under:
                    assert inherited is None
                    inherited,under_guard=under[t]
                    guard=guard or under_guard
                source=row.get('source_exposure',{}).get(str(t),{})
                settings[t]=[source.get('lighting',cue.get('lighting','look6')),guard,
                             source.get('shadow_factor',row['factor']),inherited]
            jobs[f'{name}-t{first}-{last}']=dict(lo=first,hi=last,home=row['prior']['host'],chunk=name,settings=settings)
    reserved={'5090dv22','5090dv23'}
    if args.allow_dv22: reserved.discard('5090dv22')
    if args.allow_dv23: reserved.discard('5090dv23')
    render_hosts=sorted(HOSTS-reserved-set(args.avoid_host))
    assert render_hosts
    assert sum(r['hi']-r['lo']+1 for r in jobs.values())==args.end-args.start+1
    plan=dict(base_master=MASTER_SHA,base_assembly=PREVIOUS_DELIVERY.name,base_recipe=sha(OLD/'config/recipe.json'),tag=args.tag,start=args.start,
              end=args.end,scene=scene,omitted_top_layer=args.omit_layer,patch=assets[0].name,assets={f.name:sha(f) for f in assets},
              renderer=sha(HERE/'render_pass.py'),worker=sha(HERE/'worker.py'),jobs=jobs,supersedes=supersedes,render_hosts=render_hosts,canary=args.canary)
    if early:plan['before']=dict(patch=early[0].name,assets={f.name:sha(f) for f in early})
    ident=f'{args.tag}-{args.start}-{args.end}-'+hashlib.sha256(json.dumps(plan,sort_keys=True).encode()).hexdigest()[:16]
    root=HERE/'passes'/ident;cfg=root/'config';(cfg/'assets').mkdir(exist_ok=True,parents=True)
    inherited_ids={ident for job in jobs.values() for c in job['settings'].values() if c[3] for ident in c[3].split('~')}
    for old in inherited_ids:
        from baseline import pass_config
        source=pass_config(old)
        frozen=read(source/'pass.json')
        assert all(sha(source/'assets'/name)==digest for name,digest in frozen['assets'].items())
        inherited=cfg/'inherited'/old
        inherited.mkdir(parents=True,exist_ok=True)
        shutil.copy2(source/'pass.json',inherited/'pass.json')
        shutil.copytree(source/'assets',inherited/'assets',dirs_exist_ok=True)
    if early:
        folder=cfg/'before/assets'
        folder.mkdir(parents=True,exist_ok=True)
        for f in early:shutil.copy2(f,folder/f.name)
    write(cfg/'pass.json',plan)
    for p in assets:shutil.copy2(p,cfg/'assets'/p.name)
    for p in ('render_pass.py','worker.py'):shutil.copy2(HERE/p,cfg/p)
    print('PASS',ident,sha(cfg/'pass.json'),len(jobs),'pieces',render_hosts,flush=True)
    from scheduler import produce
    produce(sys.modules[__name__],root)
    return ident

def packets(path,channel):
    opts=['ffprobe','-v','error','-select_streams',channel,'-show_packets','-show_entries',
          'packet=pts,dts,duration,flags,data_hash','-show_data_hash','sha256','-of','json',str(path)]
    return json.loads(subprocess.check_output(opts))['packets']

def ranges(ticks):
    ordered=sorted(set(ticks))
    result=[]
    for t in ordered:
        if result and result[-1][1]==t:
            result[-1][1]=t+1
        else:
            result.append([t,t+1])
    return result


def verify_media(path,rows,edits):
    streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))['streams']
    v=next(s for s in streams if s['codec_type']=='video')
    assert (v['profile'],v['codec_tag_string'],v['time_base'],v['r_frame_rate'],v['nb_frames'],v['width'],v['height'])==('Main 10','hvc1','1/15360','60/1','6884',3840,2160)
    a=next(s for s in streams if s['codec_type']=='audio')
    assert a['codec_name']=='aac' and a['sample_rate']=='48000'
    assert packets(path,'a:0')==packets(MASTER,'a:0')
    audio=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:a:0','-c','copy','-f','hash','-hash','sha256','-'],text=True).strip().split('=')[-1]
    assert audio==AUDIO_SHA
    old=packets(MASTER,'v:0');new=packets(path,'v:0')
    assert len(old)==len(new)==6884
    assert all(p['pts']==i*256 and p['dts']==p['pts'] and p['duration']==256 for i,p in enumerate(new))
    touched=set()
    for key in edits:
        j=rows[key]
        first_replaced=min(map(int,edits[key]['replacements']))
        start=j['timeline_first'] + first_replaced - j['first']
        stop=j['timeline_first']+edits[key]['copy_tail_from']-j['first']
        touched.update(range(start,stop))
    for i,(original,candidate) in enumerate(zip(old,new,strict=True)):
        if i not in touched:assert original==candidate,('unapproved packet changed',i)
    changed=[i for i,(o,n) in enumerate(zip(old,new)) if o['data_hash']!=n['data_hash']]
    assert changed
    previous_plan=read(PREVIOUS_DELIVERY/'config/assembly.json')
    original_look10=set()
    selected=set()
    for key,row in previous_plan['jobs'].items():
        original_look10.update(row['timeline_first']+int(t)-row['first'] for t in row['replacements'])
    for key,row in edits.items():
        selected.update(row['timeline_first']+int(t)-row['first'] for t in row['replacements'])
    preserved_look10=original_look10-touched
    assert all(old[t]==new[t] for t in preserved_look10)

    assert selected<=touched and set(changed)<=touched
    return dict(audio=audio,native_60hz=ranges(selected),compression_60hz=ranges(touched),
                different_packets_60hz=ranges(changed),look10_render_packets_preserved=len(preserved_look10),look10_native_frames_reencoded_from_baseline=len((original_look10&touched)-selected),packet_identical_outside_chunks=len(old)-len(touched),different_video_packets=len(changed),video=v)

def compile_chunks(edits,root,cfg,rd):
    # The same verified encoded piece can serve a shot preview and the full edit.
    # Use the selected baseline, source frames and encoder revision as its identity.
    entries={};pending={}
    for key,row in edits.items():
        signature=dict(prior=row['prior']['sha256'],encoder=sha(HERE/'worker.py'),
                       replacements={t:v['sha256'] for t,v in row['replacements'].items()})
        signature=hashlib.sha256(json.dumps(signature,sort_keys=True).encode()).hexdigest()
        cache=HERE/'encoded'/signature
        local=root/'chunks'/key;local.mkdir(exist_ok=True,parents=True)
        entries[key]=cache
        if (cache/'verified.json').exists():
            rec=read(cache/'verified.json')
            assert rec['content_key']==signature and sha(cache/'chunk.mp4')==rec['sha256']
            target=local/'chunk.mp4'
            if not target.exists():os.link(cache/'chunk.mp4',target)
            assert sha(target)==rec['sha256']
            write(local/'verified.json',rec)
        else:
            pending[key]=row['prior']['host']
    if pending:
        install(cfg,rd+'/config',set(pending.values()))
        dispatch('encode',root,rd,pending)
        for key in pending:
            local=root/'chunks'/key;cache=entries[key];cache.mkdir(exist_ok=True,parents=True)
            rec=read(local/'verified.json')
            assert rec['sha256']==sha(local/'chunk.mp4')
            file=cache/'chunk.mp4'
            try:os.link(local/'chunk.mp4',file)
            except FileExistsError:assert sha(file)==rec['sha256']
            rec['content_key']=cache.name
            tmp=cache/f'verified-{os.getpid()}.json'
            write(tmp,rec);tmp.replace(cache/'verified.json')

def output_part(root,key):
    stitched=root/'chunks'/key/'approved-stitch.mp4'
    if stitched.is_file():return stitched
    retained=root/'chunks'/key/'retained.mp4'
    return retained if retained.is_file() else root/'chunks'/key/'chunk.mp4'

def stitch_previews(root,edits):
    from itertools import groupby
    origins={}
    for config in (HERE/'assemblies').glob('*/config/assembly.json'):
        plan=read(config)
        if len(plan['passes'])==1:
            origin=next(iter(plan['passes'].values()))
            origins[origin]=config.parent.parent
    result={}
    for key,row in edits.items():
        frames=row['replacements']
        if len(frames)!=row['last']-row['first']+1 or len({v['recipe'] for v in frames.values()})<2:continue
        here=root/'chunks'/key;expected=[];lines=[];sources=[];count=0;us=0
        for part,(recipe,frames_iter) in enumerate(groupby(range(row['first'],row['last']+1),key=lambda t:frames[str(t)]['recipe'])):
            selected=list(frames_iter);base=origins[recipe]
            source_plan=read(base/'config/assembly.json')['jobs'][key]
            assert all(source_plan['replacements'][str(t)]['sha256']==frames[str(t)]['sha256'] for t in selected)
            source=base/'chunks'/key/'chunk.mp4'
            proof=read(source.parent/'verified.json')
            assert proof['sha256']==sha(source)
            packets_in=packets(source,'v:0');offset=selected[0]-row['first']
            assert 'K' in packets_in[offset]['flags'],('Adjacent standalone edit has no random-access packet',key,offset)
            local=here/f'approved-{part}.mp4'
            call(['ffmpeg','-v','error','-xerror','-y','-i',str(source),'-ss',f'{offset/60:.9f}',
                  '-map','0:v','-frames:v',str(len(selected)),'-c:v','copy','-tag:v','hvc1','-video_track_timescale','15360',str(local)])
            count+=len(selected);end=(count*1_000_000+30)//60
            lines.append(f"file '{local}'\nduration {(end-us)/1e6:.6f}\n");us=end
            expected.extend(packets_in[offset:offset+len(selected)])
            sources.append(dict(first=selected[0],last=selected[-1],recipe=recipe,preview_chunk=proof['sha256']))
        idx=here/'approved.concat';idx.write_text(''.join(lines))
        output=here/'approved-stitch.mp4'
        call(['ffmpeg','-v','error','-xerror','-y','-f','concat','-safe','0','-i',str(idx),
              '-c:v','copy','-tag:v','hvc1','-video_track_timescale','15360',str(output)])
        assert packets(output,'v:0')==expected
        result[key]=dict(sha256=sha(output),sources=sources)
    return result

def retain_approved(root,rows,edits,requests):
    receipts=[]
    for first_s,last_s,ident in requests:
        first,last=int(first_s),int(last_s)
        donor=HERE/'assemblies'/ident
        proof=read(donor/'candidate-delivery.json')
        cfg=donor/'config/assembly.json'
        assert sha(cfg)==proof['recipe'] and sha(Path(proof['path']))==proof['sha256']
        catalog=read(cfg)['jobs']
        for key,row in edits.items():
            t0=row['timeline_first'];t1=row['timeline_last']
            if t1<first or t0>last:continue
            a=max(first,t0)-t0;b=min(last,t1)-t0+1;n=t1-t0+1
            here=root/'chunks'/key;active=here/'chunk.mp4'
            target=donor/'chunks'/key/'chunk.mp4' if key in catalog else Path(row['prior']['path'])
            src=packets(active,'v:0');ref=packets(target,'v:0')
            assert len(src)==len(ref)==n
            expected=src[:a]+ref[a:b]+src[b:]
            if expected==src:continue
            parts=[(active,0,a,src),(target,a,b,ref),(active,b,n,src)]
            lines=[];count=0;us=0
            for part_no,(media,lo,hi,pool) in enumerate(parts):
                if lo==hi:continue
                assert 'K' in pool[lo]['flags'],('requested retained material needs a closed input GOP',key,lo)
                path=here/f'retain-{part_no}.mp4'
                call(['ffmpeg','-v','error','-xerror','-y','-i',str(media),'-ss',f'{lo/60:.9f}',
                      '-map','0:v','-frames:v',str(hi-lo),'-c:v','copy','-tag:v','hvc1',
                      '-video_track_timescale','15360',str(path)])
                count+=hi-lo;end=(count*1_000_000+30)//60
                lines.append(f"file '{path}'\nduration {(end-us)/1e6:.6f}\n");us=end
            idx=here/'retain.concat';idx.write_text(''.join(lines))
            tmp=here/'retain.tmp.mp4'
            call(['ffmpeg','-v','error','-xerror','-y','-f','concat','-safe','0','-i',str(idx),
                  '-c:v','copy','-tag:v','hvc1','-video_track_timescale','15360',str(tmp)])
            assert packets(tmp,'v:0')==expected
            tmp.replace(here/'retained.mp4')
            write(here/'retained.json',dict(source=proof['sha256'],ticks=[t0+a,t0+b-1],sha256=sha(here/'retained.mp4')))
        receipts.append(dict(first=first,last=last,source=proof['path'],sha256=proof['sha256']))
    return receipts

def preview(args,rows,edits,root):
    chosen=[(k,r) for k,r in rows.items() if k in edits]
    assert all(a[1]['timeline_last']+1==b[1]['timeline_first'] for a,b in zip(chosen,chosen[1:]))
    lines=[];n=0;us=0
    for key,row in chosen:
        part=output_part(root,key)
        n+=row['last']-row['first']+1;end=(n*1_000_000+30)//60
        lines.append(f"file '{part}'\nduration {(end-us)/1e6:.6f}\n");us=end
    idx=root/'preview.concat';idx.write_text(''.join(lines))
    folder=R10/'review/qa/look11/production';folder.mkdir(exist_ok=True,parents=True)
    tmp=root/'context.tmp.mp4'
    start=chosen[0][1]['timeline_first']/60
    call(['ffmpeg','-v','error','-xerror','-y','-f','concat','-safe','0','-i',str(idx),'-ss',f'{start:.9f}','-i',str(MASTER),
          '-t',f'{n/60:.9f}','-map','0:v:0','-map','1:a:0','-c','copy','-tag:v','hvc1','-video_track_timescale','15360',
          '-movflags','+faststart',str(tmp)])
    stream=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-of','json',str(tmp)]))['streams'][0]
    assert (stream['profile'],stream['nb_frames'],stream['duration_ts'])==('Main 10',str(n),n*256)
    out=folder/(args.name+'-4K60.mp4');tmp.replace(out)
    print('CLIP',out,n,start,flush=True)

def measure_unchanged_tails(root, edits):
    origins={sha(config):config.parent.parent.name
             for config in (HERE/'assemblies').glob('*/config/assembly.json')}
    def check(item):
        key,row=item
        first=max(map(int,row['replacements']))+1
        stop=row['copy_tail_from']
        if first>=stop:
            return key,None
        start=first-row['first'];end=stop-row['first']
        receipt=read(root/'chunks'/key/'verified.json')
        origin=origins[receipt['recipe']]
        src=row['prior']['remote']+'/chunk.mp4'
        dst=f'{CLUSTER}/assemblies/{origin}/chunks/{key}/chunk.mp4'
        graph=(f'[0:v]trim=start_frame={start}:end_frame={end},setpts=PTS-STARTPTS[a];'
               f'[1:v]trim=start_frame={start}:end_frame={end},setpts=PTS-STARTPTS[b];[a][b]psnr=stats_file=-')
        cmd=shlex.join(['nice','-n','19','/data/r10render/look3/tools/ffmpeg','-v','error','-xerror',
                        '-threads','2','-i',src,'-threads','2','-i',dst,'-filter_complex_threads','2',
                        '-filter_complex',graph,'-an','-f','null','-'])
        native=Path(row['prior'].get('native_frames',row['prior']['remote']+'/frames'))
        checks=[row['source_exposure'][str(t)]['sha256']+'  '+str(native/f'f_{t:05d}.png')
                for t in range(first,stop) if row.get('source_exposure',{}).get(str(t),{}).get('sha256')]
        if checks:
            proof=shlex.join(['printf','%s\n',*checks])+' | sha256sum --check --quiet'
            cmd=proof+' && '+cmd
        output=remote(row['prior']['host'],cmd,capture_output=True,timeout=120).stdout
        values=[float(field.split(':')[1]) for line in output.splitlines() for field in line.split()
                if field.startswith('psnr_avg:')]
        assert len(values)==stop-first
        return key,dict(first=first,last=stop-1,minimum_db=min(values),maximum_db=max(values))
    return {key:record for key,record in run_parallel(edits.items(),check) if record}

def highlights(root,rows,edits,out=None):
    from context_clips import extract
    source=root/'R10-look11-check.mp4'
    dest=out or R10/'review/R10-look11-highlights-4K60.mp4'
    proof=extract(source,dest,5040,5760)
    print('CONTINUOUS_REVIEW',dest,proof['sha256'],flush=True)
    return proof

def resume(ident):
    from scheduler import produce
    produce(sys.modules[__name__],HERE/'passes'/ident)

def assemble(args):
    base,rows=catalog();edits={};runs={};sources={}
    remaining=set(args.passes);ordered=[]
    while remaining:
        ready=sorted(i for i in remaining if not (set(read(HERE/'passes'/i/'config/pass.json').get('supersedes',{})) & remaining))
        if not ready:raise ValueError('Circular pass precedence')
        ordered.extend(ready);remaining.difference_update(ready)
    for ident in ordered:
        root=HERE/'passes'/ident;proof=read(root/'verified.json');p=read(root/'config/pass.json')
        assert ident==proof['ident'] and sha(root/'config/pass.json')==proof['recipe']
        runs[ident]=proof['recipe']
        for key,r in p['jobs'].items():
            chunk=read(root/'pieces'/key/'pass-verified.json')
            assert chunk['recipe']==proof['recipe'] and set(map(int,chunk['frames']))==set(range(r['lo'],r['hi']+1))
            physical=r['chunk']
            j=edits.setdefault(physical,dict(rows[physical],replacements={}))
            assert j['prior']['host']==r['home']
            owners=sources.setdefault(physical,{})
            overlap=set(owners)&set(chunk['frames'])
            assert all(owners[t] in p.get('supersedes',{}) for t in overlap),f'Unspecified overlap in {key}'
            owners.update(dict.fromkeys(chunk['frames'],ident))
            j['replacements'].update(chunk['frames'])
    for j in edits.values():
        end=max(map(int,j['replacements']))
        j['copy_tail_from']=next((t for t in j['intra'] if t>end),j['last']+1)
    plan=dict(base_master=MASTER_SHA,passes=runs,jobs=edits,worker=sha(HERE/'worker.py'))
    if getattr(args,'retain',None):plan['retain']=args.retain
    if getattr(args,'stitch',False):plan['stitch']=True
    ident=hashlib.sha256(json.dumps(plan,sort_keys=True).encode()).hexdigest()[:16]
    root=HERE/'assemblies'/ident;cfg=root/'config';cfg.mkdir(parents=True,exist_ok=True)
    rd=CLUSTER+'/assemblies/'+ident
    write(cfg/'assembly.json',plan);shutil.copy2(HERE/'worker.py',cfg/'worker.py')
    from baseline import ensure_donors
    ensure_donors(sys.modules[__name__],edits)
    compile_chunks(edits,root,cfg,rd)
    retained=retain_approved(root,rows,edits,plan.get('retain',[]))
    stitched=stitch_previews(root,edits) if plan.get('stitch') else {}
    if args.action=='preview':
        return preview(args,rows,edits,root)
    idx=[];count=0;us=0
    for name,row in rows.items():
        part=output_part(root,name) if name in edits else Path(row['prior']['path'])
        assert row['timeline_first']==count
        count+=row['last']-row['first']+1;end=(count*1000000+30)//60
        idx.append(f"file '{part}'\nduration {(end-us)/1000000:.6f}\n");us=end
    assert count==6884
    index=root/'concat.txt';index.write_text(''.join(idx))
    tmp=root/'R10-look11-check.mp4'
    call(['ffmpeg','-v','error','-xerror','-y','-f','concat','-safe','0','-i',str(index),'-i',str(MASTER),
          '-map','0:v:0','-map','1:a:0','-c','copy','-tag:v','hvc1','-video_track_timescale','15360','-movflags','+faststart',str(tmp)])
    qa=verify_media(tmp,rows,edits)
    write(root/'matching-ranges.json',{name:qa[name] for name in
                                     ('native_60hz','compression_60hz','different_packets_60hz')})
    if stitched:qa['adjacent_preview_packets']=stitched
    if retained:
        final_packets=packets(tmp,'v:0')
        for proof in retained:
            first,last=proof['first'],proof['last']
            assert final_packets[first:last+1]==packets(proof['source'],'v:0')[first:last+1]
        qa['retained_approval']=retained
    qa['native_rendered_frames']=sum(len(row['replacements']) for row in edits.values())
    qa['render_devices']=sorted({(image['render_host'],image['gpu']) for row in edits.values()
                                 for image in row['replacements'].values()})
    qa['outgoing_cut_holds']=[dict(tick=int(t),camera=image['camera'],tag=row['tag'])
                               for row in edits.values() for t,image in row['replacements'].items() if image['cut_guard']]
    qa['baseline_source_frames_in_recoded_tails']=sum(row['copy_tail_from']-min(map(int,row['replacements']))-len(row['replacements'])
                                                       for row in edits.values())
    candidate=getattr(args,'candidate',False)
    qa['highlights']=highlights(root,rows,edits,root/'candidate-highlights.mp4' if candidate else None)
    qa['unchanged_tail_psnr']=measure_unchanged_tails(root,edits)
    for key,tail in qa['unchanged_tail_psnr'].items():
        assert tail['minimum_db']>=45, ('Source-only compression tail mismatch',key,tail)
    digest=sha(tmp);verify=CLOUD/'uhd60/verify_full.py'
    h=sorted({row['prior']['host'] for row in edits.values()})[0]
    def upload(host):
        remote(host,'mkdir -p '+rd+'/delivery')
        sync(tmp,host+':'+rd+'/delivery/')
        file=rd+'/delivery/'+tmp.name
        assert remote(host,shlex.join(['sha256sum',file]),capture_output=True).stdout.split()[0]==digest
        print('UPLOADED_CANDIDATE',host,file,digest,flush=True)
    distribution=sorted({h,'5090dv22'})
    run_parallel(distribution,upload)
    sync(verify,h+':'+rd+'/delivery/')
    output=remote(h,'cd '+rd+'/delivery && test "$(sha256sum '+tmp.name+" | cut -d' ' -f1)"+'" = '+digest+' && python3 verify_full.py '+tmp.name,
                  capture_output=True,timeout=3600)
    qa['remote_decode']=json.loads(output.stdout)
    deliver=CLUSTER+'/delivery/R10-full-look11-4K60-HEVC.mp4'
    if candidate:
        deliver=rd+'/delivery/'+tmp.name
        dest=root/'candidate-master.mp4'
    else:
        command=shlex.join(['mkdir','-p',str(Path(deliver).parent)])+' && '+shlex.join(['ln','-sfn',rd+'/delivery/'+tmp.name,deliver])
        run_parallel(distribution,lambda host:remote(host,command))
        dest=R10/'review/R10-full-look11-4K60-HEVC.mp4'
    qa['render_node_delivery']=dict(host=h,path=deliver)
    qa['distribution']=dict(hosts=distribution,path=deliver,sha256=digest)
    if dest.exists() and sha(dest)!=digest:raise FileExistsError(dest)
    tmp.replace(dest)
    write(root/('candidate-delivery.json' if candidate else 'delivery.json'),dict(path=str(dest),sha256=digest,bytes=dest.stat().st_size,qa=qa,
                                    passes=runs,changed_chunks=len(edits),recipe=sha(cfg/'assembly.json')))
    print('DELIVERED',dest,digest,flush=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser();c=cli.add_subparsers(dest='action',required=True)
    r=c.add_parser('render');r.add_argument('tag');r.add_argument('start',type=int);r.add_argument('end',type=int)
    r.add_argument('patch');r.add_argument('--asset',action='append',default=[])
    r.add_argument('--before',help='Apply an explicitly frozen new layer before the primary patch')
    r.add_argument('--before-asset',action='append',default=[])
    r.add_argument('--allow-dv22',action='store_true',help='Use the released cards on dv22 for this approved pass')
    r.add_argument('--allow-dv23',action='store_true',help='Use released dv23 devices for the approved pass')
    r.add_argument('--canary',action='store_true',help='Check the shortest real block before distributing the remaining exposures')
    r.add_argument('--omit-layer',help='Replace this exact signed top layer at every selected exposure')
    r.add_argument('--under-pass',action='append',default=[],help='Apply a frozen earlier pass inside its original tick range, before the new patch')
    r.add_argument('--replace-pass',action='append',default=[],help='New patch supersedes separately authored exposures from this pass')
    r.add_argument('--avoid-host',choices=sorted(HOSTS),action='append',default=[],help='Leave this render node available for an active shot review')
    r.add_argument('--preview',help='Build the named local 4K60 sound preview when all render parts return')
    r.add_argument('--guard',type=int,action='append',default=[],help='Outgoing half-tick requiring re-evaluation of cut hold after the new edit')
    a=c.add_parser('assemble');a.add_argument('passes',nargs='+');a.add_argument('--candidate',action='store_true',help='Validate a temporary complete master and highlights inside the assembly directory')
    a.add_argument('--stitch',action='store_true',help='Reuse each independent approved preview exactly at adjacent shot IDRs')
    a.add_argument('--retain',nargs=3,action='append',metavar=('START','END','CANDIDATE'),default=[],help='Keep approved candidate packets across a new adjacent edit')
    c.add_parser('audit')
    c.add_parser('resume').add_argument('ident')
    q=c.add_parser('preview');q.add_argument('name');q.add_argument('passes',nargs='+')
    opts=cli.parse_args()
    if opts.action=='render':
        ident=render(opts)
        if opts.preview and ident:assemble(argparse.Namespace(action='preview',passes=[ident],name=opts.preview))
    elif opts.action in ('assemble','preview'):assemble(opts)
    elif opts.action=='resume':resume(opts.ident)
    else:print('BASE_VERIFIED',MASTER_SHA,len(catalog()[1]))
