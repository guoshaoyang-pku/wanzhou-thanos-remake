"""Render bounded edits from frozen 30 Hz Blender scenes and splice them into the 60 Hz master."""
import argparse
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

HERE=Path(__file__).resolve().parent
R10=HERE.parents[3]
CLOUD=R10/'ws/LOOKDEV/rollout/cloud'
OLD=CLOUD/'out/look6-4k60'
CLUSTER='/data/r10render/look3/look7-4k60'
SSH=['ssh','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=15','-o','ServerAliveCountMax=4']
MASTER=R10/'review/R10-full-look6-4K60-HEVC.mp4'
MASTER_SHA='ae4445f7a2ec9418952b4bc7c03c085dc59f643bd0d0545ae1d227ef00b925f6'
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
    receipt=read(OLD/'delivery.json')
    assert sha(MASTER)==MASTER_SHA==receipt['sha256']
    assert sha(OLD/'config/recipe.json')==receipt['recipe']
    assert sha(OLD/'shot-overrides/config/overrides.json')==receipt['shot_override_recipe']
    baseline=read(OLD/'config/recipe.json')
    jobs=sorted(baseline['jobs'],key=lambda j:j['timeline_first'])
    archives=read(OLD/'native-exposures.json')
    files=[Path(shlex.split(l)[1]) for l in (OLD/'verified-concat.txt').read_text().splitlines() if l.startswith('file ')]
    result={}
    for j,f in zip(jobs,files,strict=True):
        key=f"{j['tag']}_{j['first']}_{j['last']}"
        assert f.stem==key
        native=archives[key];prior=native.get('final_override',native)
        checksum=prior.get('sha256',prior.get('media_sha256'))
        assert sha(f)==checksum
        result[key]=dict(j,prior=dict(host=prior['host'],remote=prior['remote'],sha256=checksum,path=str(f)),
                         factor=native.get('shadow_factor',1.0))
    return baseline,result

def run_parallel(values,action,limit=32):
    with ThreadPoolExecutor(max_workers=limit) as pool:
        return list(pool.map(action,values))

