import bpy, math, json, random, sys, os, hashlib
import numpy as np
from pathlib import Path
from mathutils import Vector as V, Matrix as M, Quaternion as Q
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
W=Path.cwd();s=bpy.context.scene;O=bpy.data.objects
L=(W/'../../TITAN/round2/TITAN_rigged.blend').resolve()
names=json.loads((W/'witness/link_names.json').read_text())['names'];names=[n for n in names if n!='Icosphere']
col=bpy.data.collections.new('R3 TITAN library assembly');s.collection.children.link(col)
with bpy.data.libraries.load(str(L),link=True) as (src,dst):
 assert all(n in src.objects for n in names);dst.objects=names
for o in dst.objects:col.objects.link(o)
def U():bpy.context.view_layer.update()
U()
linkedroot=next(o for o in col.objects if o.name=='TITAN_ROOT')
root=linkedroot.override_hierarchy_create(s,bpy.context.view_layer,do_fully_editable=True);U()
over={o.override_library.reference.name:o for o in list(col.objects) if o.override_library}
assert 'TITAN_RIG' in over and 'TITAN_SWORD_GRIP' in over
# scene link only override objects; original references retained as library IDs.
for o in list(col.objects):
 if o.library:col.objects.unlink(o)
root=over['TITAN_ROOT'];arm=over['TITAN_RIG'];sword=over['TITAN_SWORD_GRIP']
if 'Icosphere' in over:over['Icosphere'].hide_render=True;over['Icosphere'].hide_set(True)
assert sword.constraints[0].target==arm
U()
body=[over[n] for n in json.loads((W/'witness/link_names.json').read_text())['body_meshes'] if n!='Icosphere']
steel=[over[n] for n in ['Line001_Sable_0','Line003_Sable_0']]
all_sword=[over[n] for n in json.loads((W/'witness/link_names.json').read_text())['sword_meshes']]
gripmesh=over['Cylinder001_Empunadura_0'];co=sword.constraints[0]
print('LINK',len(over),'scene objects',len(col.objects),'armature link',arm.data.library.filepath if arm.data.library else None,'mesh link',body[0].data.library.filepath if body[0].data.library else None,flush=True)
hero=O['SB_ELDREDA'];hm=O['艾尔妲_mesh'];hw=O['武器_mesh'];hp=O['SB_ELDREDA_PROP']
old=json.loads((W.parent/'round2/witness/geometry.json').read_text());rows0=old['rows'];tipidx=old['tip_index']
base=json.loads((W.parent/'round2/witness/independent_geometry.json').read_text())['rows'];base={int(q['f']):q for q in base if q['f']%1==0}
targets=json.loads((W.parent/'round2/reference/targets6.json').read_text())
def curve(f,ps,sm=True):
 if f<=ps[0][0]:return ps[0][1]
 for (a,x),(b,y) in zip(ps,ps[1:]):
  if f<=b:
   t=(f-a)/(b-a);t=t*t*(3-2*t) if sm else t
   return x+(y-x)*t
 return ps[-1][1]
def bone(n):return next(b for b in arm.pose.bones if b.name==n or b.name.startswith(n+'_'))
def wp(b):return arm.matrix_world@b.head
def key(o,f,props):
 for p in props:o.keyframe_insert(data_path=p,frame=f)
def rot(p,axis,deg):
 p.rotation_mode='QUATERNION';p.rotation_quaternion=Q(p.bone.matrix_local.to_3x3().inverted()@V(axis),math.radians(deg));U()
def move(p,xyz):p.location=p.bone.matrix_local.to_3x3().inverted()@V(xyz);U()
def set_dir(p,ch,direction):
 d=ch.head-p.head;direction=V(direction)
 if d.length<1e-8 or direction.length<1e-8:return
 q=d.normalized().rotation_difference(direction.normalized());m=p.matrix.copy();p.matrix=M.Translation(p.head)@q.to_matrix().to_4x4()@M.Translation(-p.head)@m;U()
