"""Stage the exact native Look4 blends at the same depth as their linked assets."""
import concurrent.futures as cf
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'look3'))
import produce as p

RUN = 'look4-4k'
WORK = p.CLOUD / 'out' / RUN
ROOT = f'{p.REMOTE}/proj/Ideas/wanzhou-thanos-remake/r10/ws/LOOKDEV'
STAGE = f'{ROOT}/{RUN}/scenes'
NATIVE = p.CLOUD.parents[1] / 'look4/scenes'
RECEIPTS = json.loads((p.CLOUD / 'out/look4/native-scenes.json').read_text())
DEPS = json.loads((p.CLOUD / 'out/look4/manifest.json').read_text())['libraries']

def stage(host):
    p.remote(host, f'mkdir -p {STAGE}; for f in {ROOT}/look4/scenes/*.blend; do n=$(basename "$f"); if test ! -e {STAGE}/"$n"; then cp --reflink=auto "$f" {STAGE}/"$n"; fi; done')
    rs = ['rsync', '-ac', '--no-whole-file', '--partial-dir=.rsync-partial', '-e',' '.join(p.SSH)]
    args = ['--include=*.blend', '--exclude=*', str(NATIVE)+'/',f'{host}:{STAGE}/']
    p.call([*rs,'-ni',*args], timeout=250)
    p.call([*rs,*args], timeout=2200)
    sums = ''.join(f'{v["sha256"]}  {STAGE}/{n}\n' for n,v in RECEIPTS.items())+''.join(f'{v}  {p.REMOTE}/proj/{n}\n' for n,v in DEPS.items())
    import shlex
    out=p.remote(host,'printf %s '+shlex.quote(sums)+' | sha256sum -c',timeout=180)
    assert len(out.splitlines()) == len(RECEIPTS)+len(DEPS)
    print('STAGED',host,len(out.splitlines()),flush=True)
    return host

if __name__ == '__main__':
    WORK.mkdir(exist_ok=True)
    for n,v in RECEIPTS.items():
        assert p.digest(NATIVE/n)==v['sha256'], n
    with cf.ThreadPoolExecutor(max_workers=6) as pool:
        for h in pool.map(stage,p.HOSTS): pass
