"""Apply the archived Look8 native light and beard edit before capture or compositing."""
import bpy, sys, json, runpy
from pathlib import Path
base=Path('/data/r10render/look3')
sys.path[:0]=[str(base/'look6-4k60/config'),str(base/'look8-4k60/passes/SEG6-6060-6179-5e88ee06b304c483/config/assets')]
from wanzhou_sun import apply as relight
from beard_lips import apply as trim_beard
scene=bpy.context.scene
relight(scene)
trim_beard(scene)
scene.frame_set(3060)
assert scene.camera.name=='S2 3030 father MCU', scene.camera.name
default=scene.get('look5_shadow_native_default',scene.eevee.shadow_resolution_scale)
windows=json.loads(scene.get('look5_shadow_windows','[]'))
scene.eevee.shadow_resolution_scale=next((v for a,b,v in reversed(windows) if a<=3060<b+1),default)
args=sys.argv[sys.argv.index('--')+1:]
target=args.pop(0)
sys.argv=['blender','--']+args
print('BEARD_SOURCE',bpy.data.filepath,scene.camera.name,scene.eevee.shadow_resolution_scale,flush=True)
code=Path(__file__).parent if target in ('render_passes.py','finish_beard.py') else Path('/data/r10render/look4/dlss-experiment/code')
runpy.run_path(str(code/target),run_name='__main__')
