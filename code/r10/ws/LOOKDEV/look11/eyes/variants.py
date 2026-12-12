import bpy,sys,json,math
from pathlib import Path
p=Path(__file__).parent
s=bpy.context.scene;sys.path.insert(0,'/data/r10render/look3/look6-4k60/config')
import wanzhou_sun,scale_compositor
wanzhou_sun.apply(s)
cam=s.objects['S1 2492 determined face']
for m in s.timeline_markers:
 if m.camera:m.camera=None
s.camera=cam;s.frame_set(2522)
size=3840;s.render.resolution_x=size;s.render.resolution_y=2160;s.render.resolution_percentage=100
s.eevee.taa_render_samples=64;s.eevee.shadow_pool_size='1024';s.eevee.shadow_ray_count=max(4,s.eevee.shadow_ray_count);s.eevee.shadow_resolution_scale=1.
scale_compositor.match_framing(s,3840)
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
s.render.use_file_extension=True;s.render.image_settings.compression=15
x,y,w,h=1976,692,352,344
s.render.use_border=True;s.render.use_crop_to_border=True
s.render.border_min_x=x/3840;s.render.border_max_x=(x+w)/3840
s.render.border_min_y=1-(y+h)/2160;s.render.border_max_y=1-y/2160
# A full-frame compositor pass preserves the eye's original screen-space shading.
s.render.use_border=False;s.render.use_crop_to_border=False
names=['目影.001','目光2.001']
nodes=[bpy.data.materials[n].node_tree.nodes['mmd_shader'].inputs['Alpha'] for n in names]
base=[n.default_value for n in nodes]
proof={}
for label,k in [('original',1.0),('soft',.28),('clear',0.)]:
 for n,v in zip(nodes,base): n.default_value=v*k
 s.render.filepath=str(p/('source-'+label+'.png'))
 bpy.ops.render.render(write_still=True)
 proof[label]=dict(zip(names,[n.default_value for n in nodes]))
 print('EYE_SOURCE',label,proof[label],flush=True)
(p/'variants.json').write_text(json.dumps(proof,ensure_ascii=False,indent=1))
