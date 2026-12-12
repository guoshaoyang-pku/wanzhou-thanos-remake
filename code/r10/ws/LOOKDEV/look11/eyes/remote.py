import sys,shlex
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'production'))
import pipeline as p
D='/data/r10render/look11/eyes'
H='5090dv25'
S=p.read(HERE.parent/'uhd120/mapping/map.json')['scenes']['SEG5']['remote']
B='/data/r10render/blender-4.5.17-linux-x64/blender'
def deploy(*files):
    p.remote(H,shlex.join(['mkdir','-p',D]))
    for f in files:p.sync(HERE/f,H+':'+D+'/'+f)
def run(script,args=(),render=False):
    cmd=['nice','-n','18',B,'-b',S,'--disable-autoexec','-t','3','--python-exit-code','2','-P',D+'/'+script,'--',*args]
    if render:
        function="""import sys,subprocess
sys.path.insert(0,'/data/r10render/look3/look10-4k60/passes/SEG5-5370-5597-8eb5f2b6249dd479/config')
import worker
with worker.gpu() as card:
 print('LEASE',card,flush=True)
 subprocess.run(['bash','/data/r10render/look3/look6-4k60/config/on_gpu.sh',str(card),*sys.argv[1:]],check=True)"""
        cmd=['python3','-c',function,*cmd]
    p.remote(H,'cd '+D+' && '+shlex.join(cmd)+' > '+shlex.quote(script+'.log')+' 2>&1',timeout=1800)