def arm_to(side,target,pole):
 u,l,h=[bone(x+'_'+side) for x in ('upperarm','lowerarm','hand')]
 a=u.head.copy();q=V(target);d=q-a;L1=(l.head-a).length;L2=(h.head-l.head).length
 n=d.normalized();D=min(d.length,L1+L2-.01);D=max(D,abs(L1-L2)+.01)
 pp=V(pole)-a;perp=pp-n*pp.dot(n)
 if perp.length<.001:perp=V((0,1,0))-n*n.y
 perp.normalize();x=(L1*L1-L2*L2+D*D)/(2*D);y=math.sqrt(max(0,L1*L1-x*x));el=a+n*x+perp*y
 set_dir(u,l,el-a);set_dir(l,h,a+n*D-l.head);return (h.head-q).length
def set_control(name,world):
 p=bone(name);m=p.matrix.copy();m.translation=arm.matrix_world.inverted()@V(world);p.matrix=m;U()
def verts(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());return [e.matrix_world@v.co for v in e.data.vertices]
def geom(o,mat=None):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.data;m.calc_loop_triangles();v=[e.matrix_world@x.co for x in m.vertices]
 t=[tuple(x.vertices) for x in m.loop_triangles if mat is None or m.polygons[x.polygon_index].material_index==mat]
 return v,BVHTree.FromPolygons(v,t,all_triangles=True)
def collect_points(objs):return [p for o in objs for p in verts(o)]
# Native right wrist-to-sword relation; keep original Child-Of and inverse,
# including inherited scale. Build dual-hand offset by moving left wrist to other half.
H0=arm.matrix_world@bone('hand_r').matrix;S0=sword.matrix_world.copy();K=H0.inverted()@S0
print('K',list(map(list,K)),flush=True)
saved_fingers={p.name:p.matrix_basis.copy() for p in arm.pose.bones if any(n in p.name for n in ('index_','middle_','ring_','pinky_','thumb_','metacarpal_'))}
# Rest palm centers from native mesh. Copy the calculation, not the data.
handmesh={'r':over['TITAN.body'],'l':over['TITAN.left_bare_forearm']};handlocal={}
for side in 'rl':
 h=bone('hand_'+side);get=lambda n:bone(n+'_'+side)
 hh=h.bone.head_local;ix=get('index_01').bone.head_local;pk=get('pinky_01').bone.head_local;mi=get('middle_01').bone.head_local
 A=(ix-pk).normalized();B=mi-hh;B=(B-A*B.dot(A)).normalized();C=A.cross(B).normalized();N=C*(1 if side=='r' else -1)
 obj=handmesh[side];pts=[]
 for v in obj.data.vertices:
  gs=[(obj.vertex_groups[g.group].name,g.weight) for g in v.groups]
  if sum(w for n,w in gs if n.startswith('hand_'+side+'_') or ('metacarpal_'+side+'_') in n)>.65:
   p=arm.matrix_world.inverted()@(obj.matrix_world@v.co)-hh;pts.append((p.dot(A),p.dot(B),p.dot(N)))
 ps=np.array(pts);amid=float((np.quantile(ps[:,0],.2)+np.quantile(ps[:,0],.8))/2);bmid=(mi-hh).dot(B)-1
 win=ps[(abs(ps[:,1]-bmid)<4.5)&(abs(ps[:,0]-amid)<6)]
 if not len(win):win=ps
 surf=float(np.quantile(win[:,2],.85));center=hh+A*amid+B*bmid+N*(surf+(2.3 if side=='r' else 1.90))
 handlocal[side]=(h.bone.matrix_local.inverted()@center,A,B,C,N)
