import bpy
from pathlib import Path
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
ranges=[(990,998),(1185,1221),(1236,1261),(1267,1269),(1290,1383)]
frames=sorted({f for a,b in ranges for f in range(a,b+1)})
for f in frames:
 s.frame_set(f);s.render.filepath=str(O/'frames'/f'f{f:04d}.png')
 bpy.ops.render.render(write_still=True)
print('RERENDER_OK',len(frames),flush=True)
