import bpy,sys
from pathlib import Path
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.eevee.taa_render_samples=8
frames=[1384,1401,1428,1437,1451,1464,1475,1529,1536,1558,1574,1586,1610,1647,1698,1752,1783,1833,1851,1878]
# Brief requests 3-6 first samples; render 6 primary frames; extra audit only after checking.
if '--six' in sys.argv:frames=[1384,1428,1464,1536,1698,1878]
for f in frames:
 s.frame_set(f);s.render.filepath=str(O/'samples'/f'f{f:04d}.png');bpy.ops.render.render(write_still=True)
 print('SAMPLE',f,s.camera.name,flush=True)
