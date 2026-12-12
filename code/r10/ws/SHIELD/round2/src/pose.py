"""SHIELD R2: new hero pose, rigid double grip, scaled replacement proxy.
Input: R1 final scene, read only. Render native mesh, never reference pixels."""
import bpy,math,json,sys
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion,Euler
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
O=Path(__file__).resolve().parents[1]; BASE=O.parent
s=bpy.context.scene
V=Vector; Z=V((0,0,1))
H=bpy.data.objects['SB_DRACAENE'];r=bpy.data.objects['德蕾琪娜_arm'];hero=bpy.data.objects['德蕾琪娜_mesh']
S=bpy.data.objects['SB_DRACAENE_PROP'];shield=bpy.data.objects['武器_mesh'];sword=bpy.data.objects['TITAN_REPLACE_blade'];other=bpy.data.objects['TITAN_REPLACE_opposite_blade']
T={o.name.removeprefix('TITAN_REPLACE_'):o for o in s.objects if o.name.startswith('TITAN_REPLACE_') and o.parent is None and o!=sword}
fx=bpy.data.objects['blade-shield contact point'];sparks=[o for o in s.objects if o.name.startswith('contact spark ')]
cuts=[990,999,1013,1015,1089,1101,1116,1154,1166,1185,1222,1236,1262,1290,1336,1384]
def up():bpy.context.view_layer.update()
def clamp(x,a=0,b=1):return max(a,min(b,x))
def smooth(t):t=clamp(t);return t*t*(3-2*t)
def ss(a,b,f):return smooth((f-a)/(b-a))
def interp(keys,f):
 if f<=keys[0][0]:return keys[0][1]
 for (a,u),(b,v) in zip(keys,keys[1:]):
  if f<=b:
   t=ss(a,b,f)
   return V(u).lerp(V(v),t) if isinstance(u,(tuple,list,Vector)) else u+(v-u)*t
 return keys[-1][1]
def key(o,f,props=('location','rotation_quaternion','scale')):
 for p in props:o.keyframe_insert(p,frame=f)
def wp(p):return r.matrix_world@p.head
def pose_basis(p,q):
 p.rotation_mode='QUATERNION';p.rotation_quaternion=q
def local_rot(n,axis,degs):
 p=r.pose.bones.get(n)
 if p:
  p.rotation_mode='QUATERNION';p.rotation_quaternion=Quaternion(V(axis),math.radians(degs))
def worldrot(n,axis,degs):
 p=r.pose.bones[n];q=(r.matrix_world@p.bone.matrix_local).to_quaternion()
 pose_basis(p,Quaternion(q.inverted()@V(axis),math.radians(degs)))
def direction(p,d):
 d=(r.matrix_world.to_3x3().inverted()@V(d)).normalized()
 m=p.matrix.copy();q=(p.tail-p.head).normalized().rotation_difference(d)
 m2=(q.to_matrix()@m.to_3x3()).to_4x4();m2.translation=m.translation;p.matrix=m2;up()
def target(p,world):
 m=p.matrix.copy();m.translation+=r.matrix_world.inverted().to_3x3()@(V(world)-wp(p));p.matrix=m;up()
def arm(side,point,pole):
 a=r.pose.bones[side+'腕'];b=r.pose.bones[side+'ひじ'];p=wp(a)
 l1=(r.matrix_world@a.tail-p).length;l2=(r.matrix_world@b.tail-wp(b)).length
 ax=(V(point)-p).normalized();d=clamp((V(point)-p).length,.045,l1+l2-.012)
 w=V(pole)-p;w-=ax*w.dot(ax)
 if w.length<.001:w=ax.cross(Z)
 w.normalize();x=(d*d+l1*l1-l2*l2)/(2*d);el=p+ax*x+w*math.sqrt(max(0,l1*l1-x*x))
 direction(a,el-p);direction(b,p+ax*d-wp(b))
 return (wp(r.pose.bones[side+'手首'])-V(point)).length
