"""Persist a film shot's verified 4K EEVEE shadow budget in a native scene copy."""
import os
from pathlib import Path
import bpy

scene=bpy.context.scene
resolution=float(os.environ['WANZHOU_SHADOW_SCALE'])
assert 0.5<=resolution<=1 and scene.render.engine=='BLENDER_EEVEE_NEXT'
scene.eevee.shadow_pool_size='1024'
lo,hi=map(int,os.environ['WANZHOU_SHADOW_WINDOW'].split('-'))
assert scene.frame_start<=lo<=hi<=scene.frame_end
original=scene.eevee.shadow_resolution_scale
import json
windows=json.loads(scene.get('look5_shadow_windows','[]'))
base=float(scene.get('look5_shadow_native_default',original))
windows.append([lo,hi,resolution])
scene['look5_shadow_windows']=json.dumps(windows)
scene['look5_shadow_native_default']=base
scene.eevee.shadow_resolution_scale=resolution
dest=Path(os.environ['WANZHOU_REVIEW_SCENE'])
dest.parent.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),relative_remap=True,compress=True)
print('SHADOW_SCENE',dest,scene.eevee.shadow_resolution_scale,flush=True)
