from pathlib import Path
import bpy, sys, hashlib, json, math
from mathutils import Matrix, Vector as V, Quaternion as Q
from bpy_extras.object_utils import world_to_camera_view as uv
folder=Path(__file__).resolve().parent
cfg=Path('/data/r10render/look3/look6-4k60/config')
sys.path.insert(0,str(cfg));sys.path.insert(0,str(folder))
from scale_compositor import match_framing
import wanzhou_sun
s=bpy.context.scene; B=bpy.data.objects
tag,slug,*timing=sys.argv[sys.argv.index('--')+1:]
assert hashlib.file_digest(open(bpy.data.filepath,'rb'),'sha256').hexdigest()==json.loads((cfg/'recipe.json').read_text())['scenes'][tag]['sha256']
wanzhou_sun.apply(s)
def say(*x): print("DATA",*x,flush=True)
def r(x):return tuple(round(k,3) for k in x)
def bb(v):
 a=list(v);return tuple((round(min(x[i] for x in a),3),round(max(x[i] for x in a),3)) for i in range(3))

import clash,fall,drive
clash.apply(s);fall.apply(s)

import plant,ignite
if slug.startswith(('survey','auditbake')):
 ignite.apply(s)
 if slug.startswith('survey'):plant.survey(s,timing)
 else:plant.solve(s,folder,slug)
else:
 plant.apply(s)
 if slug.startswith('audit'):
  plant.audit(s,folder,slug,timing)
 else:
  match_framing(s,960)
  s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100
  s.eevee.shadow_pool_size='1024';s.eevee.taa_render_samples=8
  s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
  for frame in timing:
   s.frame_set(int(float(frame)),subframe=float(frame)%1)
   s.render.filepath=str(folder/(slug+'-'+frame+'.png'))
   bpy.ops.render.render(write_still=True)
   say('PROOF',frame,s.camera.name)
print('END_OK',flush=True)
