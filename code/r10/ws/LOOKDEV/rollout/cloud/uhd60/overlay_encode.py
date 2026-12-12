"""Encode a repaired native piece on its original producer, recording every PNG checksum and source."""
from pathlib import Path
import hashlib,json,os,struct,subprocess,sys
base=Path('/data/r10render/look3/look6-4k60')
root=base/'overrides/shot-repair-v1'
cfg=root/'config'
name=sys.argv[1]
kind='sword' if '--sword' in sys.argv else 'cut'
tag,first,last=name.split('_');a,b=int(first),int(last)
primary=base/'results'/name
repair=root/'results'/name
dest=primary if kind=='sword' else repair
plan=json.loads((cfg/'overrides.json').read_text())
item=plan['chunks'][name]
def sha(path):
    digest=hashlib.sha256()
    with path.open('rb') as fh:
        for block in iter(lambda:fh.read(1<<20),b''):digest.update(block)
    return digest.hexdigest()
recipe=sha(cfg/'overrides.json')
base_sha=(base/'config/recipe.sha256').read_text().strip()
assert plan['base']==base_sha
if (dest/'chunk.mp4').exists():
    assert json.loads((dest/'override.json').read_text())['recipe']==recipe
    sys.exit()
dest.mkdir(parents=True,exist_ok=True)
frames=dest/'frames';frames.mkdir(exist_ok=True)
baseline=None
if kind=='cut':
    assert (primary/'chunk.mp4').is_file() and (primary/'chunk.recipe').read_text().strip()==base_sha
    baseline=json.loads((primary/'native.json').read_text())
sources={};native={};sword_source=None;cache={}
if kind=='sword':
    sword_source=json.loads((base/'overrides/sword960/source.json').read_text())
    assert (sword_source['first'],sword_source['last'])==(1910,1979)
def read_proof(path):
    if path not in cache:cache[path]=json.loads(path.read_text())
    return cache[path]
for tick in range(a,b+1):
    key=str(tick);changed=item['ticks'].get(key)
    if changed and changed['cut']:
        original=repair/'cut'/key
    elif changed and changed['lighting']=='original':
        original=base/'overrides/sword960'
    elif kind=='sword':
        original=repair/'look6'
    else:
        original=primary
    img=original/'frames'/f'f_{tick:05d}.png'
    data=read_proof(original/'native.json')
    assert (data['source_sha256'],data['width'],data['height'],data['scene_samples'])==(plan['scenes'][tag]['sha256'],3840,2160,64)
    stamp=data['native'][key];assert stamp[0]==tick/2 and stamp[1]
    with img.open('rb') as fh:
        hdr=fh.read(29);fh.seek(-12,2);tail=fh.read()
    assert hdr[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>IIBB',hdr[16:26])==(3840,2160,16,2) and tail[4:8]==b'IEND'
    sources[key]=dict(src=str(img),sha256=sha(img),lighting=changed['lighting'] if changed else 'look6',cut=bool(changed and changed['cut']))
    if changed and changed['lighting']=='original' and not changed['cut']:
        donor=sword_source['frames'][key]
        assert donor['sha256']==sources[key]['sha256'] and donor['time']==tick/2 and donor['camera']==stamp[1]
        sources[key]['exposure_origin']=donor['source']
    native[key]=stamp
    target=frames/img.name
    if not target.exists():target.symlink_to(img)
    assert target.resolve()==img.resolve() and target.is_file()
ff='/data/r10render/look3/tools/ffmpeg'
def run(args,log):
    with (dest/log).open('w') as out:subprocess.run(['nice','-n','19',ff,*args],stdout=out,stderr=out,check=True)
candidate=dest/'candidate.mp4'
run(['-hide_banner','-loglevel','error','-xerror','-y','-threads','2','-filter_threads','2','-framerate','60','-start_number',str(a),'-i',str(frames/'f_%05d.png'),'-frames:v',str(b-a+1),'-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p10le','-c:v','libx265','-pix_fmt','yuv420p10le','-preset','medium','-crf','18','-profile:v','main10','-x265-params','pools=6:frame-threads=2:bframes=0:keyint=120:scenecut=0:log-level=error','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1','-tag:v','hvc1','-video_track_timescale','15360',str(candidate)],'encode.log')
run(['-hide_banner','-xerror','-nostats','-threads','2','-i',str(candidate),'-map','0:v:0','-progress',str(dest/'verify.txt'),'-f','null','-'],'verify.log')
progress=(dest/'verify.txt').read_text().splitlines()
assert int([l.split('=')[1] for l in progress if l.startswith('frame=')][-1])==b-a+1
verify=(dest/'verify.log').read_text()
assert all(x in verify for x in ('Video: hevc (Main 10)','hvc1','yuv420p10le','3840x2160'))
digest=sha(candidate);(dest/'chunk.sha256').write_text(digest+'\n')
new=dict(tag=tag,source_sha256=plan['scenes'][tag]['sha256'],first=a,last=b,source_fps=30,scene_samples=64,width=3840,height=2160,renderer='BLENDER_EEVEE_NEXT',native=native)
(dest/'native.json').write_text(json.dumps(new))
(dest/'chunk.recipe').write_text(base_sha+'\n')
(dest/'override.json').write_text(json.dumps(dict(recipe=recipe,base_recipe=base_sha,sha256=digest,kind=kind,changed_ticks=list(item['ticks']),sources=sources),indent=2))
candidate.replace(dest/'chunk.mp4')
print('OVERRIDE_VERIFIED',name,digest,flush=True)
