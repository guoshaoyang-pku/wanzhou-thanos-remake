"""Render on the six established farm nodes and transfer only verified HEVC chunks."""
import argparse
import concurrent.futures as cf
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
from stage import DEPS, RECEIPTS, ROOT, RUN, STAGE, WORK, p
import supervise

HERE = Path(__file__).resolve().parent
OLD = p.R10/'review/R10-full-look4-1080p.mp4'
FINAL = p.R10/'review/R10-full-look5-4K-HEVC.mp4'
SOURCES = [HERE/'render_job.sh',HERE/'render_native.py',p.CLOUD.parents[1]/'look4/resolution-test/scale_compositor.py',p.TOOLS/'on_gpu.sh']
BASE_HASH = 'b93586dcae91ee2f9c8a16052529fe6583cca20feeb6f652ff7f0bc984353ad4'
AUDIO = 'SHA256=d107f1cf213ffc3ac2d37ce016a7e479df95647db5e9462a14bdc7f33510fb48'

def jobs():
    chunks = {}
    for tag in p.ORDER:
        start,end = p.frame_range(tag)
        size = 8 if tag=='SEG6' else 18
        chunks[tag] = [(tag,i,min(i+size-1,end)) for i in range(start,end+1,size)]
    order = 'SEG4 SEG3 SEG5 SHIELD CLASH SEG2 SEG1 A3 A4 A1 A2'.split()
    seq = chunks['SEG6'][::-1]+[chunks[t][i] for i in range(max(map(len,chunks.values()))) for t in order if i<len(chunks[t])]
    assert sum(b-a+1 for _,a,b in seq)==3382
    return [('TAIL',3382,3441)]+seq

def configure():
    config = WORK/'config'
    config.mkdir(exist_ok=True)
    assert p.digest(OLD)==BASE_HASH
    manifest = dict(scenes={n:v['sha256'] for n,v in RECEIPTS.items()}, linked=DEPS, source_movie_sha256=BASE_HASH,
        encoder_sha256=p.ENCODER, scripts={f.name:p.digest(f) for f in SOURCES}, jobs=jobs())
    frozen = json.dumps(manifest,sort_keys=True,indent=2)
    manifest_path = WORK/'manifest.json'
    if manifest_path.exists() and manifest_path.read_text()!=frozen:
        raise RuntimeError('Active manifest differs from requested settings')
    manifest_path.write_text(frozen)
    for f in SOURCES: shutil.copy2(f,config/f.name)
    checks = [f'{sha}  {name}' for name,sha in manifest['scripts'].items()]
    revisions=WORK/'scene-revisions.json'
    active=dict(manifest['scenes'])
    if revisions.exists():
        active.update({n:v['sha256'] for n,v in json.loads(revisions.read_text()).items()})
    checks += [f'{sha}  {STAGE}/{name}' for name,sha in active.items()]
    checks += [f'{sha}  {p.REMOTE}/proj/{name}' for name,sha in DEPS.items()]
    checks += [f'{p.ENCODER}  {p.REMOTE}/look3/tools/ffmpeg']
    (config/'hashes.txt').write_text('\n'.join(checks)+'\n')
    def sync(h):
        dest=f'{p.REMOTE}/look3/{RUN}/config'
        p.remote(h, f'mkdir -p {dest}')
        args=['rsync','-a','-e',' '.join(p.SSH)]
        paths=[str(config)+'/',f'{h}:{dest}/']
        p.call([*args,'-ni',*paths],timeout=55)
        p.call([*args,*paths],timeout=75)
        raw=p.remote(h,f'cd {dest} && sha256sum -c hashes.txt && {p.REMOTE}/blender-4.5.17-linux-x64/blender -v | head -1',timeout=160)
        assert raw.count(': OK')==len(checks) and 'Blender 4.5.17' in raw
        return h,raw.splitlines()
    with cf.ThreadPoolExecutor(max_workers=len(p.HOSTS)) as pool:
        preflight = dict(pool.map(sync,p.HOSTS))
    (WORK/'preflight.json').write_text(json.dumps(preflight,indent=2))
    print('FROZEN',len(preflight),'hosts',len(RECEIPTS),'scene files',flush=True)

def probe(path):
    return json.loads(p.call(['ffprobe','-v','error','-show_streams','-of','json',path]))['streams']

def video(path,count):
    streams=probe(path)
    vid=next(x for x in streams if x['codec_type']=='video')
    assert (vid['width'],vid['height'],vid['codec_name'],vid['codec_tag_string'],vid['profile'],vid['pix_fmt'])==(3840,2160,'hevc','hvc1','Main 10','yuv420p10le'), (path,vid)
    assert int(vid['nb_frames'])==count and vid['r_frame_rate']=='30/1' and vid['time_base']=='1/15360', (path,count,vid)
    return vid

