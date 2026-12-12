import bpy,math,json
from pathlib import Path
from mathutils import Vector as V,Matrix as M,Quaternion as Q
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
W=Path.cwd();s=bpy.context.scene;O=bpy.data.objects
# Reuse pure math helpers from build, no scene loading/modification prefix.
code=(W/'src/build.py').read_text();exec(code[code.index('def U():'):code.index('# SHIELD base')])
D=json.loads((W/'witness/bake.json').read_text());prev=json.loads((W/'witness/verify.json').read_text());R={x['f']:x for x in prev['rows']}
ov={o.override_library.reference.name:o for o in s.objects if o.override_library}
ta=ov['TITAN_RIG'];root=ov['TITAN_ROOT'];sw=ov['TITAN_SWORD_GRIP'];tm=ov['TITAN.body'];tface=ov['TITAN.face']
body=[o for o in root.children_recursive if o.type=='MESH' and o.name.startswith('TITAN.') and not o.hide_render]
allsteel=[o for o in sw.children_recursive if o.type=='MESH' and not o.hide_render];steel=[o for o in allsteel if 'Sable' in o.name or 'Cobertor' in o.name]
def tb(n):return next(p for p in ta.pose.bones if p.name==n or p.name.startswith(n+'_'))
def tp(n):return ta.matrix_world@tb(n).head
hero=O['SB_LINDVERNE'];ha=O['林德薇恩_arm'];hm=O['林德薇恩_mesh'];hw=O['武器_mesh.001'];hp=O['SB_LINDVERNE_PROP'];rs=O['SEG2 LIND right wrist socket'];driver=O['SEG2 LIND sword right grip driver']
P=Path.home()/'Desktop/workdir/video-replica-BV1cQCMzXET6/assets/sunbringer'
hb={k:ha.pose.bones[v['bone']] for k,v in json.loads((P/'lindverne/axes.json').read_text())['axes'].items()}
dr=O['SB_DRACAENE'];dm=O['德蕾琪娜_mesh'];da=O['德蕾琪娜_arm'];db={k:da.pose.bones[v['bone']] for k,v in json.loads((P/'dracaene/axes.json').read_text())['axes'].items()}
# Correct native right arm with actual two bone lengths, not constrained hand head.
# Try several anatomical elbow planes; sword & wrist target remain unchanged.
def hsolve(goal,pole):
 u,l,h=[hb[n+'.R'] for n in ['upper_arm','forearm','hand']]
 p=ha.matrix_world@u.head
 el,end=joint(p,goal,u.bone.length,l.bone.length,pole)
 aim(ha,u,el-p);aim(ha,l,end-ha.matrix_world@l.head);U()
 return (ha.matrix_world@l.tail-ha.matrix_world@h.head).length
def hero_coll():
 w,bt=geom(hw);v,ht=geom(hm)
 e=hw.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.data;m.calc_loop_triangles()
 tris=[tuple(t.vertices) for t in m.loop_triangles];inv=hp.matrix_world.inverted();pairs=bt.overlap(ht)
 # Blade zone starts well beyond grip x=-0.2. Exclude handle/intentional hand contact.
 blade=sum(all((inv@w[k]).x<-.28 for k in tris[i]) for i,j in pairs)
 far=sum((sum((w[k] for k in tris[i]),V())/3-(hp.matrix_world@V(D['socket']))).length>.13 for i,j in pairs)
 return blade,far
hrep=[]
for f in range(730,836):
 at(f);u,l=[hb[n+'.R'] for n in ['upper_arm','forearm']];base={p.name:p.matrix_basis.copy() for p in [u,l]};goal=rs.matrix_world.translation.copy();sh=ha.matrix_world@u.head;axis=(goal-sh).normalized();p0=sh+V((-.40,-.10,-.45))
 best=None
 for deg in [0,45,-45,90,-90,135,-135,180]:
  for p in [u,l]:p.matrix_basis=base[p.name]
  U();e=hsolve(goal,sh+Q(axis,math.radians(deg))@(p0-sh));b,far=hero_coll();score=b*10+far*.12+e*30000+abs(deg)*.015
  if best is None or score<best[0]:best=(score,deg,b,far,e,{p.name:p.matrix_basis.copy() for p in [u,l]})
  if b==0 and e<.002 and far<40:break
 _,deg,b,far,e,bb=best
 for p in [u,l]:p.matrix_basis=bb[p.name];key(p,f,('location','rotation_quaternion','rotation_euler'))
 U();hrep.append({'f':f,'elbow_deg':deg,'wrist_chain_m':e,'blade_self_pairs':b,'outside_handle_pairs':far})
 if f%12==10 or f in D['contacts']:print('HERO FIX',hrep[-1],flush=True)