def palm(side):return arm.matrix_world@bone('hand_'+side).matrix@handlocal[side][0]
def orient_hand(side,axis):
 h=bone('hand_'+side);_,A,B,C,N=handlocal[side]
 R=h.matrix.to_3x3()@h.bone.matrix_local.to_3x3().inverted()
 A0=(R@A).normalized();B0=R@B;B0=(B0-A0*B0.dot(A0)).normalized();C0=A0.cross(B0).normalized()
 wa=(arm.matrix_world.to_3x3().inverted()@V(axis)).normalized()
 wb=h.head-bone('lowerarm_'+side).head;wb=wb-wa*wb.dot(wa)
 if wb.length<.01:wb=V((1,0,0))-wa*wa.x
 wb.normalize();wc=wa.cross(wb).normalized()
 delta=M((wa,wb,wc)).transposed()@M((A0,B0,C0)).transposed().inverted()
 h.matrix=M.Translation(h.head)@delta.to_4x4()@M.Translation(-h.head)@h.matrix;U()
 return wa,wb,wc*(1 if side=='r' else -1)
def grip_hand(side,axis):
 get=lambda n:bone(n+'_'+side)
 for name in ('index','middle','ring','pinky','thumb'):
  for k in (1,2,3):get(f'{name}_{k:02d}').matrix_basis=M.Identity(4)
 U();wa,wb,wn=orient_hand(side,axis);center=arm.matrix_world.inverted()@palm(side)
 for name in ('index','middle','ring','pinky'):
  for k in (1,2):
   p=get(f'{name}_{k:02d}');ch=get(f'{name}_{k+1:02d}')
   rr=p.head-center;rr-=wa*rr.dot(wa);rb=rr.dot(wb);rn=rr.dot(wn);tan=(-rn*wb+rb*wn)
   if tan.length<.001:tan=wn if k==1 else -wb
   rad=rr.normalized() if rr.length else wb
   set_dir(p,ch,tan.normalized()-rad*max(-.2,min(1.6,(rr.length-3.5)/1.8)))
  p=get(f'{name}_03');prev=get(f'{name}_02');rr=p.head-center;rr-=wa*rr.dot(wa);tan=-rr.dot(wn)*wb+rr.dot(wb)*wn
  rest=(p.bone.head_local-prev.bone.head_local).normalized();d=(p.matrix.to_3x3()@p.bone.matrix_local.to_3x3().inverted()@rest).normalized()
  tan=(tan.normalized()-rr.normalized()*.70).normalized() if tan.length>.001 and rr.length>.001 else -wb
  q=d.rotation_difference(tan);p.matrix=M.Translation(p.head)@q.to_matrix().to_4x4()@M.Translation(-p.head)@p.matrix;U()
 for k in (1,2):
  p=get(f'thumb_{k:02d}');ch=get(f'thumb_{k+1:02d}');rr=p.head-center;rad=rr-wa*rr.dot(wa);g=center+rad.normalized()*4-wa*1.2 if rad.length>.001 else center
  set_dir(p,ch,g-p.head)
# Measure neutral sizes from unposed native rest mesh points (world at imported scale).
hp0=[hm.matrix_world@v.co for v in hm.data.vertices];hh=max(x.z for x in hp0)-min(x.z for x in hp0)
restpts=[o.matrix_world@v.co for o in body for v in o.data.vertices];th=max(x.z for x in restpts)-min(x.z for x in restpts)
factor=2.30*hh/th;scale0=root.scale.x
print('HEIGHT',hh,th,factor,hh*2.3,flush=True)
root.rotation_mode='QUATERNION';root.scale=(scale0*factor,)*3
root.rotation_quaternion=Q((0,0,1),-math.pi/2);U()
# Sword local surface point selected on lower blade, at Y=-0.62 along native sword Y.
# Use native local triangles, not imaginary plane.
v=[];tri=[]
for ob in steel:
 off=len(v);v += [x.co.copy() for x in ob.data.vertices];ob.data.calc_loop_triangles()
 tri += [tuple(off+i for i in t.vertices) for t in ob.data.loop_triangles]
tree=BVHTree.FromPolygons(v,tri,all_triangles=True)
cp=None
for y in [-.62,-.70,-.80,-.52,-.95]:
 for z in [0,-.04,.04,-.08,.08]:
  q,n,i,dist=tree.ray_cast(V((-2,y,z)),V((1,0,0)))
  if q is not None:
   if cp is None or abs(q.y+.62)+abs(q.z)*.3<abs(cp.y+.62)+abs(cp.z)*.3:cp=q
