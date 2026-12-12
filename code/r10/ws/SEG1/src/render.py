import bpy,sys,json,time
from pathlib import Path
W=Path(__file__).resolve().parents[1];s=bpy.context.scene
assert (s.frame_start,s.frame_end)==(332,486) and s.render.fps==30
assert s.render.engine=='BLENDER_EEVEE_NEXT' and s.eevee.taa_render_samples<=12
assert (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)==(960,540,100)
assert not any(i.source in ('MOVIE','SEQUENCE') for i in bpy.data.images)
assert not s.use_nodes and not s.render.use_sequencer
mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'full'
fs=[347,376,405,427,457,486] if mode=='canary' else range(332,487)
d=W/('canary' if mode=='canary' else 'render');t=time.monotonic()
for f in fs:
 s.frame_set(f);s.render.filepath=str(d/f'f_{f:04d}.png');bpy.ops.render.render(write_still=True)
print('RENDER_COMPLETE',mode,len(list(fs)),time.monotonic()-t,flush=True)

