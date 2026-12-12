"""Run four independent NGX temporal histories per camera over consecutive 4K layers."""
import argparse
import concurrent.futures
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path('/data/r10render/look11/layers')
OLD = Path('/data/r10render/look10/dlss/code')
sys.path.insert(0, str(OLD))
import worker as w
SOURCE = ROOT/'input/R10-full-look11-DLSS-4K60-HEVC.mp4'
SOURCE_SHA = '2437d131c80b51f471361cf07ab29965db4645e9510f16b1f741c3480c6ec0ef'
RUNNER_SHA = 'f100d1c556eee490ff02117c4250b9de64e8b1fdbc90442a31d9e3e73d4065cb'
WIDTH, HEIGHT = 3840, 2160
PROFILE = 'pools=5:frame-threads=2:bframes=0:open-gop=0:scenecut=0:keyint=120:log-level=error'

def atomic_json(path, value):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(value, indent=1))
    tmp.replace(path)

def encode_rgb(raw, output, frames):
    cmd = [w.FF,'-nostdin','-v','error','-xerror','-y','-f','rawvideo','-pixel_format','rgb48le',
           '-video_size','3840x2160','-framerate','60','-i',str(raw),'-an','-frames:v',str(frames),
           '-vf','scale=out_color_matrix=bt709:in_range=full:out_range=tv:flags=bicubic+accurate_rnd+full_chroma_int,format=yuv420p10le',
           '-filter_threads','3','-c:v','libx265','-preset','veryfast','-crf','16','-x265-params',PROFILE,
           '-color_range','tv','-colorspace','bt709','-color_trc','iec61966-2-1','-color_primaries','bt709',
           '-tag:v','hvc1','-video_track_timescale','15360','-movflags','+faststart',str(output)]
    subprocess.run(cmd,check=True)

def camera(gpu, start, end, part):
    part.mkdir(exist_ok=True,parents=True)
    frames=end-start
    pci=w.gpu_field(gpu,'pci.bus_id')[0].lower().replace('00000000:','0000:')
    env={**os.environ,'RENDER_BUS':pci,'VK_ICD_FILENAMES':'/etc/vulkan/icd.d/nvidia_icd.json',
         'LD_LIBRARY_PATH':str(w.SDK),'OMP_NUM_THREADS':'5','OMP_PROC_BIND':'false',
         'OUTPUT_START':str(start),'OUTPUT_END':str(end)}
    with tempfile.TemporaryDirectory(dir='/dev/shm',prefix='wz11-layers-') as tmp, concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        temp=Path(tmp)
        guide=temp/'guides.bin'
        assert w.make_guides(str(SOURCE),start,end,set(w.SHOTS['cuts']),guide)==frames
        guide_hash=w.sha(guide)
        source_raw=None
        pending=None
        for level in range(2,6):
            next_raw=temp/f'L{level}.rgb'
            seconds=time.monotonic()
            decoder=None
            if source_raw is None:
                decoder=subprocess.Popen([w.FF,'-nostdin','-v','error','-xerror','-ss',f'{start*1000000//60}us','-threads','5','-i',str(SOURCE),
                    '-map','0:v:0','-an','-frames:v',str(frames),'-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=full:flags=bicubic+accurate_rnd+full_chroma_int,format=rgb48le',
                    '-filter_threads','3','-threads','1','-pix_fmt','rgb48le','-f','rawvideo','-'],stdout=subprocess.PIPE)
                source_pipe=decoder.stdout
            else:
                source_pipe=source_raw.open('rb')
            log_path=part/f'L{level}.log'
            cmd=[str(OLD/'stream'),str(guide),str(part/f'cache-{level}'),'3840','2160','3840','2160',str(w.SDK)]
            try:
                with next_raw.open('wb') as out, log_path.open('w') as log, source_pipe:
                    subprocess.run(cmd,stdin=source_pipe,stdout=out,stderr=log,env=env,check=True)
            finally:
                if decoder is not None and decoder.wait() != 0:
                    raise RuntimeError('source decode failed')
            text=log_path.read_text()
            evaluated=[line.split() for line in text.splitlines() if line.startswith('FRAME_DONE ')]
            assert [int(x[1]) for x in evaluated]==list(range(start,end))
            assert [int(x[1]) for x in evaluated if x[2]=='reset=1']==[start]
            assert 'Requested NGX mode DLAA' in text and 'Selected PCI '+pci in text
            assert next_raw.stat().st_size==WIDTH*HEIGHT*6*frames
            if pending:pending.result()
            if source_raw:source_raw.unlink()
            rec={'input_sha256':SOURCE_SHA,'runner_sha256':RUNNER_SHA,'guide_sha256':guide_hash,'layer':level,
                 'start':start,'end':end,'evaluations':len(evaluated),'true_reset':start,'gpu':gpu,'pci':pci,
                 'host':os.uname().nodename,'source_layer':level-1,'source_format':'rgb48le' if level>2 else 'Look11 DLAA1 HEVC Main 10',
                 'seconds_ngx':round(time.monotonic()-seconds,3)}
            def finish(raw,level,rec):
                output=part/f'L{level}.partial.mp4'
                encode_rgb(raw,output,frames)
                rec['file_sha256']=w.sha(output)
                output.replace(part/f'L{level}.mp4')
                atomic_json(part/f'L{level}.json',rec)
                print('DONE',start,end,level,flush=True)
            pending=pool.submit(finish,next_raw,level,rec)
            source_raw=next_raw
        pending.result()

def work(gpu, host):
    assert w.sha(SOURCE)==SOURCE_SHA and w.sha(OLD/'stream')==RUNNER_SHA
    jobs=json.loads((ROOT/'code/plan.json').read_text())['hosts'][host]
    (ROOT/'parts').mkdir(parents=True,exist_ok=True)
    while any(not (ROOT/'parts'/f'{s:05d}-{e:05d}'/'L5.json').exists() for s,e in jobs):
        with open('/data/r10render/look3/locks/gpu-'+str(gpu)+'.lock','a') as lease:
            try:fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:time.sleep(5);continue
            if not w.idle(gpu):time.sleep(4);continue
            time.sleep(1)
            if not w.idle(gpu):continue
            for s,e in jobs:
                part=ROOT/'parts'/f'{s:05d}-{e:05d}'
                part.mkdir(parents=True,exist_ok=True)
                if (part/'L5.json').exists():continue
                with (part/'claim').open('a') as claim:
                    try:fcntl.flock(claim,fcntl.LOCK_EX|fcntl.LOCK_NB)
                    except BlockingIOError:continue
                    if (part/'L5.json').exists():continue
                    print('START',s,e,'GPU',gpu,flush=True)
                    camera(gpu,s,e,part)
                    break
            else:return
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('gpu',type=int);p.add_argument('host');args=p.parse_args()
    work(args.gpu,args.host)
