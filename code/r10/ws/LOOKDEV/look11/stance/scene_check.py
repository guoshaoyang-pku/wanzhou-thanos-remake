import bpy,sys,json
from pathlib import Path
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view
root=Path('/data/r10render/look3/look10-4k60/passes/SEG5-5210-5369-74b1613dc94f15fc/config')
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(root/'assets'),str(root/'inherited/SEG5-5072-5369-1d0b74f718ad952d/assets'),str('/data/r10render/look3/look6-4k60/config')]
import lock,press,wanzhou_sun
s=bpy.context.scene
wanzhou_sun.apply(s);lock.apply(s)
L=s.objects['SB_LINDVERNE'];A=s.objects['林德薇恩_arm'];ring=s.objects['SEG5 spinning ring / sword-local']
bs=A.pose.bones
def info(t):
 s.frame_set(int(t),subframe=t%1)
 def r(p):return [round(v,4) for v in p]
 def pos(n):return A.matrix_world@bs[n].head
 names=['頭','右手首','右腕','右足','左足','右足首','左足首','右足ＩＫ','左足ＩＫ']
 points={n:r(pos(n)) for n in names}
 print('POSE',t,s.camera.name,'root',r(L.location),r(L.rotation_quaternion),'cam',r(s.camera.location),'lens',s.camera.data.lens,'hub',r(ring.matrix_world.translation),'axis',r(ring.matrix_world.to_quaternion()@V((1,0,0))),'bones',points,'uv',{n:r(world_to_camera_view(s,s.camera,pos(n)))[:2] for n in ['頭','右手首','右足首','左足首']},flush=True)
mode=sys.argv[sys.argv.index('--')+1:][0]
if mode=='survey':
 for t in (2585,2592,2598,2602,2604,2604.5):info(t)
press.apply(s)
if mode=='survey':
 for t in (2605,2606,2614,2624,2640,2664,2684): info(t)
 ob=s.objects['林德薇恩_mesh']
 print('MATS',[(i,m.name) for i,m in enumerate(ob.data.materials)],flush=True)
 print('RING',ring.parent.name,ring.rotation_mode,ring.parent_type,ring.location[:],flush=True)
elif mode=='bake':
 sys.path.insert(0,'/data/r10render/look3/look6-4k60/overrides/shot-repair-v1/config')
 import cut_guard
 cut_guard.apply(s,2684)
 import solve_stance
 solve_stance.solve(s,here)
elif mode in ('render','baseline','audit'):
 if mode!='baseline':
  import stance
  stance.apply(s)
  if (here/'hotsteel.py').exists():
   import hotsteel
   hotsteel.apply(s)
  sys.path.insert(0,'/data/r10render/look3/look6-4k60/overrides/shot-repair-v1/config')
  import cut_guard
  cut_guard.apply(s,2684)
 if mode=='audit':
  import solve_stance
  solve_stance.audit(s,here)
 else:
  from scale_compositor import match_framing
  match_framing(s,960);s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100
  s.eevee.shadow_pool_size='1024';s.eevee.taa_render_samples=8
  s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
  for tick in map(int,sys.argv[sys.argv.index('--')+2:]):
   s.frame_set(tick//2,subframe=(tick%2)*.5)
   s.render.filepath=str(here/f'{mode}-{tick}.png');bpy.ops.render.render(write_still=True)
print('STANCE_CHECK_OK',mode,flush=True)
