"""Validate audio packet identity, presentation times and delivery metadata locally."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
source=Path(sys.argv[1]);output=Path(sys.argv[2]); dest=Path(sys.argv[3])
def packets(file,stream,hashes):
    entries='packet=pts,dts,duration,flags'+(',data_hash' if hashes else '')
    args=['ffprobe','-v','error','-select_streams',stream,'-show_packets','-show_entries',entries,'-of','json']
    if hashes:args+=['-show_data_hash','sha256']
    return json.loads(subprocess.check_output([*args,str(file)]))['packets']
v=packets(output,'v:0',False)
assert len(v)==6884 and all(row['pts']==row['dts']==i*256 and row['duration']==256 for i,row in enumerate(v))
a=packets(output,'a:0',True)
assert a==packets(source,'a:0',True)
streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(output)]))['streams']
video=next(s for s in streams if s['codec_type']=='video')
audio=next(s for s in streams if s['codec_type']=='audio')
assert (video['width'],video['height'],video['profile'],video['r_frame_rate'],video['time_base'],video['nb_frames'],video['color_transfer'],video['pix_fmt'])==(3840,2160,'Main 10','60/1','1/15360','6884','iec61966-2-1','yuv420p10le')
audio_sha=subprocess.check_output(['ffmpeg','-v','error','-i',str(output),'-map','0:a:0','-c','copy','-f','hash','-hash','sha256','-'],text=True).strip().split('=')[-1]
assert audio_sha=='d107f1cf213ffc3ac2d37ce016a7e479df95647db5e9462a14bdc7f33510fb48'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
proof=dict(input_sha256=sha(source),output_sha256=sha(output),bytes=output.stat().st_size,video_frames=len(v),all_pts_and_dts_60fps=True,
    fps=video['r_frame_rate'],duration=video['duration'],width=video['width'],height=video['height'],profile=video['profile'],
    audio_packets_identical=len(a),audio_sha256=audio_sha,audio_samples=int(audio['duration_ts']))
remote=json.loads((dest/'receipts.json').read_text())
assert remote['master_sha256']==proof['output_sha256'] and proof['input_sha256']==remote['input_sha256']
(dest/'delivery.json').write_text(json.dumps(proof,indent=2))
print(json.dumps(proof,indent=1))