(W/'witness/hero_repair.json').write_text(json.dumps(hrep,indent=2))
# Titan sword position/arm, solve actual linked native weapon; anchor contact unchanged.
at(990);S990=sw.matrix_world.copy();K=(ta.matrix_world@tb('hand_r').matrix).inverted()@S990;scale=S990.to_scale().x
t990={p.name:p.matrix_basis.copy() for p in ta.pose.bones};root990=root.location.copy();tf={k:tp('CTRL_Foot_IK.'+k.upper()) for k in 'lr'}
cam=O['B00'];cam990=cam.matrix_world.copy()
def capfit(k):
 p=tb('CTRL_Armor.'+k.upper());c=tb('clavicle_'+k);u=tb('upperarm_'+k);dc=(c.matrix.to_3x3()@c.bone.matrix_local.to_3x3().inverted()).to_quaternion();du=(u.matrix.to_3x3()@u.bone.matrix_local.to_3x3().inverted()).to_quaternion();q=dc.slerp(du,.42);p.matrix=M.Translation(u.head)@q.to_matrix().to_4x4()@M.Translation(-p.bone.head_local)@p.bone.matrix_local;U()
def tsolve(S,ang):
 u,l,h=[tb(n+'_r') for n in ['upperarm','lowerarm','hand']]
 desired=ta.matrix_world.inverted()@S@K.inverted();goal=ta.matrix_world@desired.translation;sh=ta.matrix_world@u.head;axis=(goal-sh).normalized();pole=sh+V((-.6,.20,-.55));pole=sh+Q(axis,math.radians(ang))@(pole-sh)
 err=arm_to(ta,u,l,h,goal,pole);m=desired.to_quaternion().to_matrix().to_4x4();m.translation=h.head;h.matrix=m;U();capfit('r')
 return err
# Existing B00 upper pose f990 already passed SHIELD blade/body. Preserve pose,
# retain continuous leg motion and native right-wrist link. Replan faster alternating plants.
trows=[]
for f in range(955,990):
 at(f)
 v=smooth((f-981)/8)
 for n in ['pelvis','spine_01','spine_02','spine_03','spine_04','spine_05','neck_01','neck_02','head','clavicle_r','upperarm_r','lowerarm_r','hand_r','clavicle_l','upperarm_l','lowerarm_l','hand_l','CTRL_Armor.R','CTRL_Armor.L']:
  p=tb(n);p.matrix_basis=t990[p.name]
  key(p,f,('location','rotation_quaternion','scale'))
 U()
 if f<985:
  # Short 4-frame alternating support; plant at the center of the interval.
  for k,off in [('r',0),('l',4)]:
   n=f-955+off;i=n//8;u=n%8;start=955+i*8-off
   def root_at(ff):return V(R[max(955,min(989,int(ff)))]['titan_root'])
   target=root_at(start+1.5);old=root_at(start-6.5)
   target.x=.3712 if k=='l' else -.3712;old.x=target.x;target.z=.28;old.z=.28
   if u<4:goal=target.copy();lift=0;stance=True;anchor=target.copy()
   else:
    nx=root_at(start+9.5);nx.x=target.x;nx.z=.28;w=(u-3)/5;goal=target.lerp(nx,smooth(w));lift=.21*math.sin(math.pi*w);anchor=None;stance=False
   p=tb('CTRL_Foot_IK.'+k.upper());foot=tb('foot_'+k)
   g,c=solvefoot(ta,tm,p,D['titan_sole_ids'][k],goal+V((0,0,lift)),lift,anchor,foot)
   key(p,f,('location','rotation_quaternion','scale'));key(foot,f,('location','rotation_quaternion','scale'))
   D['rows'][f-730]['titan_feet'][k]={'gap':g,'xy':list(c.xy),'stance':stance}
 else:
  for k in 'lr':
   p=tb('CTRL_Foot_IK.'+k.upper());foot=tb('foot_'+k);p.matrix_basis=p.matrix_basis.lerp(t990[p.name],v);foot.matrix_basis=foot.matrix_basis.lerp(t990[foot.name],v)
   key(p,f,('location','rotation_quaternion','scale'));key(foot,f,('location','rotation_quaternion','scale'));U();g,c=sole(tm,D['titan_sole_ids'][k]);D['rows'][f-730]['titan_feet'][k]={'gap':g,'xy':list(c.xy),'stance':False}
 # Preserve exact root and relative frame 989. B00 camera height/framing early, then blend to f990.
 if f<985:
  p=tp('head');cam.location=V(R[f]['camera_matrix'][i][3] for i in range(3));orig=M(R[f]['camera_matrix']).to_quaternion();q=(p+V((0,0,-.12))-cam.location).to_track_quat('-Z','Y');w=1-smooth((f-976)/9);cam.rotation_quaternion=orig.slerp(q,.75*w);key(cam,f,('rotation_quaternion',))
 # At 989 bone pose and camera from original remain exact.
