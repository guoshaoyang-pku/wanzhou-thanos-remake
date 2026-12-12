"""Post-blocking local correction. Preserve linked assets and exact camera marker frames.
Evaluate original poses before changing any F-curves, then key root height and camera corrections."""
import bpy,math,json
import numpy as np
from pathlib import Path
from mathutils import Vector as V, Quaternion as Q, Matrix as M
from mathutils.bvhtree import BVHTree
W=Path(__file__).resolve().parents[1];S=bpy.context.scene;O=bpy.data.objects
T=O['TITAN_ROOT'];ta=O['TITAN_RIG'];tw=O['TITAN_SWORD_GRIP'];D=O['SB_DRACAENE'];L=O['SB_LINDVERNE']
body=[o for o in T.children_recursive if o.type=='MESH' and o.name.startswith('TITAN.') and 'helmet' not in o.name]
blade=[o for o in tw.children_recursive if o.type=='MESH' and ('Sable' in o.name or 'Cobertor' in o.name)]
dp=O['SB_DRACAENE_PROP']
dm=O['德蕾琪娜_mesh']
dws=[o for o in dp.children_recursive if o.type=='MESH' and '武器_mesh' in o.name]
def U():bpy.context.view_layer.update()
def point(b):return ta.matrix_world@b.head
hand=next(b for b in ta.pose.bones if b.name=='hand_r' or b.name.startswith('hand_r_'))
head=next(b for b in ta.pose.bones if b.name=='head' or b.name.startswith('head_'))
def geom(obs):
 dg=bpy.context.evaluated_depsgraph_get();vs=[];ts=[];off=0
 for o in obs:
  if o.hide_render:continue
  ev=o.evaluated_get(dg);m=ev.data;m.calc_loop_triangles()
  v=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',v);v=v.reshape(-1,3)
  a=np.array(ev.matrix_world);v=v@a[:3,:3].T+a[:3,3]
  t=np.empty(len(m.loop_triangles)*3,np.int32);m.loop_triangles.foreach_get('vertices',t)
  vs.append(v);ts.append(t.reshape(-1,3)+off);off+=len(v)
 if not vs:return None
 return np.concatenate(vs),np.concatenate(ts)
def bvh(g):return BVHTree.FromPolygons(g[0].tolist(),g[1].tolist(),all_triangles=True)
def key(o,f,attrs):
 for a in attrs:o.keyframe_insert(a,frame=f)
def aim(c,loc,tgt):
 c.location=loc;c.rotation_quaternion=(V(tgt)-V(loc)).to_track_quat('-Z','Y')
def sm(x):x=max(0,min(x,1));return x*x*(3-2*x)
# Sample every rendered frame, no sequential interpolation contamination.
states=[]
for f in range(1883,2492):
 S.frame_set(f);U()
 if T.hide_render:continue
 g=geom(body)
 if g is None:continue
 z=float(g[0][:,2].min())
 w=geom(blade)
 states.append((f,T.location.copy(),z,float(w[0][:,2].min()) if w else None))
print('GROUND_ORIGINAL',len(states),flush=True)
for f,loc,z,wz in states:
 S.frame_set(f);U()
 if 2403<=f<=2447:
  # Preserve loft if above the floor, correct only penetration while tumbling.
  dz=max(0,.025-z)
 elif 2448<=f<=2491:
  dz=.025-z
 elif 2330<=f<=2402:
  # Standing feet and slow recoil, then intentional launch.
  dz=(.018-z)*(1-sm((f-2395)/4))
 else:dz=.018-z
 if 2460<=f<=2491:
  loc.x+=1.35;loc.y-=.68
 T.location=loc+V((0,0,dz));key(T,f,['location'])
