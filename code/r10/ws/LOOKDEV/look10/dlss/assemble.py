"""Produce a 60-Hz HEVC + stream-copied AAC MP4 after all NGX receipts match."""
import hashlib
import json
from pathlib import Path
import subprocess
from worker import BASE,CODE,FILM,FF,SHOTS,chunks,sha
parts=BASE/'parts'
destination=BASE/'delivery'
destination.mkdir(exist_ok=True)
idx=[]
records=[]
total=0
us=0
expected_sources=sha(FILM)
expected_runner=sha(CODE/'stream')
assert expected_sources==SHOTS['sha256']
for lo,start,end in chunks():
    part=parts/f'{start:05d}-{end:05d}'
    rec=json.loads((part/'done.json').read_text())
    assert [rec['guide_start'],rec['start'],rec['end']]==[lo,start,end]
    assert total==start and rec['input_sha256']==expected_sources and rec['runner_sha256']==expected_runner
    p=part/'render.mp4'
    assert sha(p)==rec['file_sha256']
    rows=[line.split() for line in (part/'process.log').read_text().splitlines() if line.startswith('FRAME_DONE ')]
    assert [int(r[1]) for r in rows]==list(range(lo,end))
    resets=[int(r[1]) for r in rows if r[2]=='reset=1']
    assert resets==[lo] and rec['eval_count']==len(rows)
    total=end
    next_us=(total*1000000+30)//60
    idx.append(f"file '{p}'\nduration {(next_us-us)/1e6:.6f}\n")
    us=next_us
    records.append(rec)
assert total==6884 and len(SHOTS['cuts'])==69
table=destination/'parts.txt';table.write_text(''.join(idx))
out=destination/'R10-full-look9-DLSS-4K60-HEVC.mp4'
subprocess.run([FF,'-v','error','-xerror','-y','-f','concat','-safe','0','-i',str(table),'-i',str(FILM),'-map','0:v:0','-map','1:a:0','-c','copy','-tag:v','hvc1','-video_track_timescale','15360','-movflags','+faststart',str(out)],check=True)
records_path=destination/'receipts.json'
records_path.write_text(json.dumps({'input_sha256':expected_sources,'master_sha256':sha(out),'output_bytes':out.stat().st_size,'runner_sha256':expected_runner,'source_ticks':total,'temporal_evaluations':sum(r['eval_count'] for r in records),'true_cuts':SHOTS['cuts'],'parts':records},indent=1))
print('ASSEMBLED',total,sha(out),flush=True)
