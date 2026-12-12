"""Render/encode new native frames on their existing farm owner and issue per-frame receipts."""
from contextlib import contextmanager
from itertools import groupby
from pathlib import Path
import fcntl
import hashlib
import json
import os
import subprocess
import sys
import time

BASE=Path('/data/r10render/look3/look6-4k60')
HERE=Path(__file__).resolve().parent
FF='/data/r10render/look3/tools/ffmpeg'
BLENDER='/data/r10render/blender-4.5.17-linux-x64/blender'

def read(path):
    return json.loads(path.read_text())

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):
            h.update(block)
    return h.hexdigest()

def save(path, data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,indent=1))
    tmp.replace(path)

def device_free(index):
    def query(*options):
        return subprocess.check_output(['nvidia-smi','-i',str(index),*options],text=True,timeout=15).strip()
    app=query('--query-compute-apps=pid','--format=csv,noheader')
    load,mem=map(int,query('--query-gpu=utilization.gpu,memory.used','--format=csv,noheader,nounits').split(','))
    return not app and load<10 and mem<256

@contextmanager
def gpu(wait=True):
    while True:
        for index in range(8):
            with (BASE.parent/'locks'/f'gpu-{index}.lock').open('a+') as lock:
                try:
                    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                except BlockingIOError:
                    continue
                try:
                    if not device_free(index):continue
                    time.sleep(1)
                    if not device_free(index):continue
                except (subprocess.SubprocessError,ValueError):
                    continue
                yield index
                return
        if not wait:
            raise SystemExit(75)
        time.sleep(8)

def batch(plan,row,folder,first,last,light,guard,factor,inherited,index,recipe):
    folder.mkdir(exist_ok=True)
    verified=folder/'verified.json'
    if not verified.exists():
        for scale in sorted({min(factor,s) for s in (1.,.88,.76,.65)},reverse=True):
            log=folder/f'render-{scale}.log'
            with log.open('w') as f:
                subprocess.run(['bash',str(BASE/'config/on_gpu.sh'),str(index),'nice','-n','18',BLENDER,
                                '-b',plan['scene']['remote'],'--disable-autoexec','-t','8','--python-exit-code','2',
                                '-P',str(HERE/'render_pass.py'),'--',str(folder/'frames'),plan['tag'],str(first),
                                str(last),light,str(int(guard)),inherited or '-'],stdout=f,stderr=f,timeout=5400,check=True,
                               env={**os.environ,'WANZHOU_SHADOW_FACTOR':str(scale),'OPENBLAS_NUM_THREADS':'1','TMPDIR':'/data/r10render/tmp'})
            text=log.read_text()
            if 'Shadow buffer full' not in text and 'LOOK6_EXPOSURES_OK' in text:break
        else:raise RuntimeError(f'Shadow budget exhausted: {folder}')
        save(verified,dict(recipe=recipe,lighting=light,cut_guard=guard,shadow_factor=scale,gpu=index,render_host=row['host']))
    proof=read(verified)
    assert proof['recipe']==recipe
    native=read(folder/'native.json')
    assert (native['source_sha256'],native['width'],native['height'],native['scene_samples'])==(plan['scene']['sha256'],3840,2160,64)
    records={}
    for t in range(first,last+1):
        timecode,camera,_=native['native'][str(t)]
        assert timecode==t/2 and camera
        image=folder/'frames'/f'f_{t:05d}.png'
        records[t]=dict(path=str(image),sha256=sha(image),time=timecode,camera=camera,**proof)
    return records

def render(name,host=None):
    plan=read(HERE/'pass.json');recipe=sha(HERE/'pass.json')
    row=plan['jobs'][name];dest=HERE.parent/'pieces'/name
    if host is not None:
        assert host in plan['render_hosts']
        row['host']=host
    dest.mkdir(exist_ok=True,parents=True)
    with (dest/'lock').open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        note=dest/'pass-verified.json'
        if note.is_file():
            assert read(note)['recipe']==recipe
            return
        proofs={}
        with gpu(wait=host is None) as index:
            assert sha(BASE/'config/recipe.json')==plan['base_recipe']
            assert sha(Path(plan['scene']['remote']))==plan['scene']['sha256']
            print('RUNNING',name,index,flush=True)
            for config,ticks in groupby(range(row['lo'],row['hi']+1),key=lambda t: row['settings'][str(t)]):
                ticks=list(ticks)
                folder=dest/f'{ticks[0]}-{ticks[-1]}'
                proofs.update(batch(plan,row,folder,ticks[0],ticks[-1],*config,index,recipe))
        assert len(proofs)==row['hi']-row['lo']+1
        save(note,dict(recipe=recipe,name=name,frames=proofs))
        print('VERIFIED',name,len(proofs),flush=True)

