"""Render every native 120 Hz exposure from the frozen 30 Hz Blender animation."""
from itertools import groupby
from pathlib import Path
import hashlib
import json
import os
import struct
import sys
import bpy

out, tag, lo, hi = sys.argv[sys.argv.index('--')+1:]
out=Path(out)
out.mkdir(parents=True,exist_ok=True)
lo,hi=int(lo),int(hi)
cfg=Path('/data/r10render/look3/look6-4k60/config')
sys.path.insert(0,str(cfg))
from scale_compositor import match_framing
manifest=json.loads((cfg/'recipe.json').read_text())
probe=manifest.get('probe',False)
source=Path(bpy.data.filepath)
with source.open('rb') as fd:
    scene_hash=hashlib.file_digest(fd,'sha256').hexdigest()
assert scene_hash==manifest['scenes'][tag]['sha256'],(source,scene_hash)
scene=bpy.context.scene
begin,end=scene.frame_start,scene.frame_end
assert 4*begin<=lo<=hi<=4*end+3
assert scene.render.engine=='BLENDER_EEVEE_NEXT'
assert scene.render.frame_map_new==scene.render.frame_map_old
assert all(os.path.exists(bpy.path.abspath(x.filepath,library=x.parent)) for x in bpy.data.libraries)
if not probe or (cfg/'wanzhou_sun.py').exists():
    from wanzhou_sun import apply
    apply(scene)
width=7680;height=4320;samples=64
assert probe or (width,height,samples)==(7680,4320,64)
scene.render.resolution_x=width;scene.render.resolution_y=height;scene.render.resolution_percentage=100
scene.eevee.taa_render_samples=samples
scene.eevee.shadow_pool_size='1024'
scene.eevee.shadow_ray_count=max(4,scene.eevee.shadow_ray_count)
match_framing(scene,width)
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.render.image_settings.color_depth='16'
scene.render.image_settings.compression=15
scene.render.use_file_extension=True
scene.render.use_overwrite=True
scene.render.use_placeholder=False
print("COMP_OPTS",scene.render.compositor_device)
scene.render.compositor_device='GPU'
print("COMP_OPTS",scene.render.compositor_device,flush=True)
windows=json.loads(scene.get('look5_shadow_windows','[]'))
default=scene.get('look5_shadow_native_default',scene.eevee.shadow_resolution_scale)
markers=sorted([(m.frame,m.camera) for m in scene.timeline_markers if m.camera],key=lambda m:m[0])
timeline=[]
for tick in range(lo,hi+1):
    t=tick/4
    cam=next((cam for at,cam in reversed(markers) if at<=t),markers[0][1] if markers else scene.camera)
    scale=next((value for a,b,value in reversed(windows) if a<=t<b+1),default)
    timeline.append((tick,cam,scale))
# Choose the outgoing camera for the last fractional exposure before a cut.
# The next marker starts exactly on the next integer native frame.
for marker in scene.timeline_markers:
    if marker.camera:marker.camera=None
scene.render.frame_map_old=1;scene.render.frame_map_new=4
scene.frame_step=1
shadow_factor=float(os.environ.get('WANZHOU_SHADOW_FACTOR','1'))
assert .5<=shadow_factor<=1
scene.render.filepath=str(out/'f_#####')
observed={}
def on_frame(s):
    raw=s.frame_current
    native=float(s.frame_current_final)
    expected=timeline[raw-lo]
    if abs(native-raw/4)>1e-4 or s.camera!=expected[1]:
        observed[raw]=None
        return
    observed[raw]=[native,s.camera.name,round(float(s.eevee.shadow_resolution_scale),5)]
bpy.app.handlers.render_pre.append(on_frame)
print('LOOK11_8K_NATIVE',tag,lo,hi,scene_hash,width,height,samples,flush=True)
for (cam,scale),group in groupby(timeline,key=lambda x:(x[1],x[2])):
    batch=list(group)
    a,b=batch[0][0],batch[-1][0]
    scene.camera=cam
    scene.eevee.shadow_resolution_scale=scale*shadow_factor
    scene.frame_end=b;scene.frame_start=a;scene.frame_set(a)
    assert abs(scene.frame_current_final-a/4)<.0001 and scene.camera==cam
    bpy.ops.render.render(animation=True)
bpy.app.handlers.render_pre.remove(on_frame)
assert set(observed)==set(range(lo,hi+1)) and all(observed.values()),observed
for tick in range(lo,hi+1):
    img=out/f'f_{tick:05d}.png'
    with img.open('rb') as f:
        h=f.read(29);f.seek(-12,2);tail=f.read()
    assert h[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>IIBB',h[16:26])==(width,height,16,2) and tail[4:8]==b'IEND',img
receipt=dict(tag=tag,source_sha256=scene_hash,first=lo,last=hi,source_fps=scene.render.fps,scene_samples=samples,
             width=width,height=height,renderer='BLENDER_EEVEE_NEXT',native=observed,shadow_factor=shadow_factor)
(out.parent/'native.json').write_text(json.dumps(receipt))
print('LOOK11_8K_EXPOSURES_OK',len(observed),lo,hi,flush=True)
