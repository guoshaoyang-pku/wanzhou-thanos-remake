import bpy,sys
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
O=Path(__file__).resolve().parents[1];s=bpy.context.scene;r=bpy.data.objects['TITAN_RIG'];S=bpy.data.objects['SB_DRACAENE_PROP'];h=bpy.data.objects['德蕾琪娜_arm']
s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.eevee.taa_render_samples=8
for f in [1006,1052,1095,1108,1135,1360]:
 s.frame_set(f);bpy.context.view_layer.update()
 s.render.filepath=str(O/'samples'/f'pre_{f}.png');bpy.ops.render.render(write_still=True)
 print('SAMPLE',f,s.camera.name,flush=True)
