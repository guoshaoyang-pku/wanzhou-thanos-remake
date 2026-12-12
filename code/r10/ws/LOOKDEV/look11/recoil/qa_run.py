from concurrent.futures import ThreadPoolExecutor as Pool
from pathlib import Path
import shlex
import run_remote as r
d=r.d
nodes=['5090dv25','5090dv26','5090dv27']
all_ticks=list(range(4356,4461,2))
parts=[all_ticks[n::3] for n in range(3)]
def part(n):
    node=nodes[n]
    r.deploy(node,['recoil.py','recoil_keys.json','preview.py','probe.py','contact.py'])
    r.run(node,'preview.py',['new','motion',','.join(map(str,parts[n]))],f'final-motion-{n}.log',True)
    r.p.sync(node+':'+d+'/new-motion/',str(Path('new-motion'))+'/')
with Pool(4) as pool:
    jobs=[pool.submit(part,n) for n in range(3)]
    for f in jobs:f.result()
h=nodes[0]
r.p.sync('new-motion/',h+':'+d+'/motion-seq/')
command="""python3 - <<'PY0'
from pathlib import Path
p=Path('motion-seq')
for n,t in enumerate(range(4356,4461,2)):
    target=p/('f_%05d.jpg'%t);assert target.is_file();(p/('seq_%03d.jpg'%n)).unlink(missing_ok=True);(p/('seq_%03d.jpg'%n)).symlink_to(target.name)
PY0
/data/r10render/look3/tools/ffmpeg -nostdin -v error -xerror -y -ss 72.600000 -i /data/r10render/look3/look10-4k60/delivery/R10-full-look10-4K60-HEVC.mp4 -framerate 30 -i motion-seq/seq_%03d.jpg -filter_complex "[0:v]fps=30,scale=768:432,setsar=1[a];[1:v]scale=768:432,setsar=1[b];[a][b]hstack[v]" -map '[v]' -map 0:a -t 1.766667 -c:v libx264 -threads 4 -preset veryfast -crf 16 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart comparison.mp4"""
r.p.remote(h,'cd '+d+' && '+command,timeout=180)
dest=Path('../../../../review/qa/look11/recoil');dest.mkdir(parents=True,exist_ok=True);r.p.sync(h+':'+d+'/comparison.mp4',dest/'comparison.mp4')
