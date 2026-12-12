import bpy
from pathlib import Path
s=bpy.context.scene; W=Path.cwd()
assert s.frame_start==730 and s.frame_end==989 and s.render.fps==30
assert s.render.engine=='BLENDER_EEVEE_NEXT' and s.eevee.taa_render_samples<=12
assert (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)==(960,540,100)
assert not any(i.source in ('MOVIE','SEQUENCE') for i in bpy.data.images)
s.render.filepath=str(W/'render/f_');bpy.ops.render.render(animation=True)
