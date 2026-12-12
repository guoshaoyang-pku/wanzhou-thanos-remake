import bpy,json,sys
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as proj
base=Path(__file__).resolve().parent
sys.path[:0]=[str(base),'/data/r10render/look3/look6-4k60/config']
import replace,wanzhou_sun,scale_compositor
s=bpy.context.scene
old,new=replace.swap(s)
wanzhou_sun.apply(s)
def see(o):
    vs=[o.matrix_world@Vector(c) for c in o.bound_box]
    co=[proj(s,s.camera,x) for x in vs]
    return [round(g([v[i] for v in co]),4) for i in (0,1) for g in (min,max)]+[round(min(v.z for v in vs),2)]
for i in range(1,49):
    s.frame_set(i)
    assert all(o.hide_render for o in old)
    if i in (1,18,30,48):print('CHECK',i,{k:see(s.objects[k]) for k in ('TITAN.face','TITAN.shell.Chest','TITAN.body')},flush=True)
print('TEXTURES',[(i.name,i.filepath) for i in bpy.data.images if i.filepath and not i.packed_file and not Path(bpy.path.abspath(i.filepath,library=i.library)).exists()],flush=True)
w=1920
s.render.resolution_x=w;s.render.resolution_y=1080;s.render.resolution_percentage=100
s.eevee.taa_render_samples=16;s.eevee.shadow_pool_size='1024';s.eevee.shadow_ray_count=max(4,s.eevee.shadow_ray_count)
scale_compositor.match_framing(s,w)
s.render.compositor_device='GPU'
s.render.image_settings.file_format='PNG';s.render.image_settings.color_depth='8';s.render.image_settings.color_mode='RGB'
for x in sys.argv[sys.argv.index('--')+1:]:
    s.frame_set(int(x));s.render.filepath=str(base/('a2-%s.png'%x))
    bpy.ops.render.render(write_still=True)
print('ALL_TESTED',flush=True)