def install(local,remote_dir,hosts):
    files=sorted(p for p in local.rglob('*') if p.is_file() and p.name!='sha256.txt')
    (local/'sha256.txt').write_text(''.join(f'{sha(p)}  {p.relative_to(local)}\n' for p in files))
    def node(h):
        call(['ssh','-G',h],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        remote(h,'set -eu; hostname; whoami; pwd; findmnt -n -o TARGET,SOURCE,FSTYPE -T /data/r10render; df -hT /data/r10render | tail -1; nvidia-smi -L | head -1; test -x /data/r10render/blender-4.5.17-linux-x64/blender && mkdir -p '+remote_dir,timeout=70)
        sync(str(local)+'/',h+':'+remote_dir+'/')
        remote(h,'cd '+remote_dir+' && sha256sum -c sha256.txt >/dev/null')
    run_parallel(sorted(hosts),node)

def dispatch(phase,root,remote_root,owners):
    def job(pair):
        key,h=pair
        print('JOB',phase,key,h,flush=True)
        remote(h,shlex.join(['python3',remote_root+'/config/worker.py',phase,key]),timeout=10800)
        folder='pieces' if phase=='render' else 'chunks'
        local=root/folder/key;local.mkdir(exist_ok=True,parents=True)
        remote_piece=f'{h}:{remote_root}/{folder}/{key}/'
        if phase=='render':
            sync(remote_piece+'pass-verified.json',local/'pass-verified.json')
        else:
            sync(remote_piece+'verified.json',local/'verified.json')
            sync(remote_piece+'chunk.mp4',local/'chunk.mp4')
            assert sha(local/'chunk.mp4')==read(local/'verified.json')['sha256']
        print('HARVEST',phase,key,h,flush=True)
    run_parallel(sorted(owners.items()),job)

def render(args):
    baseline,rows=catalog()
    old_cues=read(OLD/'shot-overrides/config/overrides.json')['chunks']
    scene=baseline['scenes'][args.tag]
    assert scene['native_range'][0]*2<=args.start<=args.end<=scene['native_range'][1]*2+1
    assets=[Path(f).resolve(strict=True) for f in [args.patch,*args.asset]]
    assert len({p.name for p in assets})==len(assets) and assets[0].suffix=='.py'
    extra_guards=set(args.guard)
    assert all(args.start<=t<=args.end and t%2 for t in extra_guards)
    jobs={}
    for name,row in rows.items():
        if row['tag']!=args.tag or row['first']>args.end or row['last']<args.start:continue
        lo=max(args.start,row['first']);hi=min(args.end,row['last'])
        changes=old_cues.get(name,{}).get('ticks',{})
        settings={}
        for t in range(lo,hi+1):
            cue=changes.get(str(t),{})
            settings[t]=[cue.get('lighting','look6'),cue.get('cut',False) or t in extra_guards,row['factor']]
        jobs[name]=dict(lo=lo,hi=hi,host=row['prior']['host'],settings=settings)
    assert sum(r['hi']-r['lo']+1 for r in jobs.values())==args.end-args.start+1
    plan=dict(base_master=MASTER_SHA,base_recipe=sha(OLD/'config/recipe.json'),tag=args.tag,start=args.start,
              end=args.end,scene=scene,patch=assets[0].name,assets={f.name:sha(f) for f in assets},
              renderer=sha(HERE/'render_pass.py'),worker=sha(HERE/'worker.py'),jobs=jobs)
    ident=f'{args.tag}-{args.start}-{args.end}-'+hashlib.sha256(json.dumps(plan,sort_keys=True).encode()).hexdigest()[:16]
    root=HERE/'passes'/ident;cfg=root/'config';(cfg/'assets').mkdir(exist_ok=True,parents=True)
    write(cfg/'pass.json',plan)
    for p in assets:shutil.copy2(p,cfg/'assets'/p.name)
    for p in ('render_pass.py','worker.py'):shutil.copy2(HERE/p,cfg/p)
    owners={k:j['host'] for k,j in jobs.items()};rd=CLUSTER+'/passes/'+ident
    print('PASS',ident,sha(cfg/'pass.json'),len(owners),'pieces',len({*owners.values()}),'nodes',flush=True)
    install(cfg,rd+'/config',set(owners.values()))
    dispatch('render',root,rd,owners)
    write(root/'verified.json',dict(ident=ident,recipe=sha(cfg/'pass.json'),ticks=args.end-args.start+1))
    print('PASS_READY',ident,flush=True)

def packets(path,channel):
    opts=['ffprobe','-v','error','-select_streams',channel,'-show_packets','-show_entries',
          'packet=pts,dts,duration,flags,data_hash','-show_data_hash','sha256','-of','json',str(path)]
    return json.loads(subprocess.check_output(opts))['packets']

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
        touched.update(range(start,j['timeline_last']+1))
    for i,(original,candidate) in enumerate(zip(old,new,strict=True)):
        if i not in touched:assert original==candidate,('unapproved packet changed',i)
    changed=[i for i,(o,n) in enumerate(zip(old,new)) if o['data_hash']!=n['data_hash']]
    assert changed
    return dict(audio=audio,packet_identical_outside_chunks=len(old)-len(touched),different_video_packets=len(changed),video=v)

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

def preview(args,rows,edits,root):
    chosen=[(k,r) for k,r in rows.items() if k in edits]
    assert all(a[1]['timeline_last']+1==b[1]['timeline_first'] for a,b in zip(chosen,chosen[1:]))
    lines=[];n=0;us=0
    for key,row in chosen:
        part=root/'chunks'/key/'chunk.mp4'
        n+=row['last']-row['first']+1;end=(n*1_000_000+30)//60
        lines.append(f"file '{part}'\nduration {(end-us)/1e6:.6f}\n");us=end
    idx=root/'preview.concat';idx.write_text(''.join(lines))
    folder=R10/'review/qa/look7';folder.mkdir(exist_ok=True,parents=True)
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
        if first>row['last']:
            return key,None
        start=first-row['first']
        receipt=read(root/'chunks'/key/'verified.json')
        origin=origins[receipt['recipe']]
        src=row['prior']['remote']+'/chunk.mp4'
        dst=f'{CLUSTER}/assemblies/{origin}/chunks/{key}/chunk.mp4'
        graph=(f'[0:v]trim=start_frame={start},setpts=PTS-STARTPTS[a];'
               f'[1:v]trim=start_frame={start},setpts=PTS-STARTPTS[b];[a][b]psnr=stats_file=-')
        cmd=shlex.join(['nice','-n','19','/data/r10render/look3/tools/ffmpeg','-v','error','-xerror',
                        '-threads','2','-i',src,'-threads','2','-i',dst,'-filter_complex_threads','2',
                        '-filter_complex',graph,'-an','-f','null','-'])
        output=remote(row['prior']['host'],cmd,capture_output=True,timeout=120).stdout
        values=[float(field.split(':')[1]) for line in output.splitlines() for field in line.split()
                if field.startswith('psnr_avg:')]
        assert len(values)==row['last']-first+1
        return key,dict(first=first,last=row['last'],minimum_db=min(values),maximum_db=max(values))
    return {key:record for key,record in run_parallel(edits.items(),check) if record}

def highlights(root,rows,edits):
    # Keep the 4K video packets and slice the source sound at exact 48 kHz
    # sample boundaries, including a single AAC priming trim for the entire reel.
    groups=[]
    for key,row in rows.items():
        if key not in edits:continue
        if not groups or groups[-1][-1][1]['timeline_last']+1!=row['timeline_first']:
            groups.append([])
        groups[-1].append((key,row))
    lines=[];n=0;us=0
    for group in groups:
        for key,row in group:
            part=root/'chunks'/key/'chunk.mp4'
            n+=row['last']-row['first']+1;end=(n*1_000_000+30)//60
            lines.append(f"file '{part}'\nduration {(end-us)/1e6:.6f}\n");us=end
    index=root/'highlights.concat.txt';index.write_text(''.join(lines))
    taps=''.join(f'[src{i}]' for i in range(len(groups)))
    filters=[f'[1:a:0]asplit={len(groups)}{taps}']
    timings=[]
    for i,group in enumerate(groups):
        start=group[0][1]['timeline_first'];end=group[-1][1]['timeline_last']+1
        filters.append(f'[src{i}]atrim=start_sample={start*800}:end_sample={end*800},asetpts=PTS-STARTPTS[a{i}]')
        timings.append((start,end))
    filters.append(''.join(f'[a{i}]' for i in range(len(groups)))+f'concat=n={len(groups)}:v=0:a=1[sound]')
    tmp=root/'highlights.tmp.mp4'
    call(['ffmpeg','-v','error','-xerror','-y','-f','concat','-safe','0','-i',str(index),'-i',str(MASTER),
          '-filter_complex',';'.join(filters),'-map','0:v:0','-map','[sound]','-c:v','copy','-c:a','aac','-b:a','256k',
          '-tag:v','hvc1','-video_track_timescale','15360','-movflags','+faststart',str(tmp)])
    streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(tmp)]))['streams']
    v,a=streams
    assert (v['width'],v['height'],v['duration_ts'],int(v['nb_frames']))==(3840,2160,n*256,n)
    assert a['sample_rate']=='48000' and abs(int(a['duration_ts'])-n*800)<=48
    out=R10/'review/R10-look7-highlights-4K60.mp4'
    tmp.replace(out)
    print('HIGHLIGHTS',out,timings,flush=True)
    return dict(path=str(out),sha256=sha(out),frames=n,source_ranges_60fps=timings)
    
