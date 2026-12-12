"""R2 final local refinements: post-release shield separation, contact clearance, corrected cameras.
Input pose/camera scene; use actual evaluated mesh to resolve integer-frame collisions."""
import bpy,math,json
from pathlib import Path
from mathutils import Vector,Quaternion,Matrix
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parents[1];s=bpy.context.scene;V=Vector;Z=V((0,0,1))
H=bpy.data.objects['SB_DRACAENE'];r=bpy.data.objects['德蕾琪娜_arm'];hero=bpy.data.objects['德蕾琪娜_mesh']
S=bpy.data.objects['SB_DRACAENE_PROP'];shield=bpy.data.objects['武器_mesh'];sword=bpy.data.objects['TITAN_REPLACE_blade'];other=bpy.data.objects['TITAN_REPLACE_opposite_blade']
T={o.name.removeprefix('TITAN_REPLACE_'):o for o in s.objects if o.name.startswith('TITAN_REPLACE_') and o.type=='MESH' and o.parent is None and o!=sword}
fx=bpy.data.objects['blade-shield contact point'];sparks=[o for o in s.objects if o.name.startswith('contact spark ')]
def up():bpy.context.view_layer.update()
def bvh(o):
 dg=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(dg);m=e.to_mesh();vs=[e.matrix_world@v.co for v in m.vertices]
 m.calc_loop_triangles();ts=[tuple(t.vertices) for t in m.loop_triangles];e.to_mesh_clear()
 return BVHTree.FromPolygons(vs,ts,all_triangles=True,epsilon=0),vs
def n(a,b):return len(a.overlap(b))
def key(o,f,props=('location','rotation_quaternion','scale')):
 for p in props:o.keyframe_insert(p,frame=f)
def seg(o,a,b,rad):
 a,b=V(a),V(b);o.location=(a+b)*.5;o.rotation_quaternion=(b-a).to_track_quat('Z','Y');o.scale=(rad,rad,(b-a).length/2+rad*.30)
def smooth(t):t=max(0,min(1,t));return t*t*(3-2*t)
def ss(a,b,f):return smooth((f-a)/(b-a))
def wp(b):return r.matrix_world@r.pose.bones[b].head
D=json.loads((O/'geometry-pre-fix.json').read_text())['frames']
# Preserve pose and move actor as one rigid unit on three bad ground-contact frames.
for f in [1016,1264,1270]:
 s.frame_set(f);up();dz=max(0,.004-D[str(f)]['hero_min_z'])
 H.location.z+=dz;key(H,f,('location',))
 if f==1016:
  S.location.z+=dz;key(S,f,('location',))
  # same offset for sword and hands; maintain grip and event support pose.
  sword.location.z+=dz;key(sword,f,('location',))
  for name in ['handL','handR','upperL','upperR','lowerL','lowerR']:
   T[name].location.z+=dz*.75;key(T[name],f,('location',))
  fx.location.z+=dz;key(fx,f,('location',))
# Slide released shield away from actor, keeping its screen occlusion by optical depth rather than intersections.
req={};base={}
for f in range(1264,1384):
 s.frame_set(f);up();base[f]=S.location.copy()
 hb,_=bvh(hero);sb,_=bvh(shield)
 if not n(hb,sb):req[f]=0.;continue
 for d in [i*.015 for i in range(1,61)]:
  S.location=base[f]+V((-.20,.98,0))*d;key(S,f,('location',));s.frame_set(f);up()
  sb,_=bvh(shield)
  if not n(hb,sb):break
 req[f]=d
# Uniform terminal offset avoids jitter in B13; use slow interpolation across 1264..1272.
terminal=max(req[f] for f in range(1271,1384))
for f in range(1264,1384):
 s.frame_set(f);d=max(req[f],terminal*ss(1264,1272,f))
 S.location=base[f]+V((-.20,.98,0))*d;key(S,f,('location',));s.frame_set(f);up()
print('RELEASE_SHIFT_MAX',max(req.values()),'terminal',terminal,flush=True)
# Contact support plane float error: use a 20 micrometre separation ONLY where triangle crossing was reported.
# Not a gap visible at this scale; audit records surface distance.
for f in range(990,1384):
 if D[str(f)]['shield_blade_pairs']<=0:continue
 s.frame_set(f);up();out=S.rotation_quaternion@V((0,-1,0))
 sword.location+=out*.00005;key(sword,f,('location',));s.frame_set(f);up()
# Resolve proxy/sword crossings. Use actual evaluated body and blade geometry; preserve exact tip on held impacts.
def parts():
 bb,_=bvh(sword);ob,_=bvh(other);hb,_=bvh(hero);sb,_=bvh(shield)
 c={k:n(bvh(o)[0],bb)+n(bvh(o)[0],ob) for k,o in T.items()}
 return sum(c.values())+n(hb,bb)+n(hb,ob)+n(sb,bb)+n(sb,ob),{k:v for k,v in c.items() if v}