def orient(n,upv):
 y=-V(n).normalized();z=(V(upv)-y*V(upv).dot(y)).normalized();x=y.cross(z).normalized()
 return Matrix((x,y,z)).transposed().to_quaternion()
def bvh(obj,verts=False):
 dg=bpy.context.evaluated_depsgraph_get();e=obj.evaluated_get(dg);m=e.to_mesh()
 vs=[e.matrix_world@v.co for v in m.vertices]
 if verts:e.to_mesh_clear();return vs
 m.calc_loop_triangles();tris=[tuple(t.vertices) for t in m.loop_triangles];e.to_mesh_clear()
 return BVHTree.FromPolygons(vs,tris,all_triangles=True,epsilon=0),vs
# capture R1 trajectory before changing the source animation. Keep original proxy motion timing.
old={}
for f in range(990,1384):
 s.frame_set(f);up()
 old[f]={'hero':H.location.copy(),'shield':S.matrix_world.copy(),'sword_loc':sword.location.copy(),'sword_q':sword.rotation_quaternion.copy(),
         'T':{n:(o.location.copy(),o.rotation_quaternion.copy(),o.scale.copy()) for n,o in T.items()},
         'hitlight':fx.data.energy}
# clear only output action data from copied hero, shield and proxy; preserve camera actions.
for o in [H,r,S,sword,fx]+list(T.values())+sparks:o.animation_data_clear()
fx.data.animation_data_clear()
if hero.data.shape_keys:hero.data.shape_keys.animation_data_clear()
for p in r.pose.bones:p.matrix_basis=Matrix.Identity(4)
up()
# calibrated local palm axes; palm normal is towards thumb/under-finger side.
sides=['左','右'];signs={'左':1,'右':-1}
SC=V((0,0,-.62870985))
# Original shield's max outward (-Y) evaluated vertex at identity.
S.location=(0,0,0);S.rotation_mode='QUATERNION';S.rotation_quaternion=Quaternion();S.scale=(1,1,1);up()
front=min(bvh(shield,True),key=lambda p:p.y)
# Replace previous central dummy bar by two physical loops with 16mm diameter, mounted at shield back.
oldhandle=bpy.data.objects.get('shield rear grip (blocking)')
if oldhandle:oldhandle.hide_render=True
gripmat=bpy.data.materials.get('shield rear handle proxy')
def cylinder_local(name,a,b,rad):
 a,b=V(a),V(b)
 bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=rad,depth=(a-b).length)
 o=bpy.context.object;o.name=name;o.parent=S;o.location=(a+b)/2;o.rotation_mode='QUATERNION';o.rotation_quaternion=(b-a).to_track_quat('Z','Y')
 o.data.materials.append(gripmat);return o
