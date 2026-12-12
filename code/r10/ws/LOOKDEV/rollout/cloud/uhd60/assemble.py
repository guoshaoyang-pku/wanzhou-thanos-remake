"""Validate the 60 Hz lossless-render chunk order, mux the original audio, and verify playback."""
import hashlib,json,subprocess,sys
from pathlib import Path
from farm import identify,read_jobs
from configure import HERE,WORK,REMOTE,p

def probe(f):
    return json.loads(p.call(['ffprobe','-v','error','-show_streams','-of','json',f]))['streams']
def audio(f):
    return p.call(['ffmpeg','-v','error','-i',f,'-map','0:a','-c','copy','-f','hash','-hash','sha256','-'])
def timing(f,typ,fields):
    return p.call(['ffprobe','-v','error','-select_streams',typ,'-show_entries',fields,'-of','csv=p=0',f])
def video(f,n):
    v=next(s for s in probe(f) if s['codec_type']=='video')
    assert (v['width'],v['height'],v['avg_frame_rate'],v['r_frame_rate'],v['codec_tag_string'],v['pix_fmt'],int(v['nb_frames']))==(3840,2160,'60/1','60/1','hvc1','yuv420p10le',n),(f,v)
    return v
def main():
    rows=sorted(read_jobs().values(),key=lambda r:r['timeline_first'])
    assert len(rows)==222
    n=0;elapsed=0;idx=[];ledger=[]
    for r in rows:
        assert r['timeline_first']*2==n
        part=WORK/'chunks'/(identify(r)+'.mp4')
        count=2*(r['last']-r['first']+1)
        video(part,count)
        n+=count;end=(n*1_000_000+30)//60
        delta=end-elapsed;elapsed=end
        idx.append(f"file '{part}'\nduration {delta//1_000_000}.{delta%1_000_000:06d}\n")
        ledger.append(dict(id=identify(r),sha=p.digest(part),frames=count))
    assert n==6884
    index=WORK/'verified-concat.txt';index.write_text(''.join(idx))
    tmp=WORK/'R10-look5-4K60-checked.mp4'
    source=p.R10/'review/R10-full-look4-1080p.mp4'
    dest=p.R10/'review/R10-full-look5-4K60-HEVC.mp4'
    p.call(['ffmpeg','-v','error','-xerror','-y','-f','concat','-safe','0','-i',index,'-i',source,'-map','0:v','-map','1:a:0','-c','copy','-tag:v','hvc1','-video_track_timescale','15360','-movflags','+faststart',tmp])
    v=video(tmp,n)
    assert int(v['duration_ts'])==n*256 and int(v['start_pts'])==0
    assert list(map(int,timing(tmp,'v:0','packet=pts').splitlines()))==list(range(0,n*256,256))
    assert audio(tmp)==audio(source)=='SHA256=d107f1cf213ffc3ac2d37ce016a7e479df95647db5e9462a14bdc7f33510fb48'
    assert timing(tmp,'a:0','packet=pts,dts,duration,flags')==timing(source,'a:0','packet=pts,dts,duration,flags')
    check=HERE/'verify_full.py'
    sha=p.digest(tmp);remote=REMOTE+'/delivery'
    for host in p.HOSTS:
        try:
            p.remote(host,'mkdir -p '+remote)
            rs=['rsync','-a','--partial-dir=.rsync-partial','-e',' '.join(p.SSH)]
            files=[str(tmp),str(check),f'{host}:{remote}/']
            p.call([*rs,'-ni',*files],timeout=90);p.call([*rs,*files],timeout=1800)
            assert p.remote(host,'sha256sum '+remote+'/'+tmp.name).split()[0]==sha
            qa=json.loads(p.remote(host,f'cd {remote} && python3 verify_full.py {tmp.name}',timeout=3600))
            break
        except (OSError,subprocess.SubprocessError) as e:
            print('PLAYBACK_RETRY',host,str(e)[:140],flush=True)
    else:raise RuntimeError('Unable to complete full remote playback')
    tmp.replace(dest)
    (WORK/'delivery.json').write_text(json.dumps(dict(path=str(dest),frames=n,sha256=sha,bytes=dest.stat().st_size,fps=60,audio=audio(dest),qa=qa,parts=ledger),indent=2))
    print('DELIVERED',dest,sha,flush=True)
if __name__=='__main__':main()