assert cp is not None
minx=min(x.x for x in v);print('SWORD_POINT',list(cp),'minx',minx,flush=True)
# Rest sole ID sets from actual native weighted boot mesh.
mb=over['TITAN.body'];feet={}
for side in 'lr':
 p=[]
 for ve in mb.data.vertices:
  w=sum(g.weight for g in ve.groups if mb.vertex_groups[g.group].name.startswith(('foot_'+side+'_','ball_'+side+'_')))
  if w>.45:p.append((ve.index,(mb.matrix_world@ve.co).z))
 mn=min(z for i,z in p);feet[side]=[i for i,z in p if z<mn+.085*factor]
print('SOLE_IDS',[(k,len(v)) for k,v in feet.items()],flush=True)
def sole(side):
 e=mb.evaluated_get(bpy.context.evaluated_depsgraph_get());p=[e.matrix_world@e.data.vertices[i].co for i in feet[side]]
 return min(q.z for q in p),sum(p,V())/len(p)
# Fix foot orientation in armature-space with the native rest orientation; then solve evaluated sole.
def foot_orientation(side,pitch=0):
 pb=bone('foot_'+side);m=(Q((1,0,0),pitch).to_matrix()@pb.bone.matrix_local.to_3x3()).to_4x4();m.translation=pb.head;pb.matrix=m;U()
def solvefoot(side,target,gap,anchor=None,pitch=0):
 t=V(target);best=None
 for _ in range(7):
  set_control('CTRL_Foot_IK.'+side.upper(),t);foot_orientation(side,pitch)
  g,c=sole(side);err=gap-g;dx=anchor.x-c.x if anchor is not None else 0;dy=anchor.y-c.y if anchor is not None else 0
  val=abs(err)+math.hypot(dx,dy)
  if best is None or val<best[0]:best=(val,t.copy())
  if abs(err)<.0018 and math.hypot(dx,dy)<.002:break
  t+=V((max(-.10,min(.10,dx)),max(-.10,min(.10,dy)),max(-.12,min(.12,err))))
  t.z=max(-.30,min(1.4,t.z))
 set_control('CTRL_Foot_IK.'+side.upper(),best[1]);foot_orientation(side,pitch);return sole(side)
# Cache target trajectory from the immutable original R2 hero. All source imagery excluded.
goals={}
for f in range(487,730):
 s.frame_set(f);U()
 ev=hw.evaluated_get(bpy.context.evaluated_depsgraph_get());tip=ev.matrix_world@ev.data.vertices[tipidx].co
 maxx=max((ev.matrix_world@ve.co).x for ve in ev.data.vertices if abs(ve.co.x-.824)<.17)
 # actual tilt about X; +Y blade axis rising toward +Y screen-left.
 angle=curve(f,[(487,42),(562,48),(587,43),(602,38),(607,42),(609,42),(665,45),(676,54),(696,39),(729,41)])
 q=Q((1,0,0),math.radians(angle));S=q.to_matrix().to_4x4()@M.Scale(factor,4)
 if 607<=f<=665:
  goal=V((maxx+.002+(cp.x-minx)*factor,tip.y,tip.z))
 elif 602<=f<=606:
  goal=V((maxx+.002+(cp.x-minx)*factor+.4*(607-f),tip.y,tip.z))
 elif f<602:
  bx=base[f]['boss_root'][0]
  goal=V((max(maxx+.10,bx-1.02),tip.y if f>=588 else -.08,curve(f,[(487,1.68),(588,1.62),(601,1.58)])))
 else:
  # actual retreat: shorter than R2 so the new tall actor remains present in frame.
  sx=curve(f,[(666,.14),(670,.38),(676,.71),(690,.99),(707,1.05),(729,1.08)])
  goal=V((max(maxx+.12,sx),tip.y,curve(f,[(666,1.58),(676,1.75),(690,1.68),(729,1.70)])))
 S.translation=goal-S.to_3x3()@cp
 goals[f]={'S':S,'tip':tip,'maxx':maxx,'goal':goal}
