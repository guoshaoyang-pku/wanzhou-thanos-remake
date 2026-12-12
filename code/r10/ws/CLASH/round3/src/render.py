import bpy
from pathlib import Path
W=Path.cwd();s=bpy.context.scene
assert (s.frame_start,s.frame_end,s.render.fps,s.render.fps_base)==(487,729,30,1)
assert (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)==(960,540,100)
assert s.render.engine=='BLENDER_EEVEE_NEXT' and s.eevee.taa_render_samples<=16
assert not any(x.source in ('MOVIE','SEQUENCE') for x in bpy.data.images)
assert not any(n.type in ('IMAGE','MOVIECLIP') for n in s.node_tree.nodes)
s.render.filepath=str(W/'render/f_')
print('NATIVE',s.frame_start,s.frame_end,s.render.resolution_x,s.render.resolution_y,s.eevee.taa_render_samples,flush=True)
bpy.ops.render.render(animation=True)
