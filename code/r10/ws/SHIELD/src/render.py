import bpy,sys
from pathlib import Path
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.eevee.taa_render_samples=8
s.render.image_settings.file_format='PNG'
mode=sys.argv[-1]
if mode=='sample':
 for f in [999,1020,1095,1130,1175,1313]:
  s.frame_set(f);s.render.filepath=str(O/'samples'/f'f{f}.png')
  print('SAMPLE',f,s.camera.name,flush=True);bpy.ops.render.render(write_still=True)
else:
 s.frame_start=990;s.frame_end=1383;s.render.filepath=str(O/'frames/f');bpy.ops.render.render(animation=True)
