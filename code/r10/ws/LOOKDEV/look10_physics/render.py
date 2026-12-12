"""Render an isolated 60 Hz motion proof against signed Look10 assets. No blend writes."""
from pathlib import Path
import bpy,sys,os,json,hashlib,struct,importlib.util
from itertools import groupby
from time import time
HERE=Path(__file__).resolve().parent
BASE=Path('/data/r10render/look3')
CFG=BASE/'look6-4k60/config'
sys.path[0:0]=[str(HERE),str(CFG)]
import motion,wanzhou_sun,scale_compositor
def digest(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
tag,part,lo,hi,slug=sys.argv[sys.argv.index('--')+1:]
lo=int(lo);hi=int(hi)
s=bpy.context.scene
out=HERE/'renders'/slug;out.mkdir(parents=True,exist_ok=True)
assert digest(CFG/'recipe.json')=='2391f9fdc86c6ce9a2901aa33e24246d70448f995ce71ff00f3bbfeaea4d00b1'
src=digest(bpy.data.filepath)
assert src==json.load(open(CFG/'recipe.json'))['scenes'][tag]['sha256']
assert all(os.path.exists(bpy.path.abspath(x.filepath,library=x.parent)) for x in bpy.data.libraries)
assert s.render.engine=='BLENDER_EEVEE_NEXT' and s.render.fps==30
wanzhou_sun.apply(s)
if tag=='SEG5':
    start=5210 if lo<5370 else 5370
    base=next((BASE/'look10-4k60/passes').glob('SEG5-'+str(start)+'-*'))/'config'
    def install(p):
        pl=json.load(open(p/'pass.json'));assets=p/'assets'
        for name,h in pl['assets'].items():assert digest(assets/name)==h
        sys.path.insert(0,str(assets))
        spec=importlib.util.spec_from_file_location('patch_'+p.parent.name,assets/pl['patch'])
        mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
        mod.apply(s)
    plan=json.load(open(base/'pass.json'))
    inherited={x[3] for j in plan['jobs'].values() for k,x in j['settings'].items() if lo<=int(k)<=hi}
    assert len(inherited)==1
    for ident in next(iter(inherited)).split('~'):install(base/'inherited'/ident)
    install(base)
if part=='spares':
    import spares
    selected=spares.fix(s,slug)
    assert min(selected)==lo and max(selected)==hi
else:
    motion.apply(s,part)
    selected=range(lo,hi+1)
W,H=1280,720
s.render.resolution_x=W;s.render.resolution_y=H;s.render.resolution_percentage=100
s.eevee.taa_render_samples=16;s.eevee.shadow_pool_size='1024'
s.eevee.shadow_ray_count=max(4,s.eevee.shadow_ray_count)
scale_compositor.match_framing(s,W)
im=s.render.image_settings;im.file_format='PNG';im.color_mode='RGB';im.color_depth='8';im.compression=12
s.render.use_file_extension=True;s.render.filepath=str(out/'f_#####')
windows=json.loads(s.get('look5_shadow_windows','[]'))
default=s.get('look5_shadow_native_default',s.eevee.shadow_resolution_scale)
cams=sorted([(m.frame,m.camera) for m in s.timeline_markers if m.camera],key=lambda x:x[0])
def settings(k):
    cam=next((o for t,o in reversed(cams) if 2*t<=k),s.camera)
    factor=next((v for a,b,v in reversed(windows) if a<=k/2<b+1),default)
    return cam,factor
plan={k:settings(k) for k in selected}
for marker in s.timeline_markers:
    if marker.camera:marker.camera=None
s.render.frame_map_old=1;s.render.frame_map_new=2;s.frame_step=1
seen={}
def observe(scene):
    k=scene.frame_current
    seen[k]=(scene.frame_current_final,scene.camera.name)
bpy.app.handlers.render_pre.append(observe)
t=time()
for ((cam,scale),_),group in groupby(plan,key=lambda k:(plan[k],k if part=='spares' else 0)):
    kk=list(group);s.camera=cam;s.eevee.shadow_resolution_scale=scale
    s.frame_end=kk[-1];s.frame_start=kk[0];s.frame_set(kk[0])
    assert s.camera==cam and abs(s.frame_current_final-kk[0]/2)<1e-5
    bpy.ops.render.render(animation=True)
for k in plan:
    assert seen[k]==(k/2,plan[k][0].name)
    with (out/f'f_{k:05d}.png').open('rb') as f:
        h=f.read(29);f.seek(-12,2);tail=f.read()
    assert struct.unpack('>IIBB',h[16:26])==(W,H,8,2) and tail[4:8]==b'IEND'
receipt=dict(tag=tag,part=part,lo=lo,hi=hi,host=os.uname().nodename,gpu=os.getenv('CUDA_VISIBLE_DEVICES'),version=bpy.app.version_string,scene=src,code={p:digest(HERE/p) for p in (('render.py','motion.py','spares.py') if part=='spares' else ('render.py','motion.py'))},width=W,height=H,samples=s.eevee.taa_render_samples,seconds=time()-t,frames=seen)
(out/'receipt.json').write_text(json.dumps(receipt))
print('COMPLETE',slug,len(seen),time()-t,flush=True)
