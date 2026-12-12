import bpy,sys
from pathlib import Path
shot,w=sys.argv[sys.argv.index('--')+1:];w=Path(w);s=bpy.context.scene
for f in ([1,61,106] if shot=='A1' else [20,50,103]):
 s.frame_set(f);s.render.filepath=str(w/'samples'/f'f{f-1 if shot=="A1" else f+228:04}.png');bpy.ops.render.render(write_still=True)
