import bpy,sys
from pathlib import Path
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.eevee.taa_render_samples=8
for f in [1014,1052,1108,1175,1266,1313]:
 s.frame_set(f);s.render.filepath=str(O/'samples'/f'pose_{f}.png')
 bpy.ops.render.render(write_still=True)
 print('sample',f,s.camera.name,flush=True)
