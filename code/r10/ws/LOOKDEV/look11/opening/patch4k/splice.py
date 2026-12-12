"""Replace the A2 shot in the native Look11 timeline using packet-preserving HEVC stream copy."""
import argparse,hashlib,json,os,shlex,subprocess,sys,tempfile
from fractions import Fraction
from pathlib import Path

HERE=Path(__file__).resolve().parent
R10=HERE.parents[4]
sys.path.insert(0,str(HERE.parents[1]/'production'))
import pipeline as p
from context_clips import extract
OLD=R10/'review/R10-full-look11-4K60-HEVC.mp4'
NEW=R10/'review/R10-full-look11b-4K60-HEVC.mp4'
EXPECTED='bc58369e9eea70cded8e60087336069b96b84eab4f12d0392fc34fada99a8650'
LO,HI,COUNT=212,308,6884
def cmd(args,**kw):return subprocess.run(args,check=True,text=True,**kw)
def get_stream(f):
    r=cmd(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-show_data_hash','sha256','-of','json',str(f)],capture_output=True)
    return json.loads(r.stdout)['streams'][0]
def read_packets(f,channel):return p.packets(f,channel)
def original_video(f):
    v=read_packets(f,'v:0')
    assert len(v)==COUNT and all(x['pts']==x['dts']==i*256 and x['duration']==256 for i,x in enumerate(v))
    return v
def nal_types(f,tick):
    r=cmd(['ffprobe','-v','error','-select_streams','v:0','-show_packets','-show_entries','packet=pos,size','-of','json',str(f)],capture_output=True)
    pack=json.loads(r.stdout)['packets'][tick]
    with f.open('rb') as fd:
        fd.seek(int(pack['pos']));data=fd.read(int(pack['size']))
    out=[];pos=0
    while pos<len(data):
        n=int.from_bytes(data[pos:pos+4],'big');assert n>=2 and pos+4+n<=len(data)
        out.append((data[pos+4]>>1)&63);pos+=4+n
    return out
def cut(source,dest,start,n):
    args=['ffmpeg','-v','error','-xerror','-y','-i',str(source)]
    if start:args+=['-ss',f'{start/60:.9f}']
    cmd(args+['-frames:v',str(n),'-map','0:v','-c','copy','-tag:v','hvc1','-video_track_timescale','15360',str(dest)])
def stamps(packet):
    return tuple(packet[k] for k in ('pts','dts','duration','flags','data_hash'))
def splice(base,insert,where,reference=None):
    original=original_video(base);new=read_packets(insert,'v:0')
    old_stream=get_stream(base);new_stream=get_stream(insert)
    codec_fields=('codec_name','codec_tag_string','profile','pix_fmt','width','height','r_frame_rate','color_range','color_space','color_primaries','color_transfer','has_b_frames')
    assert all(old_stream.get(k)==new_stream.get(k) for k in codec_fields),[(k,old_stream.get(k),new_stream.get(k)) for k in codec_fields if old_stream.get(k)!=new_stream.get(k)]
    tb=Fraction(new_stream['time_base']);assert len(new)==HI-LO
    assert all(x['pts']==x['dts'] and x['pts']*tb==Fraction(i,60) and x['duration']*tb==Fraction(1,60) for i,x in enumerate(new))
    keyframes={str(n):nal_types(base,n) for n in (LO,HI)};keyframes['insert']=nal_types(insert,0)
    assert all(any(t in [19,20,21] for t in types) for types in keyframes.values()),keyframes
    front=where/'A1.mp4';back=where/'post.mp4';cut(base,front,0,LO);cut(base,back,HI,COUNT-HI)
    lines=[]
    for file,n in [(front,LO),(insert,HI-LO),(back,COUNT-HI)]:
        lines+=['file '+shlex.quote(str(file.resolve())),f'duration {n/60:.9f}']
    listing=where/'index.txt';listing.write_text('\n'.join(lines)+'\n')
    candidate=where/'candidate.mp4'
    cmd(['ffmpeg','-v','error','-xerror','-y','-f','concat','-safe','0','-i',str(listing),'-i',str(base),
         '-map','0:v','-map','1:a:0','-c','copy','-tag:v','hvc1','-video_track_timescale','15360','-movflags','+faststart',str(candidate)])
    result=original_video(candidate);assert all(stamps(result[t])==stamps(original[t]) for t in list(range(LO))+list(range(HI,COUNT)))
    assert all((x['data_hash'],x['flags'])==(result[LO+i]['data_hash'],result[LO+i]['flags']) for i,x in enumerate(new))
    old_audio=read_packets(base,'a:0');assert old_audio==read_packets(candidate,'a:0')
    changes=p.ranges({i for i,x in enumerate(result) if x['data_hash']!=original[i]['data_hash']})
    if reference:assert not changes
    proof=dict(video_frames=COUNT,inserted_source_frames=len(new),actual_changed_packets_60hz=changes,replaced_range_60hz=[LO,HI],
               video_packets_identical_outside=COUNT-(HI-LO),audio_identical_packets=len(old_audio),base_sha256=p.sha(base),
               insert_sha256=p.sha(insert),idr_nal_types=keyframes,base_hvcc=old_stream['extradata_hash'],insert_hvcc=new_stream['extradata_hash'],
               sha256=p.sha(candidate))
    return candidate,proof
def remote_verify(candidate,source,sha256):
    host='5090dv25'
    folder='/data/r10render/look3/look11b-4k60/verify/'+sha256
    p.remote(host,shlex.join(['mkdir','-p',folder]))
    p.sync(candidate,host+':'+folder+'/native.mp4');p.sync(source,host+':'+folder+'/A2.mp4')
    script=HERE/'verify_decode.py';p.sync(script,host+':'+folder+'/'+script.name)
    res=p.remote(host,'cd '+shlex.quote(folder)+' && '+shlex.join(['nice','-n','19','python3',script.name,sha256,p.sha(source)]),capture_output=True,timeout=3600)
    return json.loads(res.stdout)
def main():
    cli=argparse.ArgumentParser();cli.add_argument('insert',type=Path,nargs='?');cli.add_argument('--base',type=Path,default=OLD)
    cli.add_argument('--output',type=Path,default=NEW);cli.add_argument('--self-test',action='store_true');opts=cli.parse_args()
    assert opts.insert or opts.self_test
    base=opts.base.resolve();out=opts.output.resolve();assert base!=out
    if base==OLD:assert p.sha(base)==EXPECTED
    with tempfile.TemporaryDirectory(prefix='a2-',dir=HERE) as tmp:
        w=Path(tmp);source=opts.insert.resolve() if opts.insert else w/'A2-control.mp4'
        if opts.self_test:cut(base,source,LO,HI-LO)
        candidate,proof=splice(base,source,w,opts.self_test)
        if opts.self_test:
            proof['self_test']='original 96 packets reinserted';p.write(HERE/'roundtrip.json',proof);print(proof);return
        assert proof['actual_changed_packets_60hz']
        proof['decode']=remote_verify(candidate,source,proof['sha256'])
        out.parent.mkdir(exist_ok=True,parents=True)
        if out.exists() and p.sha(out)!=proof['sha256']:raise FileExistsError(out)
        preview=out.parent/'R10-look11b-opening-4K60.mp4'
        preview_proof=extract(candidate,preview,0,480)
        host='5090dv22';folder='/data/r10render/look3/look11b-4k60/delivery'
        dest=folder+'/'+out.name;staging=dest+'.'+proof['sha256']+'.upload'
        p.remote(host,shlex.join(['mkdir','-p',folder]));p.sync(candidate,host+':'+staging)
        publish='''import os,sys,hashlib
from pathlib import Path
part,dst=map(Path,sys.argv[1:3]);digest=sys.argv[3]
def get(f):return hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
assert get(part)==digest
if dst.exists():assert get(dst)==digest
os.replace(part,dst)'''
        p.remote(host,shlex.join(['python3','-c',publish,staging,dest,proof['sha256']]))
        if not out.exists():candidate.replace(out)
        proof.update(path=str(out),remote=host+':'+dest,preview=preview_proof)
        p.write(HERE/'delivery.json',proof);print('DELIVERED',out,proof['sha256'],flush=True)
if __name__=='__main__':main()
