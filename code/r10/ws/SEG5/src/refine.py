"""R2: helper visibility, native sword reorientation/arm solve, frame-specific staging."""
import bpy,math,json
import numpy as np
from mathutils import Vector as V,Quaternion as Q,Matrix as M
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view as uv
from pathlib import Path
O=Path(__file__).resolve().parents[1];s=bpy.context.scene;B=bpy.data.objects;R=math.radians;Z=V((0,0,1))
def U():bpy.context.view_layer.update()
def key(o,f,*ps):
 for p in ps:o.keyframe_insert(data_path=p,frame=f)
def clear(o):o.animation_data_clear()
def interp(n,points):
 if n<=points[0][0]:return points[0][1]
 for (a,v),(b,w) in zip(points,points[1:]):
  if n<=b:
   u=(n-a)/(b-a);u=u*u*(3-2*u);return v+(w-v)*u
 return points[-1][1]
la=B['林德薇恩_arm'];lr=B['SB_LINDVERNE'];lm=B['林德薇恩_mesh'];da=B['德蕾琪娜_arm'];dm=B['德蕾琪娜_mesh'];dr=B['SB_DRACAENE'];ea=B['艾尔妲_arm'];em=B['艾尔妲_mesh'];er=B['SB_ELDREDA']
ta=B['TITAN_RIG'];tr=B['TITAN_ROOT'];ts=B['TITAN_SWORD_GRIP'];pr=B['SB_LINDVERNE_PROP'];pm=B['武器_mesh'];driver=B['SEG5/L wrist socket'];fx=B['SEG5 spinning ring / sword-local']
# Never expose collision shape proxies; main actor meshes only.
for c in s.collection.children:
 if c.name.startswith('SUNBRINGER_') and not c.name.endswith('_PROP'):
  for ob in list(c.all_objects):
   if ob.type=='MESH' and ob not in (lm,dm,em):
    clear(ob);ob.hide_render=True;ob.hide_set(True)
# Verify source S6 character against horn/face identity: same mid-form horn ornaments as S1.
# S6 receives mid-form reaction, D remains a nonrendered native rig in scene.
for ob,rs in [(lm,[(2492,2887),(2888,2918)]),(dm,[]),(em,[(2919,2979)])]:
 clear(ob)
 for f in [2492,2536,2799,2888,2919]:
  ob.hide_render=not any(l<=f<=h for l,h in rs);key(ob,f,'hide_render')
def headpos(a):return sum((a.matrix_world@a.pose.bones[n].head for n in ('左目','右目')),V())*.5
def camkey(c,f,lens,loc,look,roll=0,shift=(0,0)):
 c.location=loc;c.rotation_mode='QUATERNION';c.rotation_quaternion=(V(look)-c.location).to_track_quat('-Z','Y')@Q((0,0,1),R(roll));c.data.lens=lens;c.data.shift_x=shift[0];c.data.shift_y=shift[1];key(c,f,'location','rotation_quaternion');key(c.data,f,'lens','shift_x','shift_y')
def facekey(c,a,f,lens,dist,dx,offset):
 s.frame_set(f);U();p=headpos(a);camkey(c,f,lens,p+V((dx,-dist,.035)),p+V(offset))
# Titan should not appear behind face closeups. Do not alter linked asset geometry.
for f in [2492,2535,2888,2918,2919,2979]:
 s.frame_set(f);tr.location=(80,-80,0);key(tr,f,'location')
# Camera focal plane align to native eyes, not neck bone.
c=B['S1 2492 determined face'];clear(c);clear(c.data)
for f,lens,dist,dx in [(2492,62,1.05,.09),(2528,62,1.02,.08),(2535,68,.63,.055)]:facekey(c,la,f,lens,dist,dx,(0,0,-.005))
# Retain native Lindverne rig, move to origin for S6 closeup, pose from f2516.
s.frame_set(2516);U();midpose={p.name:p.matrix_basis.copy() for p in la.pose.bones};lq=lr.rotation_quaternion.copy()
for f in [2888,2897,2904,2910,2918]:
 s.frame_set(f);lr.location=(0,0,0);lr.rotation_quaternion=lq;key(lr,f,'location','rotation_quaternion')
 for p in la.pose.bones:
  if p.name in midpose:p.matrix_basis=midpose[p.name]
 h=la.pose.bones['頭'];h.rotation_mode='QUATERNION';h.rotation_quaternion=h.rotation_quaternion@Q(h.bone.matrix_local.to_quaternion().inverted()@V((1,0,0)),R(interp(f,[(2888,6),(2897,1),(2904,-2),(2918,0)])))
 for n in ('頭','首','上半身','上半身2','下半身','右腕','右ひじ','左腕','左ひじ','右手首','左手首'):
  p=la.pose.bones.get(n)
  if p:p.rotation_mode='QUATERNION';key(p,f,'location','rotation_quaternion','scale')
 for n,v in [('まばたき',.7 if f==2897 else 0),('あ',0),('怒り目',.07)]:
  k=lm.data.shape_keys.key_blocks[n];k.value=v;key(k,f,'value')
