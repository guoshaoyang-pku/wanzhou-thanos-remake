"""A single idle GPU holds the farm lock while producing verifiable native segments."""
import argparse
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
from guides import FF,run as make_guides

BASE=Path('/data/r10render/look10/dlss')
CODE=Path(__file__).resolve().parent
FILM=BASE/'input.mp4'
SDK=Path('/data/r10render/look4/dlss-experiment/sdk/lib')
SHOTS=json.loads((CODE/'cuts.json').read_text())
assert SHOTS['frames']==6884 and SHOTS['fps']==60
def chunks():
    items=[]
    for lo,hi in zip(SHOTS['cuts'],SHOTS['cuts'][1:]+[6884]):
        # Prefer camera cuts to avoid history resets and use 16-frame preroll
        # whenever a long camera has to be split for parallel computation.
        pieces=(hi-lo+119)//120
        for k in range(pieces):
            start=lo+(hi-lo)*k//pieces
            end=lo+(hi-lo)*(k+1)//pieces
            items.append([max(lo,start-16),start,end])
    return items
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        while data:=f.read(1<<20): h.update(data)
    return h.hexdigest()
def gpu_field(gpu,names):
    return subprocess.check_output(['nvidia-smi','-i',str(gpu),f'--query-gpu={names}','--format=csv,noheader,nounits'],text=True).strip().split(', ')
def idle(gpu):
    util,mem=map(int,gpu_field(gpu,'utilization.gpu,memory.used'))
    procs=subprocess.check_output(['nvidia-smi','-i',str(gpu),'--query-compute-apps=pid','--format=csv,noheader'],text=True).strip()
    return not procs and util<10 and mem<256
def process(gpu,item,out):
    lo,start,end=item
    name=f'{start:05d}-{end:05d}'
    part=out/name
    part.mkdir(parents=True,exist_ok=True)
    if (part/'done.json').exists():return
    start_time=time.monotonic()
    tmp=Path('/dev/shm')/f'wz10-{os.getpid()}-{start}'
    tmp.mkdir()
    try:
        guidance=tmp/'guide.bin'
        n=make_guides(str(FILM),lo,end,set(SHOTS['cuts']),guidance)
        gtime=time.monotonic()-start_time
        pci=gpu_field(gpu,'pci.bus_id')[0].lower().replace('00000000:','0000:')
        env={**os.environ,'RENDER_BUS':pci,'VK_ICD_FILENAMES':'/etc/vulkan/icd.d/nvidia_icd.json','LD_LIBRARY_PATH':str(SDK),'OMP_NUM_THREADS':'5','OMP_PROC_BIND':'false','OUTPUT_START':str(start),'OUTPUT_END':str(end)}
        decoder=[FF,'-nostdin','-v','error','-xerror','-ss',f'{lo*1000000//60}us','-threads','5','-i',str(FILM),'-map','0:v:0','-an','-frames:v',str(n),'-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=full:flags=bicubic+accurate_rnd+full_chroma_int,format=rgb48le','-filter_threads','3','-threads','1','-pix_fmt','rgb48le','-f','rawvideo','-']
        final=part/'render.mp4'
        staging=part/'render.partial.mp4'
        encoder=[FF,'-nostdin','-v','error','-xerror','-y','-f','rawvideo','-pixel_format','rgb48le','-video_size','3840x2160','-framerate','60','-i','-','-an','-frames:v',str(end-start),'-vf','scale=out_color_matrix=bt709:in_range=full:out_range=tv:flags=bicubic+accurate_rnd+full_chroma_int,format=yuv420p10le','-filter_threads','3','-c:v','libx265','-preset','veryfast','-crf','16','-x265-params','pools=6:frame-threads=2:bframes=0:open-gop=0:scenecut=0:keyint=120:log-level=error','-color_range','tv','-colorspace','bt709','-color_trc','iec61966-2-1','-color_primaries','bt709','-tag:v','hvc1','-video_track_timescale','15360','-movflags','+faststart',str(staging)]
        run=[str(CODE/'stream'),str(guidance),str(part/'cache'),'3840','2160','3840','2160',str(SDK)]
        with (part/'process.log').open('w') as log:
            dec=subprocess.Popen(decoder,stdout=subprocess.PIPE,stderr=log)
            enc=subprocess.Popen(encoder,stdin=subprocess.PIPE,stderr=log)
            try:
                ng=subprocess.Popen(run,stdin=dec.stdout,stdout=enc.stdin,stderr=log,env=env)
                dec.stdout.close();enc.stdin.close()
                status=(ng.wait(),dec.wait(),enc.wait())
                if status!=(0,0,0):raise RuntimeError((name,status))
            finally:
                for proc in (dec,enc):
                    if proc.poll() is None:proc.terminate();proc.wait()
        log=(part/'process.log').read_text()
        hits=[int(x.split()[1]) for x in log.splitlines() if x.startswith('FRAME_DONE ')]
        assert hits==list(range(lo,end)) and 'Requested NGX mode DLAA' in log and 'DLSS SR available=1' in log
        assert 'Selected PCI '+pci in log and 'RUN_DONE frames='+str(n)+' ' in log
        staging.replace(final)
        rec=dict(input_sha256=SHOTS['sha256'],codec='hevc Main 10',width=3840,height=2160,fps=60,guide_start=lo,start=start,end=end,gpu=gpu,pci=pci,host=os.uname().nodename,eval_count=n,encoded_frames=end-start,seconds=round(time.monotonic()-start_time,3),guide_seconds=round(gtime,3),file_sha256=sha(final),runner_sha256=sha(CODE/'stream'),cuts=[f for f in SHOTS['cuts'] if lo<=f<end])
        path=part/'done.tmp';path.write_text(json.dumps(rec,indent=1));path.replace(part/'done.json')
        print('DONE',name,rec['seconds'],'s',flush=True)
    finally:
        shutil.rmtree(tmp)
def main():
    p=argparse.ArgumentParser();p.add_argument('gpu',type=int);p.add_argument('--pilot',action='store_true');p.add_argument('--shard',choices=['all','22','23'],default='all');a=p.parse_args()
    out=BASE/('pilot' if a.pilot else 'parts');out.mkdir(exist_ok=True,parents=True)
    assert sha(FILM)==SHOTS['sha256']
    work=[[6116,6116,6128]] if a.pilot else chunks()
    if a.shard!='all':work=[i for j,i in enumerate(work) if (j%5<3 if a.shard=='22' else j%5>=3)]
    while True:
        todo=[i for i in work if not (out/f'{i[1]:05d}-{i[2]:05d}'/'done.json').exists()]
        if not todo:break
        with open('/data/r10render/look3/locks/gpu-'+str(a.gpu)+'.lock','a') as lock:
            try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:time.sleep(5);continue
            if not idle(a.gpu):time.sleep(4);continue
            time.sleep(1)
            if not idle(a.gpu):continue
            for item in todo:
                name=f'{item[1]:05d}-{item[2]:05d}'
                with (out/(name+'.claim')).open('a') as claim:
                    try:fcntl.flock(claim,fcntl.LOCK_EX|fcntl.LOCK_NB)
                    except BlockingIOError:continue
                    if (out/name/'done.json').exists():continue
                    print('START',name,'GPU',a.gpu,flush=True)
                    process(a.gpu,item,out)
                    break
            else:
                return
if __name__=='__main__':main()
