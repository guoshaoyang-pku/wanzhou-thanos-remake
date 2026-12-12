"""Native 4K60 Look6 production. All 6,764 scene frames use the same signed solar revision."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import fcntl
import json
import os
import shutil
import subprocess
import sys
import time
from common_look6 import *
import supervise
from assemble import audio,probe,timing,video
from overlay import basepart,finalpart,verify_replacements

SOURCE=p.R10/'review/R10-full-look4-1080p.mp4'
FINAL=p.R10/'review/R10-full-look6-4K60-HEVC.mp4'
AUDIO_HASH='SHA256=d107f1cf213ffc3ac2d37ce016a7e479df95647db5e9462a14bdc7f33510fb48'
SOURCES={'render_job.sh':HERE/'full_worker.sh','render_look6.py':HERE/'render_look6.py','on_gpu.sh':p.TOOLS/'on_gpu.sh',
         'scale_compositor.py':PREV/'config/scale_compositor.py','wanzhou_sun.py':p.R10/'src/wanzhou_sun.py'}
def configure(solar_sha):
    WORK.mkdir(exist_ok=True);cfg=WORK/'config';cfg.mkdir(exist_ok=True)
    assert solar_sha and p.digest(SOURCES['wanzhou_sun.py'])==solar_sha,'Lighting revision is not the approved SHA'
    assert p.digest(SOURCE)=='b93586dcae91ee2f9c8a16052529fe6583cca20feeb6f652ff7f0bc984353ad4'
    scenes=frozen_scenes()
    recipe=dict(name=RUN,scenes=scenes,width=3840,height=2160,samples=64,fps=60,
        temporal='Native original scene evaluated at t/2, outgoing camera until its authored cut', white_frames=120,
        files={n:p.digest(f) for n,f in SOURCES.items()},encoder=p.ENCODER,
        libraries=json.loads((PREV/'manifest.json').read_text())['linked'],jobs=jobs())
    raw=json.dumps(recipe,sort_keys=True,indent=2)
    path=cfg/'recipe.json'
    if path.exists() and path.read_text()!=raw:raise RuntimeError('This Look6 run already contains another immutable recipe')
    path.write_text(raw)
    sha=p.digest(path)
    (cfg/'recipe.sha256').write_text(sha+'\n')
    for n,f in SOURCES.items():shutil.copy2(f,cfg/n)
    checks=[f'{sha}  recipe.json']+[f'{h}  {n}' for n,h in recipe['files'].items()]
    checks.extend(f'{v["sha256"]}  {v["remote"]}' for v in scenes.values())
    checks.extend(f'{h}  {p.REMOTE}/proj/{n}' for n,h in recipe['libraries'].items())
    checks.append(f'{p.ENCODER}  {p.REMOTE}/look3/tools/ffmpeg')
    (cfg/'checks.sha256').write_text('\n'.join(checks)+'\n')
    def node(h):
        dst=BASE+'/config'
        p.remote(h,f'mkdir -p {dst} {BASE}/results {BASE}/attempts; findmnt -T {BASE} -n -o TARGET,FSTYPE; df -hT {BASE} | tail -1')
        args=['rsync','-a','-e',' '.join(p.SSH)];files=[str(cfg)+'/',f'{h}:{dst}/']
        p.call([*args,'-ni',*files],timeout=90);p.call([*args,*files],timeout=125)
        status=p.remote(h,f'cd {dst} && sha256sum -c checks.sha256 && {p.REMOTE}/blender-4.5.17-linux-x64/blender -v | head -1',timeout=180)
        assert status.count(': OK')==len(checks) and 'Blender 4.5.17' in status
        return h,status.splitlines()
    with ThreadPoolExecutor(max_workers=6) as e:proof=dict(e.map(node,p.HOSTS))
    (WORK/'preflight.json').write_text(json.dumps(dict(sha256=sha,hosts=proof),indent=2))
    print('RECIPE_FROZEN',sha,solar_sha,len(proof),'nodes',len(jobs()),'chunks',flush=True)

def reservations(include_repairs=True):
    temporary=PREV/'reserved.json'
    current=json.loads(temporary.read_text()) if temporary.exists() else {}
    assigned=PREV/'reserved-for-60.json'
    slots=json.loads(assigned.read_text()) if assigned.exists() else {}
    assigned_30={json.loads(row)['chunk'] for row in (PREV/'assignments.jsonl').read_text().splitlines()}
    thirty_active=len(assigned_30)<222
    extra=WORK/'reserved.json'
    hold=json.loads(extra.read_text()) if extra.exists() else {}
    clip_path=WORK/'cut-priority.json'
    lane=json.loads(clip_path.read_text()) if include_repairs and clip_path.exists() else {}
    result={}
    for h in p.HOSTS:
        except_60=set(current.get(h,[]))-{slots.get(h,-1)}
        if thirty_active and h in slots and slots[h] is not None:
            except_60.update(set(range(8))-{slots[h]})
        except_60.update(hold.get(h,[]))
        if h in lane:except_60.add(lane[h])
        result[h]=sorted(except_60)
    return result

def ordered():
    return sorted(jobs(),key=lambda x:x['timeline_first'])
def part(row):
    return finalpart(row)

def write_index(rows,path):
    lines=[];total=0;us=0
    for r in rows:
        count=r['last']-r['first']+1
        total+=count
        finish=(total*1_000_000+30)//60
        delta=finish-us;us=finish
        lines.append(f"file '{part(r)}'\nduration {delta//1_000_000}.{delta%1_000_000:06d}\n")
    path.write_text(''.join(lines))
    return total

def previews():
    for tag,(lo,hi) in PREVIEW.items():
        rows=[r for r in ordered() if r['tag']==tag and 2*lo<=r['first'] and r['last']<=2*hi+1]
        dest=p.R10/'review'/f'R10-look6-{dict(SEG2="31s",SEG5="84s",SEG6="100s")[tag]}-4K60-preview.mp4'
        if dest.exists():continue
        if not rows or not all(part(r).exists() for r in rows):continue
        for r in rows:video(part(r),r['last']-r['first']+1)
        tmp=WORK/(tag+'-preview.tmp.mp4');idx=WORK/(tag+'-preview-concat.txt');count=write_index(rows,idx)
        assert count==2*(hi-lo+1) and rows[0]['first']==lo*2 and rows[-1]['last']==hi*2+1
        p.call(['ffmpeg','-v','error','-xerror','-y','-f','concat','-safe','0','-i',idx,'-ss',f'{rows[0]["timeline_first"]/60:.10f}','-i',SOURCE,
                '-t',f'{count/60:.10f}','-map','0:v:0','-map','1:a:0','-c','copy','-tag:v','hvc1','-video_track_timescale','15360','-movflags','+faststart',tmp])
        v=video(tmp,count);assert int(v['duration_ts'])==count*256 and int(v['start_pts'])==0
        tmp.replace(dest)
        print('PREVIEW',tag,count,dest,flush=True)

def audit_native(rows):
    records=[json.loads(line) for line in (WORK/'jobs.jsonl').read_text().splitlines()]
    last={r['file']:r for r in records}
    sha=(WORK/'config/recipe.sha256').read_text().strip()
    lookup={p.chunk_name(r['tag'],r['first'],r['last']):r for r in rows}
    sources=json.loads((WORK/'config/recipe.json').read_text())['scenes']
    def node(h):
        names=[n for n,j in last.items() if j['host']==h]
        script=r"""import json,pathlib,sys
