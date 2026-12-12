"""Join native EEVEE replacement exposures to the reduced-resolution review.
Original audio copied, no GPU interpolation, no shifts to the edit."""
from pathlib import Path
import json,hashlib,subprocess as sp,sys,math,ast,os,time
base=Path('/data/r10render/look3')
ff=[str(base/'tools/ffmpeg'),'-hide_banner','-loglevel','error','-nostdin','-filter_threads','3']
source=base/'look10-4k60/delivery/R10-full-look10-4K60-HEVC.mp4'
def digest(f):
    h=hashlib.sha256()
    with open(f,'rb') as buf:
        for x in iter(lambda:buf.read(2**20),b''):h.update(x)
    return h.hexdigest()
assert digest(source)=='09e5de7d48fa2021fc70ddedbe7a42741482005b0a99bccd8a73af23af4ec243'
groups='air1 air2 push1 push2 recoil wrist hold1 hold2 roll1 roll2 stride bind1 bind2 bind3 clash_tail pre read defend recover air pivot plant return second field impact1 impact2'.split()
chosen={};receipts={}
here=Path(__file__).resolve().parent
out=here/'delivery';out.mkdir(exist_ok=True)
for n in groups:
    f,=here.glob('r?/renders/'+n+'/receipt.json')
    folder=f.parent
    o=json.loads(f.read_text())
    for fn,v in o['code'].items():assert digest(folder.parent.parent/fn)==v
    assert (o['width'],o['height'],o['samples'])==(1280,720,16)
    receipts[n]=dict(run=folder.parent.parent.name,**o)
    for j,(t,cam) in o['frames'].items():
        k=int(j);assert t==k/2
        if k in chosen:assert (n=='air' and k in [4379,4393]) or n in ('impact1','impact2')
        img=folder/f'f_{k:05d}.png'
        assert img.stat().st_size>2000
        chosen[k]=img
# Reuse the final outgoing pose on the protected pre-cut shutter.
for k in (4461,4805,4895):chosen[k]=chosen[k-1]
order=sorted(chosen)
(out/'render.json').write_text(json.dumps(receipts,indent=1))
(out/'changes.json').write_text(json.dumps({k:str(chosen[k].relative_to(here)) for k in order},indent=1))
concat=out/'input.ffconcat'
concat.write_text('ffconcat version 1.0\n'+''.join("file '"+str(chosen[k])+"'\n" for k in order))
full=out/'R10-physics-L10-720p60.mp4'
split=out/'R10-physics-compare-half-speed.mp4'
windows=[(716,818),(1194,1358),(2028,2178),(2232,2280),(2518,2554),(2768,2820),(4343,4462),(4648,4896)]
pix=['-pix_fmt','yuv420p','-f','rawvideo','pipe:1']
raw=['-f','rawvideo','-pixel_format','yuv420p','-video_size','1280x720','-framerate','60','-i','pipe:0']
enc=['-c:v','libx264','-preset','veryfast','-threads','8','-crf','14','-g','60','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1','-movflags','+faststart']
org=sp.Popen(ff+['-threads','9','-i',str(source),'-an','-vf','scale=1280:720:flags=lanczos:out_color_matrix=bt709','-fps_mode','passthrough']+pix,stdout=sp.PIPE)
changes=sp.Popen(ff+['-threads','3','-f','concat','-safe','0','-i',str(concat),'-an','-vf','settb=1/25,setpts=N,scale=1280:720:out_color_matrix=bt709:flags=bicubic','-fps_mode','passthrough']+pix,stdout=sp.PIPE)
deliver=sp.Popen(ff+raw+['-i',str(source),'-map','0:v','-map','1:a','-c:a','copy']+enc+['-y',str(full)],stdin=sp.PIPE)
compare=sp.Popen(ff+raw+['-vf','scale=960:540:flags=lanczos,tile=2x1:nb_frames=2,setpts=N/(30*TB)','-r','30']+enc+['-an','-y',str(split)],stdin=sp.PIPE)
size=1280*720*3//2
print('START',len(order),sum(b-a for a,b in windows),flush=True)
try:
 for k in range(6884):
    a=org.stdout.read(size)
    b=changes.stdout.read(size) if k in chosen else a
    assert len(a)==len(b)==size,k
    deliver.stdin.write(b)
    if any(u<=k<v for u,v in windows):compare.stdin.write(a);compare.stdin.write(b)
    if k%500==0:print(k,flush=True)
 assert not org.stdout.read(1) and not changes.stdout.read(1)
finally:
 org.stdout.close();changes.stdout.close();deliver.stdin.close();compare.stdin.close()
for job in [org,changes,deliver,compare]:assert job.wait()==0
def audio_hash(path):return sp.check_output(ff+['-i',str(path),'-map','0:a','-c:a','copy','-f','hash','-hash','sha256','pipe:1']).decode().strip()
a=audio_hash(source);assert a==audio_hash(full)
data={'base_sha256':digest(source),'audio':a,'timeline_ticks':6884,'patched_ticks':len(order),'comparison_ranges':windows,'videos':{f.name:dict(bytes=f.stat().st_size,sha256=digest(f)) for f in [full,split]}}
(out/'delivery.json').write_text(json.dumps(data,indent=1))
print('VERIFIED',data,flush=True)
