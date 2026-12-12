import bpy,math,json
from pathlib import Path
from mathutils import Vector as V,Quaternion as Q
from bpy_extras.object_utils import world_to_camera_view
W=Path(__file__).resolve().parents[1];s=bpy.context.scene;O=bpy.data.objects
def U():bpy.context.view_layer.update()
def at(f):s.frame_set(f);U()
def cv(f,keys):
 for (a,x),(b,y) in zip(keys,keys[1:]):
  if f<=b:
   u=max(0,min(1,(f-a)/(b-a)));u=u*u*(3-2*u);return tuple(i+(j-i)*u for i,j in zip(x,y))
 return keys[-1][1]
def pts(o,step=10):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());return [e.matrix_world@v.co for v in list(e.data.vertices)[::step]]
def box(c,ps):
 uv=[world_to_camera_view(s,c,p) for p in ps];uv=[p for p in uv if p.z>.02]
 if not uv:return [0,0,0,0]
 return [min(p.x for p in uv),1-max(p.y for p in uv),max(p.x for p in uv),1-min(p.y for p in uv)]
def shift(c,p,dx,dy):
 q=c.rotation_euler.to_quaternion();z=max(.4,(p-c.location).dot(q@V((0,0,-1))))
 k=z*36/c.data.lens;c.location+=q@V((-dx*k,dy*k*9/16,0));U()
def aim(c,p):c.rotation_euler=(p-c.location).to_track_quat('-Z','Y').to_euler()
over={o.override_library.reference.name:o for o in s.objects if o.override_library}
r=over['TITAN_ROOT'];root_d=O['SB_DRACAENE'];root_l=O['SB_LINDVERNE'];md=O['德蕾琪娜_mesh'];ml=O['林德薇恩_mesh'];ce=O['S1C tilt / orbit / whip']
# Reframe early blade/whole silhouette, not just body. Retain same orientation and hard cuts.
for f in range(332,405):
 at(f);c=s.camera;p=r.matrix_world.translation+V((0,0,1.6))
 if f<363:
  fac,dx,dy=cv(f,[(332,(.72,.24,.03)),(342,(.64,.19,-.04)),(347,(.60,.157,-.07)),(352,(.70,.10,-.04)),(357,(.92,.035,0)),(362,(1,0,0))])
 else:
  fac,dx,dy=cv(f,[(363,(.88,.03,0)),(376,(.84,.078,0)),(387,(.90,.035,0)),(404,(.90,.025,0))])
 c.data.lens*=fac;shift(c,p,dx,dy)
 c.keyframe_insert('location',frame=f);c.data.keyframe_insert('lens',frame=f)
# At the speaking beat, orbit toward the actual pair alignment to place the
# listener deeper behind the speaker, rather than widening both silhouettes.
for f in range(405,487):
 at(f);c=ce;A=root_d.matrix_world.translation.copy();B=root_l.matrix_world.translation.copy()
 if 413<=f<=445:
  w=cv(f,[(413,(0,)),(420,(.70,)),(427,(1.,)),(437,(.80,)),(445,(0.,))])[0]
  # view toward the listener behind speaker; retain 8 degree offset so the
  # listener can read over the shoulder. This is a continuous camera arc.
  v=B-A;v.z=0;v.normalize();v=Q((0,0,1),math.radians(-10))@v
  d=(c.location-A);d.z=0;d0=d.length
  goal=A-v*d0;goal.z=c.location.z
  c.location=c.location.lerp(goal,w)
  ps=pts(md);z=sum(p.z for p in ps)/len(ps);aim(c,A+V((0,0,z+.12)))
  c.data.lens*=1-.05*w;U()
  # fit speaker's left/right/top bounds on actual mesh. Source total mask
  # may include the listener, so fit speaker width conservatively.
  b=box(c,ps);tu=.47;tv=.04
  if f<420:tv=.02
  c.data.lens=max(45,min(85,c.data.lens*.42/max(.10,b[2]-b[0])));U()
  b=box(c,ps);shift(c,A+V((0,0,z)),tu-(b[0]+b[2])/2,tv-b[1])
 elif f>=479:
  # Reintroduce a sliver of the middle actor in the outgoing edge.
  ps=pts(ml);b=box(c,ps)
  tu,tv=cv(f,[(479,(.66,-.06)),(482,(.78,0)),(485,(1.005,.33)),(486,(1.035,.46))])
  shift(c,B+V((0,0,1)),tu-(b[0]+b[2])/2,tv-b[1])
 elif f<=409:
  c.data.lens*=.95
 # Keep camera optical focus at the actual subject distance.
 c.data.dof.focus_distance=max(.4,(c.location-(A if f<447 else B)-V((0,0,1.1))).length)
 for k in ('location','rotation_euler'):c.keyframe_insert(k,frame=f)
 c.data.keyframe_insert('lens',frame=f);c.data.dof.keyframe_insert('focus_distance',frame=f)
# Source pose curves remain unchanged; all added camera keys are linear.
for c in [O['S1A high approach'],O['S1B low tracking'],ce]:
 for x in (c,c.data):
  if x.animation_data and x.animation_data.action:
   for fc in x.animation_data.action.fcurves:
    for k in fc.keyframe_points:k.interpolation='LINEAR'
at(332);bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(W/'SEG1-R10-r2.blend'))
print('R2 CAMERA DONE',flush=True)