s.frame_set(2919);lr.location=(80,-80,0);key(lr,2919,'location')
c=B['S6 2888 small reaction'];c.name='S6 2888 Lindverne reaction';clear(c);clear(c.data)
for f in [2888,2918]:facekey(c,la,f,55,1.24,.14,(0,0,-.10))
c=B['S7 2919 red collar reaction'];clear(c);clear(c.data)
for f in [2919,2979]:facekey(c,ea,f,55,1.38,.12,(0,0,-.12))
# Sword axis reorientation, preserving right-hand Child-Of and native geometry.
def bone(n):return next(p for p in ta.pose.bones if p.name.startswith(n+'_'))
def orient_hand(f,angle):
 h=bone('hand_r');m=h.matrix.copy();ax=ta.matrix_world.to_3x3().inverted()@V((1,0,0))
 q=Q(ax.normalized(),R(angle));h.matrix=M.Translation(h.head)@q.to_matrix().to_4x4()@M.Translation(-h.head)@m;U()
 h.rotation_mode='QUATERNION';key(h,f,'location','rotation_quaternion','scale')
# Cache preexisting Titan right hand matrix per frame before overwriting action.
anchors=[2536,2539,2542,2545,2548,2552,2556,2564,2576,2588,2600,2604,2605,2609,2612,2624,2640,2660,2684,2685,2696,2708,2720,2732,2744,2760,2780,2798]
hs={}
for f in anchors:
 s.frame_set(f);U();hs[f]=bone('hand_r').matrix_basis.copy()
# geometry functions from true evaluated meshes
def tree(objs):
 vv=[];tri=[]
 for o in objs:
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();off=len(vv);vv.extend(e.matrix_world@v.co for v in me.vertices);me.calc_loop_triangles();tri.extend(tuple(off+i for i in t.vertices) for t in me.loop_triangles);e.to_mesh_clear()
 return BVHTree.FromPolygons(vv,tri,all_triangles=True),vv
tblade=[o for o in ts.children_recursive if o.type=='MESH' and o.name.startswith('Line')]
tbody=[o for o in tr.children_recursive if o.type=='MESH' and (o.name in ('TITAN.body','TITAN.shell.Chest','TITAN.shell.Abdomen'))]
assert tblade and tbody
# Wrist goal via upper/forearm 2-link IK in world; preserve real bone lengths.
def aim(p,d):
 d=(la.matrix_world.to_3x3().inverted()@V(d)).normalized();old=(p.tail-p.head).normalized();mm=(old.rotation_difference(d).to_matrix()@p.matrix.to_3x3()).to_4x4();mm.translation=p.head;p.matrix=mm;U()
u=la.pose.bones['右腕'];l=la.pose.bones['右ひじ'];h=la.pose.bones['右手首']
def w(p):return la.matrix_world@p.head
def armgoal(goal):
 A=w(u);E=w(l);H=w(h);L1=(E-A).length;L2=(H-E).length
 v=goal-A;d=max(abs(L1-L2)+.002,min(v.length,L1+L2-.003));n=v.normalized();pole=V((0,-1,-.5));pole-=n*n.dot(pole)
 if pole.length<.001:pole=n.cross(Z)
 t=(L1*L1-L2*L2+d*d)/(2*d);el=A+n*t+pole.normalized()*math.sqrt(max(0,L1*L1-t*t))
 aim(u,el-A);aim(l,A+n*d-w(l))
 return (w(h)-goal).length
def sword_tip_local():
 U();iv=pr.matrix_world.inverted();v=[iv@pm.matrix_world@p.co for p in pm.data.vertices]
 return min(v,key=lambda q:q.x).copy()