# root initial stance relative to sword grip; arm reach solver may adjust.
def rootx(f):return goals[int(f)]['S'].translation.x+curve(f,[(487,1.05),(588,1.12),(607,1.00),(665,1.02),(676,1.10),(729,1.04)])
# Stance intervals planned around midpoint of root trajectory; fixed XY per stance.
# Anchor after attack and before recoil; alternate steps on approach.
schedules={'l':[(487,564),(576,587),(598,599),(607,669),(683,697),(711,729)],
           'r':[(487,574),(586,592),(601,603),(611,675),(690,710),(723,729)]}
# use right/left foot lateral offsets in actor's true facing coordinates.
def step_centers(side):
 out=[];sy=-1 if side=='l' else 1
 for a,b in schedules[side]:
  mid=(a+b)//2
  # standing legs slightly spread and staggered along fighting direction
  x=rootx(mid)+(-.26 if side=='l' else .24)
  # static pre-roll stance uses near f550 so any initial root change stays bounded
  if a==487:x=rootx(550)+(-.27 if side=='l' else .28)
  out.append((a,b,V((x,sy*.43,.26*factor))))
 return out
plant={k:step_centers(k) for k in 'lr'}
def footpath(side,f):
 q=plant[side]
 for i,(a,b,p) in enumerate(q):
  if a<=f<=b:return p.copy(),0,True,i
  if i+1<len(q) and b<f<q[i+1][0]:
   u=(f-b)/(q[i+1][0]-b);t=u*u*(3-2*u)
   return p.lerp(q[i+1][2],t),(.24 if f>=588 and f<615 else .14)*math.sin(math.pi*u)**1.4,False,i
 return q[-1][2].copy(),0,True,len(q)-1
# Crouch driven by anatomical height; keep elbows below shoulders, no overhead pose.
def reset_pose():
 arm['TwoHandGrip']=0.;arm.update_tag();U()
 for p in arm.pose.bones:
  if p.name not in ['CTRL_Grip_L'] and not any(k in p.name for k in ('C_jaw_','lip_corner_','eye_lid_','brow_mid_')):
   p.matrix_basis=M.Identity(4)
 U()
def fit_caps():
 for k in 'LR':
  si=k.lower();p=bone('CTRL_Armor.'+k);cl=bone('clavicle_'+si);up=bone('upperarm_'+si)
  dc=(cl.matrix.to_3x3()@cl.bone.matrix_local.to_3x3().inverted()).to_quaternion()
  du=(up.matrix.to_3x3()@up.bone.matrix_local.to_3x3().inverted()).to_quaternion()
  q=dc.slerp(du,.42)
  p.matrix=M.Translation(up.head)@q.to_matrix().to_4x4()@M.Translation(-p.bone.head_local)@p.bone.matrix_local
 U()
def setright(S):
 desired=arm.matrix_world.inverted()@S@K.inverted()
 u=bone('upperarm_r');h=bone('hand_r')
 er=arm_to('r',desired.translation,u.head+V((-45,5,-32)))
 # rotate only; wrist position remains connected, no stretching.
 m=desired.to_quaternion().to_matrix().to_4x4();m.translation=h.head;h.matrix=m;U()
 return er*arm.matrix_world.to_scale().x
def setleft(S,offset=-.24):
 # use shaft coordinate after actual R constraint evaluation, not requested transform
 goal=S@V((0,offset,0));ax=(S.to_3x3()@V((0,1,0))).normalized();u=bone('upperarm_l');h=bone('hand_l')
 for _ in range(4):
  delta=palm('l')-wp(h);arm_to('l',arm.matrix_world.inverted()@(goal-delta),u.head+V((45,5,-30)));orient_hand('l',ax)
 grip_hand('l',ax)
 # place source native left wrist controller; activate real built-in constraint.
 bone('CTRL_Grip_L').matrix=h.matrix.copy();U()
 arm['TwoHandGrip']=1.;arm.update_tag();U()
 return (palm('l')-goal).length