# fix gap and camera during reaction close, keep contact frames unchanged.
# Check blade occludes face using ray from camera; target sword lower/outside during f796–835.
pbs=[tb(n) for n in ['upperarm_r','lowerarm_r','hand_r','CTRL_Armor.R']]
def sword_trial(S,deg,base,face_check):
 for p in pbs:p.matrix_basis=base[p.name]
 U();err=tsolve(S,deg);wv,st=geom(steel);bv,bt=geom(body);own=len(st.overlap(bt));minz=min(p.z for p in wv);distance=(sw.matrix_world.translation-S.translation).length
 cross=0
 if not hm.hide_render:cross=len(st.overlap(geom(hw)[1]))+len(st.overlap(geom(hm)[1]))
 face_hit=0
 if face_check:
  pt=tp('head')+V((0,-.10,.16));delta=pt-s.camera.matrix_world.translation
  q,n,i,d=st.ray_cast(s.camera.matrix_world.translation,delta.normalized(),delta.length)
  face_hit=int(q is not None)
 return own,cross,minz,distance,face_hit,{p.name:p.matrix_basis.copy() for p in pbs}
bad=set(prev['summary']['titan_own_steel_pairs']['frames'])|set(range(796,836))
bad={f for f in bad if f<955 and f not in D['contacts']}
for f in sorted(bad):
 at(f);S0=sw.matrix_world.copy();base={p.name:p.matrix_basis.copy() for p in pbs};best=None
 # For reaction close use a relaxed low-side sword posture, retaining beat oscillation.
 opts=[(0,0,0,0,0)]
 if 796<=f<=835:
  opts += [(0,-.12,-.30,0,d) for d in [0,60,-60,120]]
  opts += [(0,-.22,-.45,0,d) for d in [0,60,-60]]
 for angle in [-25,-15,15,25,40,-40]:
  for deg in [0,60,-60,120,-120]:
   opts.append((angle,-.08,-.16 if 796<=f<=835 else 0,0,deg))
 for ang,dy,dz,dx,deg in opts:
  S=(Q((0,1,0),math.radians(ang)).to_matrix().to_4x4()@S0.to_quaternion().to_matrix().to_4x4())@M.Scale(scale,4)
  S.translation=S0.translation+V((dx,dy,dz))
  n,c,z,e,fh,mat=sword_trial(S,deg,base,796<=f<=835)
  score=n*3+c*100+max(0,.02-z)*50000+e*10000+fh*180+abs(ang)*.15+abs(dz)*20+abs(dy)*20+abs(deg)*.012
  if best is None or score<best[0]:best=(score,n,c,z,e,fh,mat,ang,dy,dz,deg)
  if n==0 and c==0 and z>.015 and e<.003 and fh==0:break
 _,n,c,z,e,fh,mat,ang,dy,dz,deg=best
 for p in pbs:p.matrix_basis=mat[p.name];key(p,f,('location','rotation_quaternion','scale'))
 U();trows.append({'f':f,'own_steel_pairs':n,'cross_pairs':c,'min_z':z,'wrist_goal_error':e,'face_ray_hit':fh,'rotation':ang,'shift':[dy,dz],'elbow':deg})
 if f%5==0:print('TITAN FIX',trows[-1],flush=True)