U()
print('GROUND_KEYS',len(states),flush=True)
# Hold sword grip but flatten the lying sword to ground-compatible axis, select wrist orientation
# from a fixed horizontal blade direction. The Child-Of binding is never disabled.
# Only change wrist rotation on the floor, not sword object world position.
for f in range(2403,2492):
 S.frame_set(f);U()
 K=(ta.matrix_world@hand.matrix).inverted()@tw.matrix_world
 old=tw.matrix_world.to_quaternion()
 ang=math.atan2((old@V((0,1,0))).y,(old@V((0,1,0))).x)
 axis=V((math.cos(ang),math.sin(ang),0))
 normal=V((0,0,1));zz=normal.cross(axis).normalized()
 q=M((normal,axis,zz)).transposed().to_quaternion()
 # Fade in during final part of the tumble.
 fac=sm((f-2421)/14) if f<2448 else 1
 target=old.slerp(q,fac)
 target_hand=(target@K.to_quaternion().inverted())
 oldm=hand.matrix.copy()
 w=M.Translation(point(hand))@target_hand.to_matrix().to_4x4()@M.Diagonal((*ta.matrix_world.to_scale(),1))
 hand.matrix=ta.matrix_world.inverted()@w
 key(hand,f,['rotation_quaternion','location','scale']);U()
 # Camera reframe using corrected actual torso and head location.
 g=geom(body);center=V((g[0].min(0)+g[0].max(0))/2);cam=S.camera
 if f<2448:
  u=sm((f-2403)/44)
  aim(cam,center+V((.2,-(7.0-2.1*u),.45+1.1*u)),center)
 elif f<2460:
  h=point(head);aim(cam,h+V((.65,-2.15,.37)),h+V((.38,0,-.09)));cam.data.lens=47;cam.data.keyframe_insert('lens',frame=f)
 else:
  # Lindverne stays left, the raised prone titan fills right foreground.
  aim(cam,V((.95,-3.55,.63)),V((.9,0,1.03)));cam.data.lens=33;cam.data.keyframe_insert('lens',frame=f)
 key(cam,f,['location','rotation_quaternion'])
# Add measured shield approach correction to preserve real wrist attachment.
# Solve translation along travel axis only, by evaluated shield mesh vertices to opponent BVH.
# Limit to intended contact, with no cross-shot movement.
cor=[]
for f in range(2332,2395):
 S.frame_set(f);U();g=geom(body);h=geom(dws)
 if g is None or h is None:continue
 tb=bvh(g);v,tri=h
 # Closest front-facing shield surface vertices; use exact nearest point on Titan,
 # then search signed displacement. Exclude rim/straps behind shield contact plane.
 xx=v[:,0];ids=np.flatnonzero(xx>np.quantile(xx,.80))
 if len(ids)>150:ids=ids[::max(1,len(ids)//150)]
 choices=[]
 for dx in np.linspace(-.40,.45,35):
  vv=v.copy();vv[:,0]+=dx
  t=BVHTree.FromPolygons(vv.tolist(),tri.tolist(),all_triangles=True)
  hit=len(t.overlap(tb))
  if hit:continue
  dist=min(tb.find_nearest(V(vv[i]))[3] for i in ids)
  # Prefer actual <=5cm gap, and small translation for coherent action.
  cost=abs(dist-.018)+.07*abs(dx)
  choices.append((cost,dx,dist))
 if not choices:
  cor.append({'f':f,'result':'no collision-free shield candidate'});continue
 _,dx,dist=min(choices)
 # Stop body penetration separately: if candidate intersects body, try sorted alternatives.
 hg=geom([dm]);selected=None
 for _,cx,cd in sorted(choices):
  if hg:
   vv=hg[0].copy();vv[:,0]+=cx
   if len(BVHTree.FromPolygons(vv.tolist(),hg[1].tolist(),all_triangles=True).overlap(tb)):continue
  selected=(cx,cd);break
 if selected is None:
  cor.append({'f':f,'result':'no shield+body collision-free candidate'});continue
 dx,dist=selected
 # Cache corrected per-frame location, only key after all evaluations.
 cor.append({'f':f,'dx':float(dx),'d_front_sample_m':float(dist),'location':list(D.location+V((float(dx),0,0)))})
print('SHIELD_SOLVE',len(cor),sum('dx' in r for r in cor),flush=True)
for r in cor:
 if 'location' not in r:continue
 S.frame_set(r['f']);D.location=V(r['location']);key(D,r['f'],['location'])
# No references to source image data.
assert not any(i.source in ('MOVIE','SEQUENCE') for i in bpy.data.images)
try:S.eevee.shadow_ray_count=max(S.eevee.shadow_ray_count,4)
except AttributeError:pass
for o in [T,D,ta]:
 if o.animation_data and o.animation_data.action:
  try:
   for fc in o.animation_data.action.fcurves:
    for k in fc.keyframe_points:
     if fc.data_path in ['location','rotation_quaternion'] or fc.data_path.endswith('rotation_quaternion'):
      k.interpolation='LINEAR'
  except Exception:pass
S.frame_set(1883);U();bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(W/'SEG4-r3.blend'))
(W/'ground_fix.json').write_text(json.dumps({'titan_ground_frames':len(states),'shield_search':cor},indent=1))
