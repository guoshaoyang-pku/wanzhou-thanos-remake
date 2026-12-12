"""Collect the original-lighting 70-frame insert on dv22; publish its compressed preview locally."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shlex
import subprocess as sp
import sys
import time

HERE=Path(__file__).resolve().parent
R10=HERE.parents[3]
RUN=R10/'ws/LOOKDEV/rollout/cloud/out'
BASE='/data/r10render/look3/look6-4k60/overrides/sword960'
DEST='5090dv22'
SSH=['ssh','-o','BatchMode=yes','-o','ConnectTimeout=7']
def run(args,**kwargs):
    return sp.run(args,check=True,**kwargs)
def remote(h,cmd):
    return run([*SSH,h,cmd],capture_output=True,text=True).stdout
def upload(h,files):
    run(['rsync','-a',*map(str,files),h+':'+BASE+'/'])
def relay(h,names):
    if not names or h==DEST:return
    incoming='incoming-'+h
    remote(DEST,f'mkdir -p {BASE}/{incoming}')
    with sp.Popen([*SSH,h,'cd '+BASE+' && tar cf - '+shlex.join(names)],stdout=sp.PIPE) as sender:
        try:
            run([*SSH,DEST,'cd '+BASE+'/'+incoming+' && tar xf -'],stdin=sender.stdout)
        finally:
            sender.stdout.close()
        assert sender.wait()==0
    remote(DEST,'cd '+BASE+' && cp -l -f '+incoming+'/frames/*.png frames/')
def main():
    ledger=json.loads((RUN/'look4-4k/native-frame-ledger.json').read_text())
    rows=[r for r in ledger['chunks'] if r['tag']=='SEG2' and r['last']>=955]
    def collect(r):
        h=r['host']
        upload(h,[HERE/'verify_piece.py'])
        # The shared production GPUs may still be finishing their preceding jobs.
        want=2 if h=='5090dv26' else 1
        while True:
            count=int(remote(h,f'find {BASE} -maxdepth 1 -name "odd-*-*.json" | wc -l').strip())
            if count==want:break
            time.sleep(24)
        records=json.loads(remote(h,'cd '+BASE+' && python3 verify_piece.py '+shlex.join([json.dumps(r),h])))
        relay(h,[f'frames/f_{int(t):05d}.png' for t in records])
        print('HERO_VERIFIED',h,len(records),flush=True)
        return records
    with ThreadPoolExecutor(max_workers=3) as pool:
        parts=list(pool.map(collect,rows))
    frames={int(t):v for part in parts for t,v in part.items()}
    assert sorted(frames)==list(range(1910,1980)) and len({r['camera'] for r in frames.values()})==1
    archive=RUN/'look6-4k60/overrides/sword960';archive.mkdir(parents=True,exist_ok=True)
    checks=archive/'frames.sha256'
    checks.write_text(''.join(f"{frames[t]['sha256']}  frames/f_{t:05d}.png\n" for t in sorted(frames)))
    source=archive/'source.json'
    scripts={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [HERE/'restore_shot.py',HERE/'render.sh',HERE/'verify_piece.py']}
    source.write_text(json.dumps(dict(tag='SEG2',first=1910,last=1979,lighting='Authored lighting of low-angle sword shot',scripts=scripts,
                              frames=frames,source_evidence=rows),indent=2))
    native=archive/'native.json'
    info=dict(tag='SEG2',source_sha256=rows[0]['source_sha256'],first=1910,last=1979,width=3840,height=2160,scene_samples=64,
              lighting='Original scene lights and materials',source_fps=30,renderer='BLENDER_EEVEE_NEXT',native={t:[r['time'],r['camera'],1.0] for t,r in frames.items()})
    native.write_text(json.dumps(info))
    upload(DEST,[checks,source])
    remote(DEST,'cd '+BASE+' && sha256sum -c frames.sha256 >/dev/null')
    upload(DEST,[native])
    print('HERO_ALL_FRAMES',archive,flush=True)
    ff='/data/r10render/look3/tools/ffmpeg';out='sword960-preview.mp4'
    remote(DEST,'cd '+BASE+' && '+shlex.join([ff,'-v','error','-xerror','-y','-threads','2','-filter_threads','2','-framerate','60','-start_number','1910',
        '-i','frames/f_%05d.png','-frames:v','70','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p10le','-c:v','libx265','-pix_fmt','yuv420p10le',
        '-preset','medium','-crf','18','-x265-params','pools=6:frame-threads=2:bframes=0:keyint=120:scenecut=0:log-level=error',
        '-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1','-tag:v','hvc1','-video_track_timescale','15360',out]))
    run(['rsync','-a',DEST+':'+BASE+'/'+out,str(archive/out)])
    target=R10/'review/R10-look6-32s-hero-4K60-preview.mp4';tmp=archive/'preview-with-audio.mp4'
    run(['ffmpeg','-v','error','-xerror','-y','-i',str(archive/out),'-ss','31.833333333','-i',str(R10/'review/R10-full-look4-1080p.mp4'),'-t','1.166666667',
        '-map','0:v:0','-map','1:a:0','-c','copy','-tag:v','hvc1','-video_track_timescale','15360','-movflags','+faststart',str(tmp)])
    v=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-of','json',str(tmp)]))['streams'][0]
    assert (v['width'],v['height'],v['r_frame_rate'],v['nb_frames'],v['profile'])==(3840,2160,'60/1','70','Main 10')
    tmp.replace(target)
    print('HERO_PREVIEW',target,flush=True)
if __name__=='__main__':main()