# source already has closed right finger pose; keep it while solving wrist from exact sword transform.
def right_fingers():
 for name,m in saved_fingers.items():
  if '_r_' in name:arm.pose.bones[name].matrix_basis=m
 U()
def pose(f,anchors):
 s.frame_set(f);U();g=goals[f];S=g['S'];reset_pose()
 load=curve(f,[(487,.32),(562,.32),(587,.34),(600,.65),(607,1),(609,1),(620,.92),(665,.90),(677,.44),(695,.24),(729,.18)])
 yaw=curve(f,[(487,-90),(587,-90),(607,-90),(665,-90),(690,-88),(729,-90)])
 root.rotation_quaternion=Q((0,0,1),math.radians(yaw))
 root.location=V((rootx(f),S.translation.y-.11,0));U()
 # hips lowered on contact, controlled lean distributed along spine. Scale already 2.3x.
 drop=curve(f,[(487,29),(562,29),(588,25),(600,33),(607,43),(609,43),(625,40),(665,40),(676,25),(690,16),(729,10)])
 move(bone('pelvis'),(0,8*load,-drop))
 rot(bone('pelvis'),(1,0,0),4+8*load)
 for j in range(1,6):rot(bone(f'spine_{j:02}'),(1,0,0),2.0+2.6*load)
 for side,sg in [('l',1),('r',-1)]:set_dir(bone('clavicle_'+side),bone('upperarm_'+side),(sg,-.38,.08))
 rot(bone('neck_01'),(1,0,0),-5-7*load);rot(bone('neck_02'),(1,0,0),-5)
 rot(bone('head'),(1,0,0),-2+3*load)
 # Ensure actual wrist target lies in arm's reachable shell. Root translations solve it,
 # not hand bone location. Offset max 0.45m z and .5m XY for natural stance.
 for it in range(8):
  desired=arm.matrix_world.inverted()@S@K.inverted();u=bone('upperarm_r');l=bone('lowerarm_r');h=bone('hand_r')
  delta=desired.translation-u.head;L=(l.head-u.head).length+(h.head-l.head).length
  if delta.length<L-2:break
  err=(delta.length-(L-3))*arm.matrix_world.to_scale().x
  direction=(arm.matrix_world.to_3x3()@delta).normalized()
  root.location+=V((direction.x*err*.92,direction.y*err*.92,0))
  # lower/raise pelvis in native bone space rather than lifting feet.
  pp=bone('pelvis');p=pp.location.copy();p+=pp.bone.matrix_local.to_3x3().inverted()@V((0,0,direction.z*err/arm.matrix_world.to_scale().x*.92));pp.location=p
  U()
 right_err=setright(S);right_fingers()
 # exact native Child-Of sword. Record matrix discrepancy separately.
 actual=sword.matrix_world.copy()
 # left grip throughout combat; before C left hand also holds in a low two-hand guard.
 left_err=setleft(actual)
 fit_caps()
 # Independent foot IK, with real outsole height/XY lock per plant interval.
 for side in 'lr':
  p,lift,stance,idx=footpath(side,f)
  # choose fixed support positions in world (no root-local sliding)
  anch=anchors.get((side,idx)) if stance else None
  if not stance:anch=None
  gap,center=solvefoot(side,p+V((0,0,lift)),.006+lift,anch,pitch=0)
  if stance and anch is None:anchors[(side,idx)]=center.copy()
 # face controls use source drivers
 arm['FaceBrow']=.50+.35*load;arm['JawOpen']=curve(f,[(487,.10),(588,.12),(607,.64),(609,.64),(620,.26),(665,.40),(676,.68),(729,.12)])
 arm['Smirk']=curve(f,[(487,.32),(587,.22),(607,.05),(665,.02),(729,.16)])
 arm['Blink']=max(0,1-abs(f-550)/2.5)*.85;arm.update_tag();U()
 return {'right_reach_m':right_err,'left_palm_goal_m':left_err,'root':list(root.location),'sword_goal_error_m':(sword.matrix_world.translation-S.translation).length,'root_scale':list(root.scale),'palmR_to_center_m':(palm('r')-sword.matrix_world.translation).length}
