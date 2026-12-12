from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'look3'))
import produce as p

HERE=Path(__file__).parent.resolve()
WORK=p.CLOUD/'out/look5-4k60'
PREV=p.CLOUD/'out/look4-4k'
REMOTE=p.REMOTE+'/look3/look5-4k60'
CFG=REMOTE+'/config'
def setup(h):
    p.remote(h,f'mkdir -p {CFG} {REMOTE}/results {REMOTE}/attempts')
    files=[HERE/n for n in ('render_half.py','worker.sh','half_probe.sh')]+[PREV/'config'/n for n in ('scale_compositor.py','on_gpu.sh')]
    rs=['rsync','-a','-e',' '.join(p.SSH)]
    dest=[*[str(f) for f in files],h+':'+CFG+'/']
    p.call([*rs,'-ni',*dest],timeout=65)
    p.call([*rs,*dest],timeout=90)
    s=p.remote(h,f'cd {CFG} && sha256sum '+ ' '.join(f.name for f in files))
    assert [line.split()[0] for line in s.splitlines()]==[p.digest(f) for f in files]
    return h
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=6) as pool: print(list(pool.map(setup,p.HOSTS)))