s.frame_set(2556);U();tip=sword_tip_local();length=abs(tip.x);print('TIP',tuple(tip),flush=True)
results=[]
for f in anchors:
 s.frame_set(f);U();bone('hand_r').matrix_basis=hs[f];U()
 angle=interp(f,[(2536,0),(2542,54),(2545,60),(2684,58),(2708,30),(2798,15)])
 orient_hand(f,angle)
 # Physical lunge root elevation and body tilt; avoid sinking the near-horizontal actor.
 if f>=2685:
  lr.location.z+=interp(f,[(2685,.62),(2708,.82),(2744,.81),(2798,.72)])
  lr.rotation_quaternion=Q((0,1,0),R(interp(f,[(2685,55),(2708,65),(2798,60)])))@Q(Z,R(90));key(lr,f,'location','rotation_quaternion');U()
 # Select actual sword/chest surface nearest intended contact point.
 tt,vs=tree(tblade if f<2685 else tbody)
 want=tr.location+V((-.65,.13,1.80 if f<2685 else 2.02));near=tt.find_nearest(want)
 assert near[0] is not None
 T=near[0]
 A=w(u);d=(T-A).normalized();G=T-d*(length-.02)
 # Adjust only wrist if reachable; compensate root by minimal horizontal/vertical approach for lunge.
 if f>=2545:
  reach=(w(l)-A).length+(w(h)-w(l)).length
  # keep the hand on forward half of shoulder range; compensate actor root where needed
  desired=A+d*max(.15,min(.45,reach*.78))
  delta=G-desired
  # Source motion after contact is airborne; before lunge do not translate grounded root aggressively.
  if f>=2685 or delta.length>.18:
   limit=.6 if f>=2685 else .28
   if delta.length>limit:delta*=limit/delta.length
   lr.location+=delta;key(lr,f,'location');U()
  err=armgoal(G)
 else:err=0.
 P=w(h);d=(T-P).normalized();x=-d;y=Z.cross(x).normalized();z=x.cross(y).normalized();q=M((x,y,z)).transposed().to_quaternion()
 # The sword axis aims at target, rotate about shaft only slightly (no reverse grip).
 q=q@Q((1,0,0),R(interp(f,[(2536,0),(2545,0),(2604,35),(2684,-20),(2798,15)])))
 # align actual tip with target direction; retain blade length, no per-frame scale
 for p in [u,l,h]:
  p.rotation_mode='QUATERNION';key(p,f,'location','rotation_quaternion','scale')
 # orient wrist so its native hand axis tracks the blade grip. The rigid socket is bone-parented.
 driver.matrix_world=M.Translation(P)@q.to_matrix().to_4x4();driver.rotation_mode='QUATERNION';key(driver,f,'location','rotation_quaternion','scale');U()
 tipw=pr.matrix_world@tip
 results.append(dict(f=f,target=list(T),tip=list(tipw),tip_distance_m=float((tipw-T).length),wrist_goal_error_m=err,grip_error_m=float((driver.matrix_world.translation-w(h)).length),titan_sword_angle=angle))
(O/'contact-anchors.json').write_text(json.dumps(results,indent=2))
# Framing refinements: lock shot identity/markers; source-based angles, closer to upper bodies.
c=B['S2 2536 whip sword lock'];clear(c);clear(c.data)
for f,lens,loc,look,roll in [(2536,37,(3.6,-4.0,2.30),(-.25,.05,1.45),-6),(2542,47,(2.0,-1.8,2.15),(.2,.25,1.85),-5),(2547,50,(.65,-.75,2.06),(.40,.35,1.87),-3),(2549,40,(-.45,-.73,1.95),(.50,.32,1.85),8),(2553,42,(-1.7,-1.28,1.60),(.32,.25,1.66),0),(2598,43,(-1.62,-1.24,1.62),(.34,.25,1.65),-4),(2604,42,(-1.42,-1.23,1.72),(.46,.25,1.79),-4)]:camkey(c,f,lens,loc,look,roll)
c=B['S3 2605 reverse lock'];clear(c);clear(c.data)
for f,l,loc,look,roll in [(2605,44,(-1.30,-1.35,2.0),(.38,.2,1.78),-9),(2612,43,(-.1,-2.25,1.9),(.42,.2,1.63),17),(2684,43,(.1,-2.3,1.95),(.55,.2,1.66),17)]:camkey(c,f,l,loc,look,roll)
c=B['S4 2685 diagonal lunge'];clear(c);clear(c.data)
for f,l,loc,look,roll in [(2685,42,(.2,-3.0,3.0),(.25,.18,1.82),-18),(2724,44,(.35,-2.85,2.95),(.53,.18,1.97),-21),(2798,44,(.62,-2.80,2.95),(.80,.18,1.97),-21)]:camkey(c,f,l,loc,look,roll)
# Create rounded slipper/foot silhouettes instead of the coarse stacked cubes.
def loft(name,sections,mat,parent,N=32):
 vs=[];faces=[]
 for z,cx,cy,rx,ry in sections:
  for i in range(N):
   a=2*math.pi*i/N;vs.append((cx+rx*math.cos(a),cy+ry*math.sin(a),z))
 for j in range(len(sections)-1):
  for i in range(N):
   a=j*N+i;b=j*N+(i+1)%N;faces.append((a,b,b+N,a+N))
 faces.extend([tuple(range(N-1,-1,-1)),tuple((len(sections)-1)*N+i for i in range(N))])
 me=bpy.data.meshes.new(name);me.from_pydata(vs,[],faces);me.update();o=B.new(name,me);s.collection.objects.link(o);o.parent=parent;me.materials.append(mat)
 for p in me.polygons:p.use_smooth=True
 return o