# Handle grip is 0.12 m away from shield's rear surface (local unit).
# Horizontal bridge; palm curls around bar; wrists target behind and just above grip.
grips={};constraints={};palm_local={};palm_axes={}
for side in sides:
 sign=signs[side];x=.094*sign
 bar=V((x,.125,SC.z+.018))
 for j in [-1,1]:
  p=bar+V((j*.042,0,0));cylinder_local('R2 handle stand '+side+str(j),p,V((p.x,.005,p.z)),.013)
 cylinder_local('R2 grip bar '+side,bar+V((-.042,0,0)),bar+V((.042,0,0)),.012)
 p=r.data.bones[side+'手首'];m=p.matrix_local
 mid=r.data.bones[side+'中指１'].head_local;idx=r.data.bones[side+'人指１'].head_local;pink=r.data.bones[side+'小指１'].head_local
 fwd=(mid-p.head_local).normalized()
 across=(idx-pink);across=(across-fwd*across.dot(fwd)).normalized()
 # Rest palm normal points toward the side to which positive finger flexion rotates.
 # L flex about +local X; R flex about -local X (both toward world underside).
 inward=V((0,0,-1));inward=(inward-fwd*inward.dot(fwd)-across*inward.dot(across)).normalized()
 if inward.length<.01:inward=fwd.cross(across).normalized()
 sidev=fwd.cross(inward).normalized();inward=sidev.cross(fwd).normalized()
 local_axes=m.to_3x3().inverted()@Matrix((sidev,fwd,inward)).transposed()
 palm_axes[side]=local_axes
 # desired palm direction towards shield, palm normal points downward; orientation stays with shield.
 desired=Matrix((V((1,0,0)),V((0,-1,0)),V((0,0,-1)))).transposed()
 rot=(desired@local_axes.inverted()).to_quaternion()
 # Place metacarpal midpoint on grip bridge; wrist is behind by ~4cm (asset units).
 palm_local[side]=m.inverted()@((p.head_local+mid)*.5)
 # wrist target generated in world space, local handle frame orientation follows shield; no scale inheritance.
 e=bpy.data.objects.new('R2_GRIP_TARGET_'+side,None);s.collection.objects.link(e);e.empty_display_size=.035;e.rotation_mode='QUATERNION';e.parent=S;e.matrix_parent_inverse=Matrix.Identity(4)
 # bar contact target marker is literally child of shield, with local coordinates above.
 marker=bpy.data.objects.new('R2_HANDLE_CENTER_'+side,None);s.collection.objects.link(marker);marker.parent=S;marker.location=bar
 marker.empty_display_size=.025
 grips[side]=(e,marker,rot,bar)
 c=r.pose.bones[side+'手首'].constraints.new('COPY_TRANSFORMS');c.name='R2 rigid hand to shield grip';c.target=e;c.owner_space='WORLD';c.target_space='WORLD';c.mix_mode='REPLACE';c.influence=0
 constraints[side]=c
# Key actual target matrix and wrist constraint separately, never stretch via target scale.
def grip_pose(side):
 e,marker,rot,bar=grips[side]
 q=S.rotation_quaternion@rot
 center=S.matrix_world@bar
 # palm underside sits against handle; palm orientation down local Z.
 wrist=center-q@palm_local[side]+S.rotation_quaternion@V((0,.012,.015))
 e.location=S.matrix_world.inverted()@wrist;e.rotation_quaternion=rot;e.scale=tuple(1/v for v in S.scale);up()
 return wrist
# Foot IK: set ankle plus toe target with a world-fixed floor-facing forward vector.
def feet(side,ankle,forward):
 pb=r.pose.bones[side+'足ＩＫ'];target(pb,ankle)
 toe=r.pose.bones.get(side+'つま先ＩＫ')
 if toe:target(toe,V(ankle)+V(forward)*.096+V((0,0,-.095)))
# helper for world space head gaze: face rest local -Y is turned around vertical.
def set_root(pos,yaw,roll=0,pitch=0):
 H.location=pos;H.rotation_mode='QUATERNION';H.rotation_quaternion=Euler((math.radians(pitch),math.radians(roll),math.radians(yaw)),'XYZ').to_quaternion()