base=pathlib.Path(sys.argv[1]);recipe=sys.argv[2];results={}
for name in json.loads(sys.argv[3]):
 d=base/'results'/name; assert (d/'chunk.recipe').read_text().strip()==recipe
 tag,first,last=name.split('_');a,b=int(first),int(last)
 row={'media_sha256':(d/'chunk.sha256').read_text().strip()}
 if tag!='TAIL':
  info=json.loads((d/'native.json').read_text())
  assert (info['first'],info['last'],info['scene_samples'],info['width'],info['height'])==(a,b,64,3840,2160)
  ticks=info.pop('native')
  assert set(map(int,ticks))==set(range(a,b+1)) and all(v and v[0]==int(k)/2 and v[1] for k,v in ticks.items())
  cameras=list(dict.fromkeys(v[1] for v in ticks.values()))
  assert len(list((d/'frames').glob('f_*.png')))==b-a+1
  row.update(**info,cameras=cameras)
 results[name]=row
print(json.dumps(results))"""
        import shlex
        raw=p.remote(h,'python3 -c '+shlex.quote(script)+' '+shlex.join([BASE,sha,json.dumps(names)]),timeout=150)
        return h,json.loads(raw)
    with ThreadPoolExecutor(max_workers=6) as e:
        nodes=dict(e.map(node,p.HOSTS))
    audit={}
    for h,r in nodes.items():
        for n,proof in r.items():
            row=lookup[n];tag=row['tag']
            assert proof['media_sha256']==last[n]['sha256']==p.digest(basepart(row))
            if tag!='TAIL':assert proof['source_sha256']==sources[tag]['sha256']
            audit[n]=dict(host=h,remote=BASE+'/results/'+n,**proof)
    assert set(audit)==set(lookup)
    (WORK/'native-exposures.json').write_text(json.dumps(audit,indent=2))
    return audit

def assemble():
    rows=ordered();idx=WORK/'verified-concat.txt'
    assert write_index(rows,idx)==6884
    for r in rows:video(part(r),r['last']-r['first']+1)
    audit=audit_native(rows)
    repairs=verify_replacements(rows,audit)
    (WORK/'native-exposures.json').write_text(json.dumps(audit,indent=2))
    dst=WORK/'R10-look6-4K60-checked.mp4'
    p.call(['ffmpeg','-v','error','-xerror','-y','-f','concat','-safe','0','-i',idx,'-i',SOURCE,'-map','0:v','-map','1:a:0',
            '-c','copy','-tag:v','hvc1','-video_track_timescale','15360','-movflags','+faststart',dst])
    v=video(dst,6884);assert v['profile']=='Main 10' and v['codec_name']=='hevc' and v['time_base']=='1/15360'
    assert int(v['duration_ts'])==6884*256 and int(v['start_pts'])==0
    assert list(map(int,timing(dst,'v','packet=pts').splitlines()))==list(range(0,6884*256,256))
    assert audio(dst)==audio(SOURCE)==AUDIO_HASH
    assert timing(dst,'a:0','packet=pts,dts,duration,flags')==timing(SOURCE,'a:0','packet=pts,dts,duration,flags')
    sha=p.digest(dst);check=HERE/'verify_full.py';rd=BASE+'/delivery'
    for h in p.HOSTS:
        try:
            p.remote(h,'mkdir -p '+rd);args=['rsync','-a','--partial-dir=.partial','-e',' '.join(p.SSH)]
            paths=[str(dst),str(check),f'{h}:{rd}/'];p.call([*args,'-ni',*paths],timeout=120);p.call([*args,*paths],timeout=1400)
            assert p.remote(h,f'sha256sum {rd}/{dst.name}').split()[0]==sha
            qa=json.loads(p.remote(h,f'cd {rd} && python3 verify_full.py {dst.name}',timeout=3500))
            qa['host']=h;break
        except (OSError,subprocess.SubprocessError) as exc:print('VERIFY_RETRY',h,str(exc)[:140],flush=True)
    else:raise RuntimeError('No node available for final playback')
    if FINAL.exists() and p.digest(FINAL)!=sha:raise RuntimeError(f'{FINAL} already contains different media')
    dst.replace(FINAL)
    (WORK/'delivery.json').write_text(json.dumps(dict(final=str(FINAL),sha256=sha,bytes=FINAL.stat().st_size,recipe=(WORK/'config/recipe.sha256').read_text().strip(),
        video=v,audio_sha256=AUDIO_HASH,qa=qa,shot_override_recipe=repairs['recipe'],native_scene_exposures=6764,native_white_frames=120,chunks=len(audit)),indent=2))
    print('DELIVERED',FINAL,sha,flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--solar-sha');ap.add_argument('--resume',action='store_true')
    ap.add_argument('--previews',action='store_true');ap.add_argument('--assemble-only',action='store_true')
    args=ap.parse_args()
    if args.previews:previews();sys.exit()
    if not args.assemble_only:
        if args.resume:
            recipe=json.loads((WORK/'config/recipe.json').read_text())
            assert p.digest(WORK/'config/recipe.json')==(WORK/'config/recipe.sha256').read_text().strip()
            assert all(expected==p.digest(WORK/'config'/name) for name,expected in recipe['files'].items())
            assert (WORK/'preflight.json').exists()
        else:configure(args.solar_sha)
        rows=jobs()
        previews()
        supervise.run_farm(RUN,WORK,32,joblist=[(r['tag'],r['first'],r['last']) for r in rows],excluded=reservations,on_harvest=previews,
                            eligible=lambda j:not(j[0]=='SEG2' and j[1]<=1979 and j[2]>=1910))
    previews()
    from overlay import wait_for_final_plan
    wait_for_final_plan()
    assemble()