fixed=[];remaining=[]
for f in range(990,1384):
 if D[str(f)]['titan_blade_pairs']<=0 and f!=1016:continue
 s.frame_set(f);up()
 orig={o.name:(o.location.copy(),o.rotation_quaternion.copy(),o.scale.copy()) for o in [sword,*T.values()]}
 def reset():
  for o in [sword,*T.values()]:
   o.location,o.rotation_quaternion,o.scale=orig[o.name]
 def candidate(off,angle=0,elb=.0):
  reset()
  sword.location+=V((0,-off,0))
  if angle:sword.rotation_quaternion=Quaternion(S.rotation_quaternion@V((0,-1,0)),math.radians(angle))@sword.rotation_quaternion
  d=sword.rotation_quaternion@Z
  for j,side in enumerate(['L','R']):
   sign=1 if j==0 else -1
   sh=T['shoulder'+side].location;hand=sword.location+d*(sword.scale.z*(1.33+j*.15))
   elbow=sh.lerp(hand,.43)+V((sign*(.25+elb),.28+elb,-.13))
   T['hand'+side].location=hand
   seg(T['upper'+side],sh,elbow,.192);seg(T['lower'+side],elbow,hand+(elbow-hand).normalized()*.10,.1216)
  for o in [sword]+[T[p+side] for side in ['L','R'] for p in ['hand','upper','lower']]:key(o,f)
  s.frame_set(f);up();return parts()
 # Primary approach adjust elbow arc, then shift sword/arms. During impact preserve contact tip (no translation).
 contact=f==1232
 options=[(0,0,e) for e in [.06,.12,.18,.24,.34]]
 if contact:options += [(0,a,e) for a in [-10,10,-20,20,-35,35,-50,50] for e in [.12,.24]]
 else:options += [(x,0,e) for x in [.05,.10,.16,.24,.35,.50,.65] for e in [.06,.18]]
 best=(10**9,None,{})
 for o in options:
  c,detail=candidate(*o)
  if c<best[0]:best=(c,o,detail)
  if c==0:break
 candidate(*best[1])
 if best[0]:remaining.append([f,best[0],best[2]])
 else:fixed.append([f,best[1]])
 if f in [1013,1128,1232,1310,1344]:print('PROXY_FIX',f,best,flush=True)
# Reframe camera using sampled artist choices; preserve per-frame relative motion from fitted trajectory.
choices={
 2:(1014,(-.80,-2.20,.65),(-.10,.20,1.40),35),
 3:(1052,(-.80,-2.35,.48),(-.40,.23,.95),41),
 9:(1203,(.92,-.28,.36),(.20,1.48,1.89),32),
 13:(1313,(-1.40,1.32,1.55),(-.94,-.42,.52),62)
}
cuts=[990,999,1013,1015,1089,1101,1116,1154,1166,1185,1222,1236,1262,1290,1336,1384]
for i,(kf,loc,look,lens) in choices.items():
 c=bpy.data.objects[f'B{i:02d}'];old={}
 for f in range(cuts[i],cuts[i+1]):
  s.frame_set(f);up();old[f]=(c.location.copy(),c.rotation_quaternion.copy(),c.data.lens)
 l0,q0,z0=old[kf];q=(V(look)-V(loc)).to_track_quat('-Z','Y')
 for f in range(cuts[i],cuts[i+1]):
  s.frame_set(f);l1,q1,z1=old[f]
  c.location=V(loc)+q@(q0.inverted()@(l1-l0));c.rotation_quaternion=q@(q0.inverted()@q1);c.data.lens=lens*z1/z0
  key(c,f,('location','rotation_quaternion'));c.data.keyframe_insert('lens',frame=f)
# Head gaze turn toward B3 camera (brace looks slightly downward), independent from arms.
# Change rotation only; maintain head's position and no deformation of grip chain.
for f in range(1015,1101):
 s.frame_set(f);up();p=r.pose.bones['頭'];head=wp('頭')
 face=r.matrix_world.to_3x3()@p.matrix.to_3x3()@p.bone.matrix_local.to_3x3().inverted()@V((0,-1,0))
 want=s.camera.location-head;face.z=0;want.z=0
 if face.length>.001 and want.length>.001:
  face.normalize();want.normalize()
  yaw=math.atan2(face.cross(want).z,face.dot(want))
  yaw=max(-math.radians(55),min(math.radians(55),yaw))
  # smooth turn into position at first B3 frames; brace, then glance at shield.
  if f<1020:yaw*=ss(1015,1020,f)
  if f>=1095:yaw*=1-ss(1095,1101,f)
  m=p.matrix.copy();rr=r.matrix_world.to_3x3().inverted()@Quaternion(Z,yaw).to_matrix()@r.matrix_world.to_3x3()
  m2=(rr@m.to_3x3()).to_4x4();m2.translation=m.translation;p.matrix=m2
  p.keyframe_insert('rotation_quaternion',frame=f)
# Save final; re-read at integer frames.
s.frame_set(1052);s.render.filepath=str(O/'frames/f');bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(O/'SHIELD-r2.blend'))
(O/'fix_receipt.json').write_text(json.dumps({'release_shift_terminal_m':terminal,'proxy_fixed':fixed,'proxy_remaining':remaining,'camera_choices':choices},indent=2))
print('FINAL_FIX',len(fixed),len(remaining),flush=True)
for f in [1014,1052,1095,1175,1203,1313]:
 s.frame_set(f);s.render.filepath=str(O/'samples'/f'final_{f}.png');bpy.ops.render.render(write_still=True)