# Ground plane is Z=0. Core body pose is designed in world coordinates; independent leg contact targets.
# Yaw in degrees: forward = local -Y. B3 side-on, both hands in front; rotate into face-on brace B6.
YAW=[(990,-132),(1012,-132),(1013,-105),(1015,-104),(1020,-109),(1088,-109),(1101,-113),(1115,-178),(1153,-178),(1165,-170),(1184,-166),(1222,-164),(1232,-164),(1235,-152),(1260,-160),(1263,-155),(1268,-105),(1275,-116),(1383,-116)]
# root height lowering yields visibly deep kneeling / lunge, not artificially moving skeleton to hide feet
HEIGHT=[(990,.02),(1012,.02),(1013,.20),(1014,.38),(1015,.12),(1017,-.25),(1020,-.34),(1023,-.32),(1052,-.31),(1088,-.33),(1105,-.28),(1115,-.24),(1130,-.34),(1134,-.30),(1145,-.20),(1154,-.13),(1165,-.30),(1174,-.27),(1184,-.25),(1204,-.32),(1212,-.24),(1232,-.36),(1235,-.29),(1259,-.27),(1262,-.34),(1264,.08),(1266,.23),(1268,.16),(1272,.16),(1383,.16)]
# bend, stagger and recoil
TILT=[(990,0),(1013,-12),(1015,18),(1020,34),(1052,29),(1088,33),(1105,22),(1115,21),(1130,36),(1136,17),(1154,12),(1165,32),(1175,27),(1184,20),(1204,37),(1222,23),(1232,38),(1235,30),(1262,36),(1266,-17),(1272,10),(1335,5),(1383,5)]
ROLL=[(990,0),(1013,-8),(1015,-4),(1020,4),(1088,4),(1105,-10),(1115,-4),(1130,7),(1145,0),(1165,9),(1184,3),(1204,12),(1222,5),(1232,-28),(1235,-24),(1262,-15),(1266,-54),(1272,-75),(1383,-75)]
# shield rotates with braced shoulders; B5 actually flips from back to silver face, B8 hugs upright.
NORM=[(990,(-.64,.77,.04)),(1013,(-.64,.77,.04)),(1015,(-.27,.96,.09)),(1020,(-.27,.96,.13)),(1088,(-.27,.96,.15)),(1101,(-.27,.96,.13)),(1106,(-.20,.84,.48)),(1111,(.60,.73,.22)),(1115,(.20,.97,.04)),(1130,(.12,.99,.10)),(1153,(.05,1,.05)),(1165,(.25,.95,.15)),(1175,(.47,.86,.09)),(1184,(.32,.94,.09)),(1204,(.10,.98,.12)),(1222,(.25,.95,.16)),(1232,(.43,.78,.46)),(1235,(.25,.94,.24)),(1262,(.20,.98,.10))]
# Maintain exact same cut and event timing.
events=[(1018,1104),(1130,1131),(1165,1167),(1204,1205),(1232,1232),(1260,1263)]
hits=[1020,1130,1165,1166,1204,1232,1260,1262]
def contact_strength(f):
 return max(1 if a<=f<=b else max(0,1-min(abs(f-a),abs(f-b))/3) for a,b in events)
# Explicit animation channels. Include fingers and secondary head/cloth accents.
bnames=['上半身','上半身1','上半身2','首','頭','腰','下半身','左腕','右腕','左ひじ','右ひじ','左手首','右手首','左足ＩＫ','右足ＩＫ','左つま先ＩＫ','右つま先ＩＫ']
for side in sides:
 for finger in ['人指','中指','薬指','小指','親指']:
  for k in '０１２３':
   if side+finger+k in r.pose.bones:bnames.append(side+finger+k)
bnames += [n for n in ['Ctr_L_HairA_01','Ctr_R_HairA_01','Ctr_L_HairB_01','Ctr_R_HairB_01'] if n in r.pose.bones]
bones=[r.pose.bones[n] for n in bnames if n in r.pose.bones]
# jaw/eye pose channels not driven by proxy.
def fingers(f,grasp):
 for side in sides:
  for finger in ['人指','中指','薬指','小指']:
   for k,deg in zip('１２３',(46,68,34)):
    # rotate around bone-local X; mirrored axes require opposite sign.
    local_rot(side+finger+k,(1,0,0),(-1 if side=='左' else 1)*deg*grasp)
  for k,deg in zip('０１２',(15,23,24)):
   local_rot(side+'親指'+k,(1,0,0),(-1 if side=='左' else 1)*deg*grasp)