def audio_hash(path):
    return p.call(['ffmpeg','-v','error','-i',path,'-map','0:a:0','-c','copy','-f','hash','-hash','sha256','-'])

def assemble():
    index,ledger=[],[]
    clock=0
    frame=0
    for tag in p.ORDER+['TAIL']:
        for _,a,b in sorted((j for j in jobs() if j[0]==tag),key=lambda j:j[1]):
            path=WORK/'chunks'/(p.chunk_name(tag,a,b)+'.mp4')
            n=b-a+1
            video(path,n)
            frame+=n
            end=(frame*1_000_000+15)//30
            delta=end-clock
            index.append(f"file '{path}'\nduration {delta//1_000_000}.{delta%1_000_000:06d}\n")
            clock=end
            ledger.append(dict(tag=tag,first=a,last=b,bytes=path.stat().st_size,sha256=p.digest(path)))
    assert frame==3442
    (WORK/'concat.txt').write_text(''.join(index))
    tmp=WORK/'assembled-4k.tmp.mp4'
    p.call(['ffmpeg','-v','error','-xerror','-y','-f','concat','-safe','0','-i',WORK/'concat.txt','-i',OLD,
            '-map','0:v:0','-map','1:a:0','-c','copy','-tag:v','hvc1','-video_track_timescale','15360','-movflags','+faststart',tmp])
    vid=video(tmp,3442)
    assert vid['avg_frame_rate']=='30/1' and int(vid['duration_ts'])==3442*512 and vid['start_pts']==0
    pts=[int(x) for x in p.call(['ffprobe','-v','error','-select_streams','v','-show_entries','packet=pts','-of','csv=p=0',tmp]).splitlines()]
    assert sorted(pts)==list(range(0,3442*512,512))
    assert audio_hash(tmp)==AUDIO==audio_hash(OLD)
    def audio_timing(path):
        return p.call(['ffprobe','-v','error','-select_streams','a:0','-show_entries','packet=pts,dts,duration,flags','-of','csv=p=0',path])
    assert audio_timing(tmp)==audio_timing(OLD)
    from verify_remote import __file__ as qa_source
    digest=p.digest(tmp)
    dest=f'{p.REMOTE}/look3/{RUN}/delivery'
    errors=[]
    for host in p.HOSTS:
        try:
            p.remote(host,f'mkdir -p {dest}')
            args=['rsync','-a','--partial-dir=.delivery-partial','-e',' '.join(p.SSH)]
            paths=[str(tmp),str(qa_source),f'{host}:{dest}/']
            p.call([*args,'-ni',*paths],timeout=60)
            p.call([*args,*paths],timeout=800)
            assert p.remote(host,f'sha256sum {dest}/{tmp.name}').split()[0]==digest
            qa=json.loads(p.remote(host,f'cd {dest} && python3 verify_remote.py {tmp.name}',timeout=1900))
            qa['verified_on']=host
            break
        except (OSError,subprocess.SubprocessError) as exc:
            errors.append(f'{host} {exc}')
    else:
        raise RuntimeError(f'No node completed final QA: {errors}')
    assert p.digest(OLD)==BASE_HASH
    if FINAL.exists() and p.digest(FINAL)!=p.digest(tmp):
        raise RuntimeError('The intended output already exists and differs')
    tmp.replace(FINAL)
    (WORK/'delivery.json').write_text(json.dumps(dict(final=str(FINAL),bytes=FINAL.stat().st_size,sha256=p.digest(FINAL),video=vid,
          audio=AUDIO,decode=qa,native_frames=3382,white_frames=60,decode_verified=True,chunks=ledger),indent=2))
    print('FINISHED',FINAL,FINAL.stat().st_size,flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--assemble-only',action='store_true')
    parser.add_argument('--resume',action='store_true')
    args=parser.parse_args()
    if not args.assemble_only:
        if args.resume:
            frozen=json.loads((WORK/'manifest.json').read_text())
            assert all(frozen['scripts'][f.name]==p.digest(f) for f in SOURCES)
            assert (WORK/'preflight.json').exists()
        else:
            configure()
        reserved=WORK/'reserved.json'
        supervise.run_farm(RUN,WORK,18,joblist=jobs(),excluded=lambda:json.loads(reserved.read_text()) if reserved.exists() else {},
                           allowed=lambda:set(json.loads((WORK/'allowed.json').read_text())),
                           priority=lambda job: 0 if ((job[0]=='SEG2' and job[1]<=954 and job[2]>=852) or
                                                      (job[0]=='SEG3' and job[1]<=1432 and job[2]>=1384)) else 1)
    assemble()
