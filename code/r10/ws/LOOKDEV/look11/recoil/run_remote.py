import sys,shlex
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'production'))
import pipeline as p
scene=p.read(p.OLD/'config/recipe.json')['scenes']['SEG4']
d='/data/r10render/look3/look11-4k60/recoil'
bl='/data/r10render/blender-4.5.17-linux-x64/blender'
def deploy(h,files):
    p.remote(h,shlex.join(['mkdir','-p',d]))
    for f in files:p.sync(Path(__file__).with_name(f),h+':'+d+'/'+f)
def run(h,file,args,log,gpu=False):
    cmd=['nice','-n','18',bl,'-b',scene['remote'],'--disable-autoexec','-t','4','--python-exit-code','2','-P',d+'/'+file,'--',*args]
    if gpu:
        lease="""import sys,subprocess
from pathlib import Path
sys.path.insert(0,'/data/r10render/look3/look10-4k60/passes/SEG5-5370-5597-8eb5f2b6249dd479/config')
import worker
with worker.gpu() as index:
 print('LEASE',index,flush=True)
 subprocess.run(['bash','/data/r10render/look3/look6-4k60/config/on_gpu.sh',str(index),*sys.argv[1:]],check=True)"""
        cmd=['python3','-c',lease,*cmd]
    p.remote(h,'cd '+d+' && '+shlex.join(cmd)+' > '+log+' 2>&1',timeout=1800)
if __name__=='__main__':
    h='5090dv25'
    deploy(h,['bake.py','recoil.py','preview.py'])
    run(h,'bake.py',[],'bake.log')
    p.sync(h+':'+d+'/recoil_keys.json',Path(__file__).with_name('recoil_keys.json'))
    run(h,'preview.py',['new','first','4390,4409,4417,4425,4435,4445,4459'],'preview-first.log',True)
    p.sync(h+':'+d+'/new-first/',str(Path(__file__).with_name('new-first'))+'/')
