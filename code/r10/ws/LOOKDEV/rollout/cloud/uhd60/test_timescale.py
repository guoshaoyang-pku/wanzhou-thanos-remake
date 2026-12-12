import bpy,os,sys,shutil
from pathlib import Path
cfg=Path(__file__).resolve().parent
sys.path.insert(0,str(cfg))
from scale_compositor import match_framing
s=bpy.context.scene
out=Path(os.environ['CHECK_DIR']);out.mkdir(exist_ok=True)
s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100
s.eevee.taa_render_samples=8;s.eevee.shadow_ray_count=max(s.eevee.shadow_ray_count,4);s.eevee.shadow_pool_size='1024'
match_framing(s,960)
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='16';s.render.image_settings.compression=15
s.frame_set(37,subframe=.5)
pos=s.camera.matrix_world.copy();s.render.frame_map_old=1;s.render.frame_map_new=2
for m in s.timeline_markers:m.frame*=2
s.frame_set(75)
print('RETIMED',s.frame_current_final,'frame37.5 camera matrix error',sum(abs(a-b) for x,y in zip(pos,s.camera.matrix_world) for a,b in zip(x,y)),flush=True)
assert abs(s.frame_current_final-37.5)<.0001
s.frame_start=74;s.frame_end=78;s.frame_step=1
s.render.filepath=str(out/'p_')
bpy.ops.render.render(animation=True)
