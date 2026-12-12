"""Blender 4.5 render job. One frame per original quarter frame, stopping at shot boundaries."""
import bpy,sys,json,os,hashlib,struct
from pathlib import Path
home=Path(__file__).resolve().parent.parent
cfg=Path('/data/r10render/look3/look6-4k60/config')
sys.path[:0]=[str(home/'mapping'),str(cfg)]
from scale_compositor import match_framing
from apply import apply
args=sys.argv[sys.argv.index('--')+1:]
job=json.loads(Path(args[0]).read_text())
out=Path(args[1]);out.mkdir(exist_ok=True,parents=True)
jobid=job['key']
shot=job['run']
tag=shot['tag']
source=Path(bpy.data.filepath)
with source.open('rb') as fd:scene_hash=hashlib.file_digest(fd,'sha256').hexdigest()
assert scene_hash==job['source']['sha256']
s=bpy.context.scene
a,b=job['start']+shot['offset'],job['end']+shot['offset']
assert shot['start']<=job['start']<job['end']<=shot['end']
assert s.frame_start*4<=a<b<=4*(s.frame_end+1),(s.frame_start,s.frame_end,a,b)
assert s.render.engine=='BLENDER_EEVEE_NEXT'
assert s.render.frame_map_new==s.render.frame_map_old and s.render.fps==30
assert all(os.path.exists(bpy.path.abspath(x.filepath,library=x.parent)) for x in bpy.data.libraries)
apply(s,shot)
for m in s.timeline_markers:
    if m.camera: m.camera=None
s.camera=s.objects[shot['camera']]
s.render.resolution_x=7680
s.render.resolution_y=4320
s.render.resolution_percentage=100
s.eevee.taa_render_samples=64
s.eevee.shadow_pool_size='1024'
s.eevee.shadow_ray_count=max(4,s.eevee.shadow_ray_count)
s.eevee.shadow_resolution_scale=shot['shadow_scale']*float(os.environ.get('FARM_SHADOW_MULT','1.0'))
match_framing(s,7680)
s.render.compositor_device=os.environ.get('FARM_COMPOSITOR','GPU')
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.color_depth='16'
s.render.image_settings.compression=0
s.render.use_file_extension=True
s.render.use_overwrite=True
s.render.use_placeholder=False
s.render.frame_map_old=1;s.render.frame_map_new=4
s.frame_step=1
s.render.filepath=str(out/'f_#####')
s.frame_end=b-1;s.frame_start=a;s.frame_set(a)
seen={}
def on_frame(scene):
    t=scene.frame_current
    seen[t]=[scene.frame_current_final,scene.camera.name,round(scene.eevee.shadow_resolution_scale,6)]
bpy.app.handlers.render_pre.append(on_frame)
print('NATIVE_8K120',jobid,s.camera.name,s.render.compositor_device,a,b,flush=True)
bpy.ops.render.render(animation=True)
bpy.app.handlers.render_pre.remove(on_frame)
assert sorted(seen)==list(range(a,b)),seen
for t,(native,camera,value) in seen.items():
    assert abs(native-t/4)<.000001 and camera==shot['camera'],(native,t,camera,shot['camera'])
    with (out/f'f_{t:05d}.png').open('rb') as fd:
        head=fd.read(29);fd.seek(-12,2);tail=fd.read()
    assert head[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>IIBB',head[16:26])==(7680,4320,16,2) and tail[4:8]==b'IEND'
note=dict(jobid=jobid,scene_sha256=scene_hash,raster=[7680,4320],source_fps=30,samples=s.eevee.taa_render_samples,
          version=bpy.app.version_string,device=s.render.compositor_device,native=seen)
(out.parent/'native.json').write_text(json.dumps(note))
print('EXPOSURES_VALID',jobid,len(seen),flush=True)