def resume(ident):
    root=HERE/'passes'/ident;p=read(root/'config/pass.json')
    owners={k:j['host'] for k,j in p['jobs'].items() if not (root/'pieces'/k/'pass-verified.json').is_file()}
    rd=CLUSTER+'/passes/'+ident
    if owners:
        install(root/'config',rd+'/config',set(owners.values()));dispatch('render',root,rd,owners)
    recipe=sha(root/'config/pass.json')
    for name,j in p['jobs'].items():
        receipt=read(root/'pieces'/name/'pass-verified.json')
        assert receipt['recipe']==recipe and set(map(int,receipt['frames']))==set(range(j['lo'],j['hi']+1))
    write(root/'verified.json',dict(ident=ident,recipe=recipe,ticks=p['end']-p['start']+1))
    print('PASS_READY',ident,flush=True)

def assemble(args):
    base,rows=catalog();edits={};runs={}
    for ident in sorted(args.passes):
        root=HERE/'passes'/ident;proof=read(root/'verified.json');p=read(root/'config/pass.json')
        assert ident==proof['ident'] and sha(root/'config/pass.json')==proof['recipe']
        runs[ident]=proof['recipe']
        for key,r in p['jobs'].items():
            chunk=read(root/'pieces'/key/'pass-verified.json')
            assert chunk['recipe']==proof['recipe'] and set(map(int,chunk['frames']))==set(range(r['lo'],r['hi']+1))
            j=edits.setdefault(key,dict(rows[key],replacements={}))
            assert j['prior']['host']==r['host']
            assert not (set(j['replacements'])&set(chunk['frames'])),f'Overlapping approved edits in {key}'
            j['replacements'].update(chunk['frames'])
    plan=dict(base_master=MASTER_SHA,passes=runs,jobs=edits,worker=sha(HERE/'worker.py'))
    ident=hashlib.sha256(json.dumps(plan,sort_keys=True).encode()).hexdigest()[:16]
    root=HERE/'assemblies'/ident;cfg=root/'config';cfg.mkdir(parents=True,exist_ok=True)
    rd=CLUSTER+'/assemblies/'+ident
    write(cfg/'assembly.json',plan);shutil.copy2(HERE/'worker.py',cfg/'worker.py')
    compile_chunks(edits,root,cfg,rd)
    if args.action=='preview':
        return preview(args,rows,edits,root)
    idx=[];count=0;us=0
    for name,row in rows.items():
        part=root/'chunks'/name/'chunk.mp4' if name in edits else Path(row['prior']['path'])
        assert row['timeline_first']==count
        count+=row['last']-row['first']+1;end=(count*1000000+30)//60
        idx.append(f"file '{part}'\nduration {(end-us)/1000000:.6f}\n");us=end
    assert count==6884
    index=root/'concat.txt';index.write_text(''.join(idx))
    tmp=root/'R10-look7-check.mp4'
    call(['ffmpeg','-v','error','-xerror','-y','-f','concat','-safe','0','-i',str(index),'-i',str(MASTER),
          '-map','0:v:0','-map','1:a:0','-c','copy','-tag:v','hvc1','-video_track_timescale','15360','-movflags','+faststart',str(tmp)])
    qa=verify_media(tmp,rows,edits)
    qa['native_rendered_frames']=sum(len(row['replacements']) for row in edits.values())
    qa['render_devices']=sorted({(row['prior']['host'],image['gpu']) for row in edits.values()
                                 for image in row['replacements'].values()})
    qa['outgoing_cut_holds']=[dict(tick=int(t),camera=image['camera'],tag=row['tag'])
                               for row in edits.values() for t,image in row['replacements'].items() if image['cut_guard']]
    qa['baseline_source_frames_in_recoded_tails']=sum(row['last']-min(map(int,row['replacements']))+1-len(row['replacements'])
                                                       for row in edits.values())
    qa['highlights']=highlights(root,rows,edits)
    qa['unchanged_tail_psnr']=measure_unchanged_tails(root,edits)
    digest=sha(tmp);verify=CLOUD/'uhd60/verify_full.py'
    h=sorted({row['prior']['host'] for row in edits.values()})[0]
    remote(h,'mkdir -p '+rd+'/delivery')
    for f in (tmp,verify):sync(f,h+':'+rd+'/delivery/')
    output=remote(h,'cd '+rd+'/delivery && test "$(sha256sum '+tmp.name+" | cut -d' ' -f1)"+'" = '+digest+' && python3 verify_full.py '+tmp.name,
                  capture_output=True,timeout=3600)
    qa['remote_decode']=json.loads(output.stdout)
    dest=R10/'review/R10-full-look7-4K60-HEVC.mp4'
    if dest.exists() and sha(dest)!=digest:raise FileExistsError(dest)
    tmp.replace(dest)
    write(root/'delivery.json',dict(path=str(dest),sha256=digest,bytes=dest.stat().st_size,qa=qa,
                                    passes=runs,changed_chunks=len(edits),recipe=sha(cfg/'assembly.json')))
    print('DELIVERED',dest,digest,flush=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser();c=cli.add_subparsers(dest='action',required=True)
    r=c.add_parser('render');r.add_argument('tag');r.add_argument('start',type=int);r.add_argument('end',type=int)
    r.add_argument('patch');r.add_argument('--asset',action='append',default=[])
    r.add_argument('--guard',type=int,action='append',default=[],help='Outgoing half-tick requiring re-evaluation of cut hold after the new edit')
    a=c.add_parser('assemble');a.add_argument('passes',nargs='+')
    c.add_parser('audit')
    c.add_parser('resume').add_argument('ident')
    q=c.add_parser('preview');q.add_argument('name');q.add_argument('passes',nargs='+')
    opts=cli.parse_args()
    if opts.action=='render':render(opts)
    elif opts.action in ('assemble','preview'):assemble(opts)
    elif opts.action=='resume':resume(opts.ident)
    else:print('BASE_VERIFIED',MASTER_SHA,len(catalog()[1]))
