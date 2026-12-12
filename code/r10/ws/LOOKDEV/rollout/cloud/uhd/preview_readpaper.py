"""Frame-accurate 852–954 UHD preview with the master AAC excerpt."""
from pathlib import Path
import json
from produce_uhd import p, WORK, OLD, jobs, video
first,last=852,954
frames=last-first+1
dest=p.R10/'review/R10-look5-31s-4K-preview.mp4'
pieces=sorted([(a,b) for t,a,b in jobs() if t=='SEG2' and a<=last and b>=first])
chunks=[WORK/'chunks'/(p.chunk_name('SEG2',a,b)+'.mp4') for a,b in pieces]
revision=json.loads((WORK/'scene-revisions.json').read_text())['SEG2-look4.blend']
assert revision.get('ranges')==[[first,last]], 'Expected the revised full performance'
assert all(c.exists() for c in chunks)
host='5090dv25'
root=p.REMOTE+'/look3/look4-4k/preview-'+revision['sha256'][:12]
p.remote(host,f'mkdir -p {root}')
index=WORK/'readpaper-preview-concat.txt'
index.write_text(''.join(f"file '{f.name}'\nduration {(b-a+1)/30:.6f}\n" for f,(a,b) in zip(chunks,pieces)))
rs=['rsync','-a','-e',' '.join(p.SSH)]
paths=[str(v) for v in [*chunks,index]] + [f'{host}:{root}/']
p.call([*rs,'-ni',*paths],timeout=60)
p.call([*rs,*paths],timeout=180)
trim=first-pieces[0][0]
enc=f"""cd {root} && nice -n18 {p.REMOTE}/look3/tools/ffmpeg -y -v error -xerror -threads 4 -f concat -safe 0 -i {index.name} -vf 'trim=start_frame={trim}:end_frame={trim+frames},setpts=N/(30*TB)' -r 30 -fps_mode cfr -enc_time_base 1:30 -frames:v {frames} -c:v libx265 -pix_fmt yuv420p10le -preset fast -crf 15 -x265-params 'pools=8:frame-threads=3:bframes=0:log-level=error' -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc iec61966-2-1 -tag:v hvc1 -video_track_timescale 15360 video.mp4"""
p.remote(host,enc,timeout=450)
tmp=WORK/'readpaper-852-954.mp4'
p.call([*rs,'-ni',f'{host}:{root}/video.mp4',str(tmp)],timeout=40)
p.call([*rs,f'{host}:{root}/video.mp4',str(tmp)],timeout=90)
assert p.digest(tmp)==p.remote(host,f'sha256sum {root}/video.mp4').split()[0]
video(tmp,frames)
out=WORK/'readpaper-final.tmp.mp4'
p.call(['ffmpeg','-v','error','-xerror','-y','-i',tmp,'-ss',f'{first/30:.9f}','-i',OLD,'-t',f'{frames/30:.9f}',
        '-map','0:v:0','-map','1:a:0','-c','copy','-tag:v','hvc1','-video_track_timescale','15360','-movflags','+faststart',out])
vid=video(out,frames)
assert vid['start_pts']==0 and int(vid['duration_ts'])==frames*512
out.replace(dest)
print('EXACT_PREVIEW',first,last,frames,dest,flush=True)