def encode(name):
    plan=read(HERE/'assembly.json');recipe=sha(HERE/'assembly.json');row=plan['jobs'][name]
    dest=HERE.parent/'chunks'/name;dest.mkdir(exist_ok=True,parents=True)
    with (dest/'lock').open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        note=dest/'verified.json';out=dest/'chunk.mp4'
        if note.is_file() and out.is_file():
            assert read(note)['recipe']==recipe and sha(out)==read(note)['sha256']
            return
        baseline=Path(row['prior']['remote'])
        assert sha(baseline/'chunk.mp4')==row['prior']['sha256']
        folder=dest/'frames';folder.mkdir(exist_ok=True)
        n=row['last']-row['first']+1
        for t in range(row['first'],row['last']+1):
            edit=row['replacements'].get(str(t));name_png=f'f_{t:05d}.png'
            source=Path(edit['path']) if edit else Path(row['prior'].get('native_frames',baseline/'frames'))/name_png
            assert source.is_file()
            expected=edit or row.get('source_exposure',{}).get(str(t))
            if expected and 'sha256' in expected:
                assert sha(source)==expected['sha256'], ('Wrong signed native frame',name,t)
            target=folder/name_png
            if not target.exists():target.symlink_to(source)
            assert target.resolve()==source.resolve()
        # Old chunks use P-frames without reordered pictures. Their leading
        # packets are playable up to the edit and can be copied byte for byte.
        first_edit=min(map(int,row['replacements']))
        prefix_count=first_edit-row['first']
        tmp=dest/'candidate.mp4'
        stop=row['copy_tail_from']
        suffix_count=row['last']+1-stop
        rendered=dest/'edited-gop.mp4' if prefix_count or suffix_count else tmp
        key_times=[f'{(t-first_edit)/60:.9f}' for t in row['intra'] if first_edit<t<stop]
        forced=['-forced-idr','1','-force_key_frames',','.join(key_times)] if key_times else []
        subprocess.run(['nice','-n','19',FF,'-v','error','-xerror','-y','-threads','2','-filter_threads','2','-framerate','60',
                        '-start_number',str(first_edit),'-i',str(folder/'f_%05d.png'),'-frames:v',str(stop-first_edit),'-vf',
                        'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p10le','-c:v','libx265','-pix_fmt','yuv420p10le',
                        '-preset','medium','-crf','18','-profile:v','main10',*forced,'-x265-params','pools=6:frame-threads=2:bframes=0:keyint=120:scenecut=0:log-level=error',
                        '-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1','-tag:v','hvc1',
                        '-video_track_timescale','15360',str(rendered)],check=True)
        parts=[]
        if prefix_count:
            prefix=dest/'original-prefix.mp4'
            subprocess.run([FF,'-v','error','-xerror','-y','-i',str(baseline/'chunk.mp4'),'-map','0:v:0',
                            '-frames:v',str(prefix_count),'-c:v','copy','-tag:v','hvc1','-video_track_timescale',
                            '15360',str(prefix)],check=True)
            parts.append((prefix,prefix_count))
        parts.append((rendered,stop-first_edit))
        if suffix_count:
            suffix=dest/'original-suffix.mp4'
            # The first copied tail packet is an IDR in the signed input master.
            seek=(stop-row['first'])/60
            subprocess.run([FF,'-v','error','-xerror','-y','-i',str(baseline/'chunk.mp4'),'-ss',f'{seek:.9f}',
                            '-map','0:v:0','-frames:v',str(suffix_count),'-c:v','copy','-tag:v','hvc1',
                            '-video_track_timescale','15360',str(suffix)],check=True)
            parts.append((suffix,suffix_count))
        if len(parts)>1:
            idx=dest/'concat.txt';lines=[];count=0;us=0
            for path,length in parts:
                count+=length;end=(count*1_000_000+30)//60
                lines.append(f"file '{path}'\nduration {(end-us)/1e6:.6f}\n");us=end
            idx.write_text(''.join(lines))
            subprocess.run([FF,'-v','error','-xerror','-y','-f','concat','-safe','0','-i',str(idx),
                            '-c:v','copy','-tag:v','hvc1','-video_track_timescale','15360',str(tmp)],check=True)
        progress=dest/'decode.log'
        subprocess.run(['nice','-n','19',FF,'-v','error','-xerror','-threads','3','-i',str(tmp),'-progress',str(progress),'-f','null','-'],check=True)
        assert int([l[6:] for l in progress.read_text().splitlines() if l.startswith('frame=')][-1])==n
        checksum=sha(tmp);tmp.replace(out)
        save(note,dict(recipe=recipe,name=name,sha256=checksum,frames=n,changed_ticks=sorted(map(int,row['replacements']))))

if __name__=='__main__':
    {'render':render,'encode':encode}[sys.argv[1]](*sys.argv[2:])