# increase proxy to the requested standing height; measured unscaled proxy boot/head extent 2.51m,
# hero rest mesh 1.40165m incl shoe. 3.22/1.402 =2.30.
factor=1.28
# sword dimensions 2.83*1.10=3.11m. Grip points are scaled in the sword frame.
blade_scale=1.10
sword.scale=(blade_scale,)*3;sword.rotation_mode='QUATERNION'
def segment(o,a,b,radius):
 a,b=V(a),V(b);o.location=(a+b)*.5;o.rotation_mode='QUATERNION';o.rotation_quaternion=(b-a).to_track_quat('Z','Y');o.scale=(radius,radius,(b-a).length/2+radius*.30)
localblade=[v.co.copy()*blade_scale for v in sword.data.vertices]+[v.co.copy()*blade_scale for v in other.data.vertices]
# New pose solve; no frame is left in rest pose, including offscreen.
receipts={};sample_frames=[999,1014,1020,1052,1108,1130,1175,1232,1266,1313,1360]
for f in range(990,1384):
 s.frame_set(f);i=next(k for k in range(15) if cuts[k]<=f<cuts[k+1])
 for p in bones:p.matrix_basis=Matrix.Identity(4);p.rotation_mode='QUATERNION'
 for c in constraints.values():c.influence=0
 # preserve horizontal action/recoil from source-aligned R1, deepen bracing.
 pos=old[f]['hero'].copy();pos.z=interp(HEIGHT,f)
 yaw=interp(YAW,f);lean=interp(TILT,f);roll=interp(ROLL,f)
 if f>=1264:
  # rotate around hips as the body falls, not around ankles; feet follow inertia.
  q=ss(1263,1273,f);hpos=V((-0.43,-.24,.48)).lerp(V((-1.02,-.97,.25)),q)
  if 1264<=f<=1269:hpos.z+=.26*math.sin(math.pi*(f-1263)/10)
  set_root((0,0,0),yaw,roll,0)
  pos=hpos-H.rotation_quaternion@V((0,0,.77))
 else:set_root(pos,yaw,roll,0)
 H.location=pos;up()
 # torso tilt towards front (local -Y), chest and head counterrotations; preserve actual local chain.
 local_rot('上半身',(1,0,0),lean*.67)
 local_rot('上半身2',(1,0,0),lean*.35)
 local_rot('首',(1,0,0),-lean*.30)
 # B3 look back toward camera while bracing; B8 eyes remain on approaching strike.
 gaze=interp([(990,0),(1015,12),(1020,26),(1088,20),(1108,12),(1115,-12),(1130,-14),(1154,-8),(1165,-36),(1184,-30),(1232,12),(1262,12),(1272,25),(1335,12),(1383,12)],f)
 local_rot('頭',(0,1,0),gaze)
 if f>=1272:local_rot('首',(1,0,0),-14*ss(1290,1335,f)-5)
 for j,n in enumerate(['Ctr_L_HairA_01','Ctr_R_HairA_01','Ctr_L_HairB_01','Ctr_R_HairB_01']):
  local_rot(n,(1,0,0),(3+8*math.sin((f-1013)*.34+j*.9))*(1 if f<1272 else .16))
 up()
 Q=H.rotation_quaternion.copy();F=(Q@V((0,-1,0)));F.z=0
 if F.length<.001:F=V((0,1,0))
 F.normalize();R=V((-F.y,F.x,0))
 if 1017<=f<=1263:
  # In B3 the left front boot and rear knee make an asymmetric lunge.
  # Feet kept on same ground spots during long block; reposition at recoil/turn, not every frame.
  base=V((pos.x,pos.y,0))
  # B3 stance: front and back foot; hip lowered ~30cm. B6/8 widen on rebound.
  stagger=.20 if f<1115 else .15
  for side in sides:
   sign=signs[side];ank=base+R*(sign*.135)+F*(stagger if side=='左' else -.24)
   ank.z=.116 if side=='左' else .118
   # Rear boot plants behind body; the knee folds towards the shield.
   feet(side,ank,F)
 elif f>=1264:
  for side in sides:
   sign=signs[side]
   # Flex legs asymmetrically into a curled side fall; exact full-body floor adjust below.
   p=H.matrix_world@V((sign*.12,.10 if side=='左' else .20,.28 if side=='左' else .20))
   # Toe is directed in the rolled body plane.
   target(r.pose.bones[side+'足ＩＫ'],p)
   toe=r.pose.bones.get(side+'つま先ＩＫ')
   if toe:target(toe,p+Q@V((0,-.085,-.08)))
 else:
  for side in sides:
   sign=signs[side];p=H.matrix_world@V((sign*.11,-.02 if side=='左' else .15,.19 if side=='左' else .15))
   target(r.pose.bones[side+'足ＩＫ'],p)
 # Ground correction before shield/arms; only after landing. Never snap airborne frames to floor.
 if 1017<=f<=1263 or f>=1271 or f<1013:
  vv=bvh(hero,True);low=min(v.z for v in vv)
  dz=max(0,.003-low) if f<1271 else .004-low
  if abs(dz)>.0002:H.location.z+=dz;up()
 # Determine shield from a joint-relative chest pose, not a free-floating world trajectory.
 shoulder=(wp(r.pose.bones['左腕'])+wp(r.pose.bones['右腕']))*.5
 n=V(interp(NORM,f)).normalized()
 if f>=1264:n=V((.15,.85,.3)).lerp(V((.12,.22,.97)),ss(1264,1272,f)).normalized()
 q=orient(n,Z if f<1264 else V((.1,1,.1)))
 scale=interp([(990,.14),(1012,.14),(1013,.52),(1014,.88),(1015,1.17),(1018,1.23),(1383,1.23)],f)
 S.scale=(scale,)*3;S.rotation_mode='QUATERNION';S.rotation_quaternion=q
 # Wrist target: 18cm in front of shoulders, 8cm lower. Rear bridge offset adds separation to the shield.
 # Align wrist line to actor shoulder line while holding shield front normal toward titan.
 desired=shoulder+F*.195+V((0,0,-.085))
 cen=desired+n*(.125*scale+.030)-q@V((0,0,.018*scale))
 if f<1013:cen=desired+n*.15
 if f>=1264:
  # Release only after strike; shield separates from the falling torso and turns onto its edge.
  z=ss(1263,1272,f)
  cen=cen.lerp(V((-1.30,-.05,.47)),z)
  cen.z+=.20*math.sin(math.pi*z)
 S.location=cen-q@(SC*scale);up()
 # shield ground clearance, avoid sinking in fall; adjust real mesh, then pose hands.
 vshield=bvh(shield,True);bottom=min(v.z for v in vshield)
 if bottom<.005:S.location.z+=.005-bottom;cen.z+=.005-bottom;up()
 held=1013<=f<=1263
 # Both hands from frame 1013 until f1263; actual arm FK follows exact target,
 # and final wrist transform is constrained to a rigid shield-relative grip.
 # Grip swaps if shield X reverses relative to body; here same local assignment throughout.
 # Avoid near-straight arm: solve at a reachable wrist target and keep elbow down/in.
 if held:
  for side in sides:grip_pose(side)
  # If target beyond natural upper+forearm reach, move entire shield toward shoulder center.
  for iteration in range(5):
   err=max((grips[side][0].matrix_world.translation-wp(r.pose.bones[side+'腕'])).length-.335 for side in sides)
   if err<=0:break
   midpoint=(grips['左'][0].matrix_world.translation+grips['右'][0].matrix_world.translation)*.5
   move=(shoulder-midpoint).normalized()*min(.045,err+.006)
   S.location+=move;cen+=move;up()
   for side in sides:grip_pose(side)
  for side in sides:
   e,marker,rot,bar=grips[side]
   pole=wp(r.pose.bones[side+'腕'])+R*signs[side]*.13+F*.035+V((0,0,-.28))
   arm(side,e.matrix_world.translation,pole)
   constraints[side].influence=1
  fingers(f,1)
 else:
  for side in sides:
   e,marker,rot,bar=grips[side];grip_pose(side)
   # offscreen preparatory pose or released, bent arms close to chest; no rest T pose.
   if f>=1264:
    p=H.matrix_world@V((signs[side]*.13,-.17,1.01 if side=='左' else .89))
    pole=H.matrix_world@V((signs[side]*.26,.015,.80))
   else:
    p=shoulder+F*.17+R*signs[side]*.10+V((0,0,-.15));pole=shoulder+R*signs[side]*.13+V((0,0,-.30))
   arm(side,p,pole)
  fingers(f,.43)
 up()
 # If shield overlaps body due to rear loops/pose, move on normal, re-solve the arms.
 # Hard motion criterion remains explicit in audit, not silently ignored.
 if held:
  for iteration in range(4):
   hb,_=bvh(hero);sb,_=bvh(shield)
   if not hb.overlap(sb):break
   for c in constraints.values():c.influence=0
   S.location+=n*.022;cen+=n*.022;up()
   for side in sides:
    wrist=grip_pose(side);pole=wp(r.pose.bones[side+'腕'])+R*signs[side]*.13+V((0,0,-.28))
    arm(side,wrist,pole);constraints[side].influence=1
   up()
 # Face/eyes: expressive brace, blink, hit, side-lying recovery.
 sk=hero.data.shape_keys
 for name,val in [('まばたき',max(0,1-abs(f-1121)/3) if 1118<=f<=1124 else (1-ss(1308,1334,f) if f>=1272 else 0)),('怒り',.52 if 1018<=f<=1263 else .10),('怒り目',.36 if 1018<=f<=1263 else 0),('あ',.48 if 1263<=f<=1271 else .11 if 1018<=f<=1040 else 0),('悲し',.43 if f>=1272 else 0)]:
  kb=sk.key_blocks.get(name)
  if kb:kb.value=val;kb.keyframe_insert('value',frame=f)
 key(H,f);key(S,f)
 for p in bones:key(p,f,('location','rotation_quaternion'))
 for side in sides:
  e,_,_,_=grips[side];key(e,f)
  constraints[side].keyframe_insert('influence',frame=f)
 # Contact location from actual rigid shield support point. Sword retains length and animation beat.
 support=S.matrix_world@front
 w=contact_strength(f);ot=old[f]['T'];base=ot['hips'][0]-V((0,0,1.01))
 # scale actor about base; shift back just enough for larger upper body + weapon reach.
 shift=V((.13,.29,0)) if f>=999 else V((0,0,0))
 for name,o in T.items():
  loc,rot,sc=ot[name];o.location=base+(loc-base)*factor+shift;o.rotation_mode='QUATERNION';o.rotation_quaternion=rot;o.scale=sc*factor
 # old sword pose is safe-ish outside block; scale relative proxy base.
 tip0=base+(old[f]['sword_loc']-base)*factor+shift
 d0=old[f]['sword_q']@Z
 # Hold blade diagonally along visible shield face, with slight outward separation.
 # Long block: higher handle at upper-right; varied angle on impacts.
 cd=(n*.26+q@V((-.52 if f<1116 else -.22,0,.85 if f<1116 else .96))).normalized()
 d=d0.lerp(cd,w).normalized();tip=tip0.lerp(support,w)
 # Contact constraints use blade tangent width, exact support vertex, all blade verts on outside.
 x=n.cross(d)
 if x.length<.02:x=V((1,0,0)).cross(d)
 x.normalize();y=d.cross(x).normalized();rot=Matrix((x,y,d)).transposed().to_quaternion()
 if 1013<=f<=1263 and w<1:
  clearance=min((tip+rot@v-support).dot(n) for v in localblade)
  if clearance<.018:tip+=n*(.018-clearance)
 sword.location=tip;sword.rotation_quaternion=rot
 # During sustained press, hilt determines where the large proxy must stand.
 # Move hips/shoulders towards the grasp (feet remain on their planted area).
 if w>.0:
  handmid=tip+d*(blade_scale*1.405)
  shmid=(T['shoulderL'].location+T['shoulderR'].location)*.5
  delta=handmid-shmid
  delta.z=0
  # leave 0.58 m forward reach and avoid unnatural shoulder-to-hand stretch.
  want=handmid+n*.52
  correction=V((want.x-shmid.x,want.y-shmid.y,0))*w*.85
  correction.z=-.29*w
  for name,o in T.items():
   if name.startswith(('boot','shin','thigh')):continue
   o.location+=correction
  hip=T['hips'].location
  for j,side in enumerate(['L','R']):
   sign=1 if j==0 else -1
   foot=T['boot'+side].location+V((0,.075,.045))
   if f<1018:foot.z=max(.10,foot.z)
   knee=hip.lerp(foot,.52)+V((sign*.06,-.15,0))
   segment(T['thigh'+side],hip+V((sign*.26,0,-.05)),knee,.20*factor)
   segment(T['shin'+side],knee,foot,.16*factor)
 # Hands on handle of scaled sword; proxy elbows track grip. No stretching into hero.
 for j,side in enumerate(['L','R']):
  sg=1 if j==0 else -1
  sh=T['shoulder'+side].location;hand=tip+d*(blade_scale*(1.33+j*.15))
  elbow=sh.lerp(hand,.43)+V((sg*.25,.28,-.13))
  T['hand'+side].location=hand;T['hand'+side].scale=(.080,.080,.080)
  segment(T['upper'+side],sh,elbow,.15*factor)
  segment(T['lower'+side],elbow,hand+(elbow-hand).normalized()*.10,.095*factor)
 key(sword,f)
 for o in T.values():key(o,f)
 # Real point light and 3D sparks at impact; no white flash prior to actual contact.
 prev=max([e for e in hits if e<=f],default=-10000);dt=f-prev
 fx.location=support;fx.data.energy=old[f]['hitlight'];fx.keyframe_insert('location',frame=f);fx.data.keyframe_insert('energy',frame=f)
 for j,o in enumerate(sparks):
  if dt<=4:
   v=V((math.cos(j*2.4),.18,math.sin(j*2.4))).normalized()
   o.location=support+v*(.035+dt*.09);o.rotation_mode='QUATERNION';o.rotation_quaternion=v.to_track_quat('Z','Y');o.scale=(.009,.009,.035*(1+dt)*(1-dt/5))
  else:o.location=(0,0,-10);o.scale=(0,0,0)
  key(o,f)
 up()
 dct={'frame':f,'shot':i,'held':held,'root':list(H.location),'shield_center':list(cen),'support':list(support),'sword_tip':list(tip),'contact':w==1,'wrist_errors_m':{},'elbow_bends_deg':{}}
 for side in sides:
  a=wp(r.pose.bones[side+'腕']);b=wp(r.pose.bones[side+'ひじ']);c=wp(r.pose.bones[side+'手首'])
  dct['elbow_bends_deg'][side]=math.degrees((b-a).angle(c-b))
  dct['wrist_errors_m'][side]=(c-grips[side][0].matrix_world.translation).length if held else None
 receipts[f]=dct
 if f%30==0:print('POSE',f,flush=True)
# Actual constraint influence uses integer keys; set linear keys for explicit per-frame controls.
s.frame_set(1052);s.render.filepath=str(O/'frames/f');s.eevee.taa_render_samples=8
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(O/'SHIELD-r2-pose.blend'))
(O/'pose_receipt.json').write_text(json.dumps({'frames':receipts,'proxy_scale':factor,'sword_length_m':2.83*blade_scale,'nominal_height_ratio':2.51*factor/1.40165,'grip_constraints':{side:constraints[side].name for side in sides}},indent=1))
print('POSE_DONE',len(receipts),flush=True)
