import bpy
from pathlib import Path
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
for f in [1013,1014]+list(range(1116,1154)):
 s.frame_set(f);s.render.filepath=str(O/'frames'/f'f{f:04d}.png');bpy.ops.render.render(write_still=True)
print('RERENDER40_OK',flush=True)