for j in range(2):
 root=B['SEG5 teaser foot '+str(j)]
 for ch in list(root.children_recursive):bpy.data.objects.remove(ch,do_unlink=True)
 materials=bpy.data.materials
 loft('SEG5 rounded sole '+str(j),[(.01,0,-.10,.16,.33),(.045,0,-.10,.18,.35),(.085,0,-.10,.18,.35),(.10,0,-.10,.16,.33)],materials['SEG5 teaser slipper sole'],root)
 loft('SEG5 rounded foot '+str(j),[(.09,0,-.10,.15,.30),(.16,0,-.10,.158,.30),(.235,0,-.04,.13,.20),(.34,0,.06,.13,.13),(.48,0,.06,.14,.14)],materials['SEG5 teaser sock/skin'],root)
 loft('SEG5 curved strap '+str(j),[(.14,0,-.24,.18,.09),(.22,0,-.24,.185,.095),(.29,0,-.24,.15,.09),(.32,0,-.24,.095,.075)],materials['SEG5 teaser strap'],root)
 loft('SEG5 trousers '+str(j),[(.32,0,.08,.19,.20),(.39,0,.09,.22,.23),(.46,0,.10,.19,.20),(.65,0,.10,.20,.21),(.86,0,.08,.19,.20),(1.08,0,.08,.21,.20)],materials['SEG5 teaser dark fabric'],root)
 for f in [2798,2799,2804,2816,2840,2852,2864,2887,2888]:
  s.frame_set(f);q=Q(Z,R(-80));root.rotation_quaternion=q@root.rotation_quaternion;key(root,f,'rotation_quaternion')
c=B['S5 2799 slippers teaser'];clear(c);clear(c.data)
for f,lens,loc,look in [(2799,38,(0,-2,.16),(0,1,.3)),(2804,47,(.05,-1.55,.17),(.10,0,.27)),(2816,49,(.05,-1.50,.17),(.20,0,.28)),(2887,45,(.04,-1.65,.16),(.22,0,.30))]:camkey(c,f,lens,loc,look)
# Preserve original linked Titan material. Tint via local copied slot when possible,
# never write to source file or mutate linked material. Already-bronze source is retained.
tints=[]
for o in ts.children_recursive:
 if o.type!='MESH':continue
 for slot in o.material_slots:
  m=slot.material
  if not m or not m.use_nodes or m.name.startswith('SEG5_'):continue
  # Existing source texture nodes may already carry LOR_bronze. Do not double multiply.
  if 'LOR_bronze' in m.node_tree.nodes:continue
  if not (m.name.startswith(('Sable','Cobertor','Empunadura','Mango'))):continue
  try:
   slot.link='OBJECT';nm=m.copy();nm.name='SEG5_bronze_'+m.name;slot.material=nm
   nt=nm.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');old=next((l for l in nt.links if l.to_socket==bs.inputs['Base Color']),None)
   if old:
    src=old.from_socket;nt.links.remove(old);mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.inputs[2].default_value=(.62,.46,.22,1);nt.links.new(src,mix.inputs[1]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
   else:bs.inputs['Base Color'].default_value=(.23,.15,.06,1)
   tints.append(nm.name)
  except Exception as e:print('TINT_SKIP',o.name,str(e),flush=True)
# Linear interpolation, exact hard cut markers. Keep camera speed nonzero where required.
for o in list(s.objects)+list(bpy.data.cameras):
 if o.animation_data and o.animation_data.action and not o.library:
  try:
   for fc in o.animation_data.action.fcurves:
    for kp in fc.keyframe_points:kp.interpolation='CONSTANT' if fc.data_path=='hide_render' else 'LINEAR'
  except:pass
# Hero look readability: neutral front fill plus existing backlight, no environment artwork.
for n in ['hero key','rim']:
 ob=B.get(n)
 if ob and ob.data.type!='SUN':ob.data.energy=500 if n=='hero key' else 240
s.frame_set(2492);bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(O/'SEG5-r2.blend'),compress=True)
print('REFINE_PASS',len(results),'tinted',tints,flush=True)
