import bpy,sys,hashlib,json,math
from pathlib import Path
from mathutils import Vector as V, Quaternion as Q
from bpy_extras.object_utils import world_to_camera_view as uv
folder=Path(__file__).resolve().parent
tag,slug,*timing=sys.argv[sys.argv.index('--')+1:]
cfg=Path('/data/r10render/look3/look6-4k60/config')
root=Path('/data/r10render/look3/look10-4k60/passes/SEG5-5210-5369-74b1613dc94f15fc/config')
sys.path[:0]=[str(folder),str(root/'assets'),str(root/'inherited/SEG5-5072-5369-1d0b74f718ad952d/assets'),str(cfg)]
import lock,press,wanzhou_sun,opposition,kick
s=bpy.context.scene;B=s.objects
assert hashlib.file_digest(open(bpy.data.filepath,'rb'),'sha256').hexdigest()==json.loads((cfg/'recipe.json').read_text())['scenes'][tag]['sha256']
wanzhou_sun.apply(s);lock.apply(s);press.apply(s)
if slug.startswith(('survey','auditbake')):
 opposition.apply(s)
 if slug.startswith('survey'):kick.probe(s)
 else:kick.solve(s,folder,slug)
else:
 kick.apply(s)
 if slug.startswith('audit'):
  import inspect_mesh
  kick.check(s,folder,slug)
  inspect_mesh.audit(s,int(timing[0]),folder)
 else:
  from scale_compositor import match_framing
  match_framing(s,960)
  s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100
  s.eevee.shadow_pool_size='1024';s.eevee.taa_render_samples=8
  s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
  for t in map(int,timing):
   s.frame_set(t//2,subframe=(t%2)*.5)
   s.render.filepath=str(folder/(slug+'-'+str(t)+'.png'));bpy.ops.render.render(write_still=True)
print('END_OK',flush=True)
