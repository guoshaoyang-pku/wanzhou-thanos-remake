"""R3 actual TITAN rig on R2 timing/contacts. Local overrides only."""
import bpy,math,json,sys
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion,Euler
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parents[1];s=bpy.context.scene;V=Vector;Z=V((0,0,1))
r=bpy.data.objects['TITAN_RIG'];root=bpy.data.objects['TITAN_ROOT'];sw=bpy.data.objects['TITAN_SWORD_GRIP']
S=bpy.data.objects['SB_DRACAENE_PROP'];shield=bpy.data.objects['武器_mesh'];hero=bpy.data.objects['德蕾琪娜_mesh'];H=bpy.data.objects['SB_DRACAENE']
fx=bpy.data.objects['blade-shield contact point']
proxy={o.name.removeprefix('TITAN_REPLACE_'):o for o in s.objects if o.name.startswith('TITAN_REPLACE_') and o.parent is None}
body=[o for o in root.children_recursive if o.type=='MESH' and o.name.startswith('TITAN.') and not o.hide_render]
swordmeshes=[o for o in sw.children_recursive if o.type=='MESH']
cuts=[990,999,1013,1015,1089,1101,1116,1154,1166,1185,1222,1236,1262,1290,1336,1384]
events=[(1018,1104),(1130,1131),(1165,1167),(1204,1205),(1232,1232),(1260,1263)]
anchors=[1020,1095,1130,1165,1166,1204,1232,1260,1262]
def up():bpy.context.view_layer.update()
def b(n):return next(x for x in r.pose.bones if x.name.startswith(n+'_'))
def world(p):return r.matrix_world@p.head
def clamp(x,a,b):return max(a,min(b,x))
def smooth(t):t=clamp(t,0,1);return t*t*(3-2*t)
def contact(f):return any(a<=f<=b for a,b in events)
def press(f):return max(1 if a<=f<=b else max(0,1-min(abs(f-a),abs(f-b))/4) for a,b in events)
def key(o,f,props=('location','rotation_quaternion','scale')):
 for prop in props:o.keyframe_insert(prop,frame=f)
def target(p,pt):
 m=p.matrix.copy();m.translation=r.matrix_world.inverted()@V(pt);p.matrix=m;up()
def rot(p,axis,deg):
 p.rotation_mode='QUATERNION';p.rotation_quaternion=Quaternion(p.bone.matrix_local.to_3x3().inverted()@V(axis),math.radians(deg));up()
def dirbone(p,ch,d):
 old=ch.head-p.head;d=r.matrix_world.to_3x3().inverted()@V(d)
 if old.length<.0001 or d.length<.0001:return
 q=old.normalized().rotation_difference(d.normalized());m=p.matrix.copy()
 p.matrix=Matrix.Translation(p.head)@q.to_matrix().to_4x4()@Matrix.Translation(-p.head)@m;up()
def arm_to(side,goal,pole):
 a,c,h=[b(x+'_'+side) for x in ['upperarm','lowerarm','hand']]
 p=world(a);k=world(c);w=world(h);L1=(k-p).length;L2=(w-k).length
 vec=V(goal)-p;axis=vec.normalized();D=clamp(vec.length,abs(L1-L2)+.012,L1+L2-.012)
 pp=V(pole)-p;pp-=axis*pp.dot(axis)
 if pp.length<.001:pp=axis.cross(Z)
 pp.normalize();x=(L1*L1-L2*L2+D*D)/(2*D);el=p+axis*x+pp*math.sqrt(max(0,L1*L1-x*x))
 dirbone(a,c,el-p);dirbone(c,h,p+axis*D-world(c))
 return (world(h)-V(goal)).length
def wrist_orient(side,q):
 h=b('hand_'+side);m=q.to_matrix().to_4x4();m.translation=world(h)
 wm=Matrix.Translation(world(h))@q.to_matrix().to_4x4()@Matrix.Scale(r.matrix_world.to_scale().x,4)
 h.matrix=r.matrix_world.inverted()@wm;up()