(W/'witness/titan_repair.json').write_text(json.dumps(trows,indent=2))
# f777 prior toe/body clipping from knee over-flex: correct by rotating the
# offending foot/leg only; keep sword target and root fixed. Use actual sole gap.
at(777)
for k in 'lr':
 p=tb('CTRL_Foot_IK.'+k.upper());foot=tb('foot_'+k);ids=D['titan_sole_ids'][k]
 gap,c=sole(tm,ids);p0=tp('CTRL_Foot_IK.'+k.upper())
 if min(v.z for v in verts(tm))<0:
  target=p0+V((0,0,.024));set_target(ta,p,target)
  key(p,777,('location','rotation_quaternion','scale'));U()
# Camera framing: reverse first shot direction so Lind enters left and Titan is right.
def set_uv(c,p,u,v):
 for _ in range(6):
  U();q=world_to_camera_view(s,c,p);ex=q.x-u;ey=1-q.y-v
  if abs(ex)+abs(ey)<.0001:break
  c.rotation_quaternion=c.rotation_quaternion@Q((0,1,0),-math.atan(ex*36/c.data.lens))@Q((1,0,0),-math.atan(ey*36/c.data.lens*9/16))
for f in range(730,761):
 at(f);c=s.camera;rel=c.location-hero.location;c.location.x=hero.location.x+abs(rel.x)*1.2
 head=ha.matrix_world@hb['head'].head
 c.rotation_quaternion=(head+V((0,0,-.30))-c.location).to_track_quat('-Z','Y');set_uv(c,head,cv(f,[(730,.23),(736,.32),(742,.45),(750,.55),(760,.52)]),cv(f,[(730,.22),(742,.21),(760,.21)]))
 key(c,f,('location','rotation_quaternion'))
# Long two-shot: choose camera and ground location from local pose anchors, not image planes.
# Keep camera mostly stationary; target Titan eye ~(.72,.23), small ally eye ~(.25,.39).
at(899);c=O['S25 exchange'];head=tp('head');c.location=V((-.85,root.location.y-4.0,.89));c.rotation_quaternion=(head-c.location).to_track_quat('-Z','Y');set_uv(c,head,.72,.23);U();fixed=c.matrix_world.copy()
p=da.matrix_world@db['head'].head;forward=c.matrix_world.to_quaternion()@V((0,0,-1));right=c.matrix_world.to_quaternion()@V((1,0,0));up=c.matrix_world.to_quaternion()@V((0,1,0))
ray=(forward+right*((.25-.5)*36/c.data.lens)+up*((.5-.39)*36/c.data.lens*9/16)).normalized()
if abs(ray.z)>.025:
 depth=(p.z-c.location.z)/ray.z
else:depth=3.5
depth=max(1.6,min(6.2,depth));dest=c.location+ray*depth
drpos=dr.location.copy()+V((dest.x-p.x,dest.y-p.y,0))
# root remains grounded. Native foot IK from already posed rig is relative, so translate whole hero.
print('DIALOGUE ALLY TARGET',list(drpos),'ray',list(ray),'head_z',p.z,'depth',depth,flush=True)
for f in range(852,955):
 at(f);dr.location=drpos;key(dr,f,('location',))
 c.location=fixed.translation;c.rotation_quaternion=fixed.to_quaternion();key(c,f,('location','rotation_quaternion'))
# Aftermath insert: frame an empty patch, preserve static background and color cue.
for f in range(836,852):
 at(f);c=s.camera;c.location=V((-4,-1,.52));c.rotation_quaternion=(V((-3,8,.72))-c.location).to_track_quat('-Z','Y');key(c,f,('location','rotation_quaternion'))
# clear action overshoots, retain original source keys at 990.
for ac in bpy.data.actions:
 if ac.library:continue
 for fc in ac.fcurves:
  for k in fc.keyframe_points:
   if 730<=k.co.x<990:k.interpolation='CONSTANT' if 'hide_render' in fc.data_path else 'LINEAR'
(W/'witness/bake.json').write_text(json.dumps(D,indent=2))
at(730);s.render.filepath=str(W/'render/f_');bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(W/'SEG2-final.blend'))
for f in [735,766,807,848,899,983]:
 at(f);s.render.filepath=str(W/'canary'/f'final_f{f:04}.png');bpy.ops.render.render(write_still=True)
print('FINAL CANARY',flush=True)

