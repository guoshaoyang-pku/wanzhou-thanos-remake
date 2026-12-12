import bpy
from pathlib import Path
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.eevee.taa_render_samples=8
for f in [1006,1052,1095,1108,1135,1160,1203,1232,1249,1360]:
 s.frame_set(f);s.render.filepath=str(O/'samples'/f'f{f:04d}.png');bpy.ops.render.render(write_still=True)
 print('SAMPLE',f,s.camera.name,flush=True)