def tree(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();vv=[e.matrix_world@v.co for v in m.vertices]
 m.calc_loop_triangles();tri=[tuple(x.vertices) for x in m.loop_triangles];e.to_mesh_clear()
 return BVHTree.FromPolygons(vv,tri,all_triangles=True,epsilon=0),vv
def verts(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();vv=[e.matrix_world@v.co for v in m.vertices];e.to_mesh_clear();return vv
def solvefoot(side,pt):
 target(r.pose.bones['CTRL_Foot_IK.'+side.upper()],pt)
 # Preserve native neutral foot orientation on floor; rotate toe down in airborne phase.
 p=b('foot_'+side);m=p.matrix.copy();q=p.bone.matrix_local.to_quaternion()
 m2=q.to_matrix().to_4x4();m2.translation=m.translation;p.matrix=m2;up()
def capfit(raised):
 for side in 'lr':
  c=b('clavicle_'+side);u=b('upperarm_'+side);p=r.pose.bones['CTRL_Armor.'+side.upper()]
  dc=(c.matrix.to_3x3()@c.bone.matrix_local.to_3x3().inverted()).to_quaternion()
  du=(u.matrix.to_3x3()@u.bone.matrix_local.to_3x3().inverted()).to_quaternion()
  q=dc.slerp(du,.40+.25*raised);pivot=u.head.copy()
  p.matrix=Matrix.Translation(pivot)@q.to_matrix().to_4x4()@Matrix.Translation(-p.bone.head_local)@p.bone.matrix_local
 up()
# Capture the unchanged baseline before retarget. Never animate/copy R2 hero in this pass.
old={}
for f in range(990,1384):
 s.frame_set(f);up();blade=proxy['blade'];q=blade.rotation_quaternion.copy();d=q@Z
 old[f]={'tip':blade.location.copy(),'q':q,'d':d,'center':blade.location+d*(1.1*1.405),'hip':proxy['hips'].location.copy(),
 'feet':{side:proxy['boot'+side.upper()].location.copy() for side in 'lr'},'head':proxy['head'].location.copy(),'shield':S.matrix_world.copy(),'hero':H.location.copy()}
# Root and body nominal scale. The source standing asset height is 3.6 m, Dracaene rest mesh 1.40165 m.
factor=2.3*1.40165/3.6;root_scale=root.scale.x*factor
sword_scale=3.113/4.00799
# Use true sword geometry and two-hand QA calibration from TITAN's existing pose snapshot.
tpl=json.loads((O/'grip-template.json').read_text());hands=tpl['hands']
rel={side:(V(hands[side]['sword_local_position'])*factor,Quaternion(hands[side]['sword_local_q'])) for side in 'rl'}
sw0=sw.matrix_world.copy()
sverts=[]
for o in swordmeshes:
 for v in o.data.vertices:sverts.append(sw0.inverted()@o.matrix_world@v.co*sword_scale)
# Bone states in f1000 template; leave linked armature datablock and mesh weights untouched.
fingerbases={n:Matrix(m) for n,m in tpl['finger_bases'].items()}
# Disable two-hand IK while solving, then enable at each actual two-hand frame.
co=sw.constraints['Right hand / grip center'];co.influence=0
orig_inv=co.inverse_matrix.copy()
root.rotation_mode='QUATERNION';sw.rotation_mode='QUATERNION'
# Source drivers remain intact. Only animate local pose channels and actor root.
# Hide previous proxy without removing its action data, so paths remain traceable in this round.
for o in s.objects:
 if o.name.startswith('TITAN_REPLACE_'):o.hide_render=True;o.hide_set(True)
for o in [bpy.data.objects.get('Icosphere'),bpy.data.objects.get('TITAN.helmet')]:
 if o and o.override_library:o.hide_render=True;o.hide_set(True)
bones=[b(n) for n in ['pelvis','spine_01','spine_02','spine_03','spine_04','spine_05','neck_01','neck_02','head']]
for side in 'lr':
 bones.extend([b(n+'_'+side) for n in ['clavicle','upperarm','lowerarm','hand','foot']])
 bones.extend([r.pose.bones[n+'.'+side.upper()] for n in ['CTRL_Foot_IK','CTRL_Knee_Pole','CTRL_Armor']])
bones.append(r.pose.bones['CTRL_Grip_L'])
# set finger pose once; linked meshes will update but finger-pose corrections are local.
for n,m in fingerbases.items():
 p=r.pose.bones.get(n)
 if p:p.matrix_basis=m;p.rotation_mode='QUATERNION'
# Solver step sizes: keep joint lengths, move pelvis within foot stance if target is out of reach.
receipts={};lastq=None
for f in ([994,1006,1014,1020,1052,1095,1108,1130,1135,1160,1175,1203,1232,1249,1260,1262,1276,1313,1360] if '--samples' in sys.argv else range(990,1384)):
 s.frame_set(f);up();o=old[f];shot=next(i for i in range(15) if cuts[i]<=f<cuts[i+1]);w=press(f);held=contact(f)
 r['TwoHandGrip']=0.;r.update_tag();co.influence=0;up()
 for p in bones:p.matrix_basis=Matrix.Identity(4);p.rotation_mode='QUATERNION'
 for n,m in fingerbases.items():
  p=r.pose.bones.get(n)
  if p:p.matrix_basis=m
 root.scale=(root_scale,)*3
 # Attack target and blade orientation. Keep the R2 exact point; contact on real blade geometry.
 n=S.rotation_quaternion@V((0,-1,0));n.normalize()
 d=o['d'].copy().normalized()
 if 1089<=f<=1100:
  # B4 diagonal pressure, visually closer to source: horizontal component increases while same support vertex remains.
  screen=s.camera.rotation_quaternion@V((.82,.57,0));diag=(screen-n*screen.dot(n)+n*.27).normalized()
  t=smooth((f-1087)/3)*(1-smooth((f-1099)/3));d=d.lerp(diag,t).normalized()
 if not held:
  # New long sword is not a capsule. Avoid vertical overhead blade running back down through torso.
  hh=clamp((o['center'].z-o['hip'].z-1.40)/.45,0,1)
  if hh>0:
   side=1 if d.x>=0 else -1
   tangent=V((side*.88,.04,d.z*.38)).normalized()
   d=d.lerp(tangent,hh*.88).normalized()
 if held:
  # Force positive normal component, so all blade vertices lie outside shield support plane.
  if d.dot(n)<.18:d=(d-n*d.dot(n)+n*.22).normalized()
 normal=n if held else (o['hip']-o['center']).normalized()
 if not held:normal.z*=.25
 if normal.length<.05:normal=V((0,1,0))
 normal.normalize()
 thin=normal-d*normal.dot(d)
 if thin.length<.04:thin=V((0,1,0))-d*d.y
 thin.normalize();wide=thin.cross(d).normalized()
 q=Matrix((thin,d,wide)).transposed().to_quaternion()
 if lastq and q.dot(lastq)<0:q.negate()
 lastq=q.copy()
 tip=o['tip'];center=o['center'].copy()
 # Use actual support vertex for exact contact; not necessarily the sword tip because the mesh is broad.
 support_local=min(sverts,key=lambda v:(q@v).dot(n))
 if held:center=tip-q@support_local+n*.00010
 else:
  # keep real sword outside shield if approaching it, preserve free swing center otherwise.
  if 1013<=f<=1263:
   cle=min((center+q@v-tip).dot(n) for v in sverts)
   if cle<.015 and w>0:center+=n*(.015-cle)
  low=min((center+q@v).z for v in sverts)
  if low<.012:center.z+=.012-low
 desired={side:center+q@rel[side][0] for side in 'rl'}
 desired_q={side:q@rel[side][1] for side in 'rl'}
 two=(999<=f<=1263 and not (1134<=f<=1143)) or 1345<=f<=1374
 # Actor root and pelvis orientation follow reference stance and weapon, never scale limbs.
 feet0={side:o['feet'][side] for side in 'lr'};mid=(feet0['l']+feet0['r'])/2
 airborne=(990<=f<=1017 and min(v.z for v in feet0.values())>.22)
 rootz=max(0,min(v.z for v in feet0.values())-.09) if airborne else 0
 toward=(o['hero']-mid);toward.z=0
 if f<=1012:toward=V((0,-1,0))
 if toward.length<.01:toward=V((0,-1,0))
 toward.normalize()
 plane=V((thin.x,thin.y,0))
 if plane.length>.1:
  plane.normalize()
  if plane.dot(toward)>0:plane=-plane
  toward=toward.lerp(-plane,.74 if held else .35).normalized()
 yaw=math.atan2(toward.x,-toward.y)
 # A small lateral torso orientation opens the arms and prevents straight armpit shot.
 yaw+=math.radians(8 if f<1116 else -8)
 root.location=(mid.x,mid.y,rootz);root.rotation_quaternion=Quaternion(Z,yaw);up()
 # Pelvis crouches under load; head follows sword trajectory.
 hip=o['hip'].copy();hip.x=hip.x*.67+mid.x*.33;hip.y=hip.y*.67+mid.y*.33
 hip.z=max(rootz+1.23,hip.z+.25)
 hip.z=min(rootz+1.70,hip.z)
 # During overhead arcs raise body, and when the blade is held low keep the hips down.
 high=clamp((center.z-rootz-2.4)/.7,0,1)
 hip.z=max(hip.z,rootz+1.40+.22*high)
 target(b('pelvis'),hip)
 lean=12+12*w-20*high
 rot(b('pelvis'),(1,0,0),lean*.36)
 for i in range(1,6):rot(b('spine_%02d'%i),(1,0,0),lean*.15)
 rot(b('neck_01'),(1,0,0),-lean*.45);rot(b('neck_02'),(1,0,0),-lean*.18)
 rot(b('head'),(1,0,0),8*w-6*high)
 # Blade plane separation. The wide real blade passes in front of armor, not through it.
 # Correct pelvis in plane normal before arm solve; existing stance retained where reachable.
 plane=V((thin.x,thin.y,0))
 if plane.length>.15:
  plane.normalize()
  if plane.dot(world(b('spine_04'))-center)<0:plane=-plane
  chest=world(b('spine_04'))
  clearance=(chest-center).dot(plane)
  need=.58-clearance
  if need>0:
   off=plane*min(.55,need)
   hip=world(b('pelvis'))+off
   target(b('pelvis'),hip)

 F=root.rotation_quaternion@V((0,-1,0));R=root.rotation_quaternion@V((1,0,0))
 # Foot placement in world: use proxy boot positions with native ankle offset, staggered jump.
 feet={}
 for side in 'lr':
  p=feet0[side].copy();p.z=max(.195, p.z+.12)
  if airborne:
   p.z+=.11 if side=='l' else .02
   p+=F*(-.20 if side=='l' else .04)
  feet[side]=p
  pole=p+F*1.05+Z*.72
  target(r.pose.bones['CTRL_Knee_Pole.'+side.upper()],pole)
  solvefoot(side,p)
 # Iteratively place pelvis to keep wrists inside actual arm reach. Foot IK still has world targets.
 for it in range(5):
  offsets=[]
  for side in ('r','l') if two else ('r',):
   a,c,h=[b(nm+'_'+side) for nm in ['upperarm','lowerarm','hand']]
   maxlen=(world(c)-world(a)).length+(world(h)-world(c)).length-.055
   delta=desired[side]-world(a);err=delta.length-maxlen
   if err>0:offsets.append(delta.normalized()*err)
  if not offsets:break
  off=sum(offsets,V())/len(offsets)
  # Adjust center of mass, not bone lengths. Limit each increment.
  if off.length>.24:off.normalize();off*=.24
  hip=world(b('pelvis'))+off*.90
  hip.z=clamp(hip.z,rootz+1.03,rootz+1.83)
  target(b('pelvis'),hip)
 # If necessary shift foot support and pelvis together in XY to avoid overreaching.  Keep timing.
 for it in range(3):
  maxerr=0;off=V()
  for side in ('r','l') if two else ('r',):
   a,c,h=[b(nm+'_'+side) for nm in ['upperarm','lowerarm','hand']]
   reach=(world(c)-world(a)).length+(world(h)-world(c)).length-.03;delta=desired[side]-world(a);err=delta.length-reach
   if err>maxerr:maxerr=err;off=delta.normalized()*err
  if maxerr<.012:break
  off.z=0
  if off.length>.20:off.normalize();off*=.20
  root.location+=off*.80;up()
  for side in 'lr':feet[side]+=off*.80;target(r.pose.bones['CTRL_Knee_Pole.'+side.upper()],feet[side]+F*1.05+Z*.72);solvefoot(side,feet[side])
 # Correct actual shoe floor clearance using evaluated body mesh; do not move sword.
 if not airborne:
  vv=verts(bpy.data.objects['TITAN.body']);low=min(v.z for v in vv)
  if low<.002:
   dz=.002-low
   for side in 'lr':
    feet[side].z+=dz;solvefoot(side,feet[side])
 # Calibrated two-bone arms and wrist orientation, then native left IK follow.
 err={}
 for side in ['r','l']:
  a=b('upperarm_'+side);sg=1 if side=='l' else -1
  goal=desired[side] if side=='r' or two else world(a)+R*(sg*.26)+F*.22-Z*.65
  pole=world(a)+R*(sg*.31)-F*.53+Z*(.22*high-.34*(1-high))
  err[side]=arm_to(side,goal,pole)
  if side=='r' or two:wrist_orient(side,desired_q[side])
 if not held and max(err.values())>.018:
  # Free-swing reach correction; exact anchored frames are never translated.
  for it in range(3):
   shift=world(b('hand_r'))-desired['r']
   if shift.length<.012:break
   center+=shift
   for side in 'rl':desired[side]+=shift
   for side in ['r','l']:
    if side=='l' and not two:continue
    a=b('upperarm_'+side);sg=1 if side=='l' else -1
    pole=world(a)+R*(sg*.31)-F*.53+Z*(.22*high-.34*(1-high))
    err[side]=arm_to(side,desired[side],pole);wrist_orient(side,desired_q[side])
 if two:
  # Calibrated native CTRL_Grip_L follows right hand. Goal matrix is expressed in pose space.
  p=r.pose.bones['CTRL_Grip_L'];W=Matrix.Translation(desired['l'])@desired_q['l'].to_matrix().to_4x4()@Matrix.Scale(r.matrix_world.to_scale().x,4)
  p.matrix=r.matrix_world.inverted()@W;up();r['TwoHandGrip']=1.;r.update_tag();up()
 capfit(high)
 # Native right-hand Child Of retained. Compute input basis for desired world matrix, given the
 # linked rig's existing inverse; updateable mesh and armature remain linked.
 W=Matrix.Translation(center)@q.to_matrix().to_4x4()@Matrix.Scale(sword_scale,4)
 co.influence=0;up()
 A=r.matrix_world@b('hand_r').matrix
 sw.matrix_basis=orig_inv.inverted()@A.inverted()@W;co.influence=1;up()
 # Avoid any reliance on an assumed Child Of convention. Correct its residual if present.
 for it in range(2):
  if (sw.matrix_world.translation-center).length<.0002:break
  actual=sw.matrix_world.copy();B=sw.matrix_basis.copy()
  sw.matrix_basis=B@actual.inverted()@W;up()
 r['JawOpen']=.18+.48*w if f<1264 else .10+.35*high
 r['FaceBrow']=.62+.18*w;r['Smirk']=.12 if f<1264 else .25
 r['Blink']=max(0,1-abs(f-1306)/2)
 r.update_tag();sw['GripMode']=1 if two else 0
 key(root,f);key(sw,f)
 for p in bones:key(p,f)
 for p in ['TwoHandGrip','JawOpen','FaceBrow','Smirk','Blink']:r.keyframe_insert('["'+p+'"]',frame=f)
 sw.keyframe_insert('["GripMode"]',frame=f)
 up()
 # Current physical blade contact point (same old anchor) measured on evaluated meshes.
 dct={'shot':shot,'held':held,'two_hand':two,'old_anchor':list(tip),'desired_sword_center':list(center),'actual_sword_center':list(sw.matrix_world.translation),
 'sword_transform_error_m':(sw.matrix_world.translation-center).length,'wrist_error_m':{side:(world(b('hand_'+side))-desired[side]).length for side in ('rl' if two else 'r')},
 'root':list(root.location),'pelvis':list(world(b('pelvis'))),'head':list(world(b('head'))),'foot_residual_m':{side:(world(b('foot_'+side))-feet[side]).length for side in 'lr'}}
 if held:
  dct['contact_vertex_error_m']=(sw.matrix_world@(support_local/sword_scale)-tip).length
 receipts[f]=dct
 if f%30==0:print('RETARGET',f,'wrist',dct['wrist_error_m'],'sw',dct['sword_transform_error_m'],flush=True)
s.frame_set(1052);up();bpy.context.preferences.filepaths.save_version=0;s.render.filepath=str(O/'frames/f')
bpy.ops.wm.save_as_mainfile(filepath=str(O/('pose-trial.blend' if '--samples' in sys.argv else 'SHIELD-r3-pose.blend')))
(O/('trial_receipt.json' if '--samples' in sys.argv else 'retarget_receipt.json')).write_text(json.dumps({'nominal_height_m':3.6*factor,'hero_height_m':1.40165,'height_ratio':2.3,'sword_length_m':4.00799*sword_scale,'source_link':r.data.library.filepath,'frames':receipts},indent=1))
print('RETARGET_DONE',len(receipts),flush=True)