# Remove old placeholder geometry from the render and view. Never delete its source animation.
for o in list(O):
 if o.name.startswith('PLACEHOLDER '):o.hide_render=True;o.hide_set(True)
def read(f,detail=False):
 U();hpv,ht=geom(hw,0);tip=hpv[tipidx];bb=[geom(x) for x in steel]
 gap=min(t.find_nearest(tip)[3] for v,t in bb);bvh=sum(len(ht.overlap(t)) for v,t in bb)
 pp=collect_points(body);uv=[world_to_camera_view(s,s.camera,p) for p in pp[::10]];uv=[x for x in uv if x.z>.05]
 lo=max(0,min(1,min(x.y for x in uv))) if uv else 0;hi=max(0,min(1,max(x.y for x in uv))) if uv else 0
 out={'f':f,'gap':gap,'steel_pairs':bvh,'body_z':[min(x.z for x in pp),max(x.z for x in pp)],'boss_h':hi-lo,'tip':list(tip),'sword':list(sword.matrix_world.translation),'feet':{k:{'gap':sole(k)[0],'xy':list(sole(k)[1].xy),'stance':footpath(k,f)[2]} for k in 'lr'},'grip':{k: (palm(k)-sword.matrix_world@V((0,0 if k=='r' else -.24,0))).length for k in 'rl'}}
 if detail:
  heroV,heroT=geom(hm);bt=[geom(o)[1] for o in body];out['hero_boss']=sum(len(heroT.overlap(t)) for t in bt);out['weapon_boss']=sum(len(ht.overlap(t)) for t in bt);out['hero_steel']=sum(len(heroT.overlap(t)) for v,t in bb)
 return out
# choose pilot frames; independent render only after metrics.
mode=os.environ.get('R3_MODE','pilot');fs=[559,588,603,607,609,625,685,729] if mode=='pilot' else list(range(487,730))
anchors={};rows=[]
for f in fs:
 a=pose(f,anchors);r=read(f,mode=='pilot');r.update(a);rows.append(r)
 if mode=='pilot' or f%12==7 or f==607:print('POSE',json.dumps(r),flush=True)
 if mode!='pilot':
  key(root,f,('location','rotation_quaternion','scale'))
  for p in arm.pose.bones:
   if p.name in ['CTRL_Grip_L'] or p.name.startswith(('CTRL_','pelvis_','spine_','neck_','head_','clavicle_','upperarm_','lowerarm_','hand_','foot_','index_','middle_','ring_','pinky_','thumb_','metacarpal_')):
    key(p,f,('location','rotation_quaternion','scale'))
  for k in ('FaceBrow','JawOpen','Smirk','Blink','TwoHandGrip'):arm.keyframe_insert(data_path='["'+k+'"]',frame=f)
if mode=='pilot':
 (W/'witness/pilot.json').write_text(json.dumps({'height_ratio':2.30,'factor':factor,'contact_local':list(cp),'rows':rows,'foot_ids':feet},indent=2))
else:
 for ac in bpy.data.actions:
  if ac.name not in ['TITAN_RIGAction','TITAN_ROOTAction'] and not ac.name.startswith('TITAN_'):continue
  for fc in ac.fcurves:
   for k in fc.keyframe_points:k.interpolation='LINEAR'
 (W/'witness/bake.json').write_text(json.dumps({'height_ratio':2.30,'factor':factor,'contact_local':list(cp),'rows':rows,'foot_ids':feet,'linked_file':str(L),'link_sha':hashlib.sha256(L.read_bytes()).hexdigest()},indent=2))
 s.frame_set(607);bpy.context.preferences.filepaths.save_version=0
 s.render.filepath=str(W/'render/f_');bpy.ops.wm.save_as_mainfile(filepath=str(W/'clash_R3_pose.blend'))

