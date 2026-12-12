import bpy, math, json, random, hashlib, os
from pathlib import Path
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
W=Path.cwd(); P=Path.home()/'Desktop/workdir/video-replica-BV1cQCMzXET6/assets/sunbringer/eldreda'
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene; s.frame_start=487;s.frame_end=729;s.render.fps=30;s.render.fps_base=1
s.render.engine='BLENDER_EEVEE_NEXT';s.eevee.taa_render_samples=12
s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=3
s.view_settings.view_transform='AgX'; s.render.film_transparent=False
O=bpy.data.objects; V=Vector
def update():bpy.context.view_layer.update()
def empty(n):
 o=O.new(n,None);s.collection.objects.link(o);o.empty_display_size=.10;o.rotation_mode='QUATERNION';return o
def key(o,f,props=('location','rotation_quaternion','scale')):
 for prop in props:o.keyframe_insert(data_path=prop,frame=f)
def mat(n,c,metal=0,rough=.6):
 m=bpy.data.materials.new(n);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return m
gold=mat('PLACEHOLDER gold',(0.32,.17,.054),.55,.36);purple=mat('PLACEHOLDER skin',(.23,.15,.31),.0,.64);navy=mat('PLACEHOLDER undersuit',(.035,.04,.05),.15,.65);steel=mat('PLACEHOLDER blade',(.36,.42,.47),.82,.28);dark=mat('PLACEHOLDER hilt',(.09,.052,.025),.65,.4)
def cube(n,loc,scale,m):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=n;o.scale=scale;o.data.materials.append(m);return o
def sphere(n,loc,scale,m):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,location=loc);o=bpy.context.object;o.name=n;o.scale=scale;o.data.materials.append(m)
 for p in o.data.polygons:p.use_smooth=True
 return o
def limb(n,r,m):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8);o=bpy.context.object;o.name=n;o.data.materials.append(m)
 for p in o.data.polygons:p.use_smooth=True
 return o
def pose_limb(o,a,b,r1,r2,f):
 o.location=(a+b)*.5; o.rotation_mode='QUATERNION';o.rotation_quaternion=(b-a).to_track_quat('Z','Y');o.scale=(r1,r2,(b-a).length*.57);key(o,f)
def orient(o,loc,q,sc,f):
 o.location=loc;o.rotation_mode='QUATERNION';o.rotation_quaternion=q;o.scale=sc;key(o,f)
# stage is deliberately a simple neutral blocking set, not a finished look.
floor=mat('ash floor',(.075,.067,.06),0,.9);p=floor.node_tree.nodes.get('Principled BSDF');n=floor.node_tree.nodes;l=floor.node_tree.links
noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=7;noise.inputs['Detail'].default_value=3
r=n.new('ShaderNodeValToRGB');r.color_ramp.elements[0].color=(.025,.023,.022,1);r.color_ramp.elements[1].color=(.18,.14,.095,1);l.new(noise.outputs['Fac'],r.inputs[0]);l.new(r.outputs[0],p.inputs['Base Color'])
g=cube('stage plane flat z=0',(0,0,-.13),(60,60,.26),floor);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
rng=random.Random(912)
for i in range(28):
 x=rng.uniform(-17,17); y=rng.choice([-1,1])*rng.uniform(6,15);z=rng.uniform(.2,.85)
 o=cube('blocking ruin %02d'%i,(x,y,z),(rng.uniform(.7,2.5),rng.uniform(.4,1.4),2*z),floor);o.rotation_euler.z=rng.uniform(-.7,.7)
w=bpy.data.worlds.new('Warm overcast blocking');w.use_nodes=True;w.node_tree.nodes.get('Background').inputs[0].default_value=(.23,.20,.17,1);w.node_tree.nodes.get('Background').inputs[1].default_value=.7;s.world=w
def area(n,loc,t,col,power,size):
 d=bpy.data.lights.new(n,'AREA');d.energy=power;d.color=col;d.shape='DISK';d.size=size;o=O.new(n,d);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(V(t)-o.location).to_track_quat('-Z','Y').to_euler();return o
area('warm rear key',(-2,7,7),(0,0,1), (1,.72,.45),2400,7)
area('cool weak camera fill',(0,-6,5),(0,0,1),(.65,.76,1),520,6)
area('edge sky',(4,2,8),(0,0,1),(1,.88,.74),850,5)
for fn,cn in [('rig.blend','SUNBRINGER_ELDREDA'),('prop.blend','SUNBRINGER_ELDREDA_PROP')]:
 with bpy.data.libraries.load(str(P/fn),link=False) as (a,b):assert cn in a.collections;b.collections=[cn]
 s.collection.children.link(b.collections[0])
update()
hero=O['SB_ELDREDA'];hero.rotation_mode='QUATERNION';hero.scale=(1,1,1)
arm=O['艾尔妲_arm'];mesh=O['艾尔妲_mesh'];prop=O['SB_ELDREDA_PROP'];pa=O['武器_arm'];pm=O['武器_mesh']
meta=json.loads((P/'axes.json').read_text());b={k:arm.pose.bones[v['bone']] for k,v in meta['axes'].items()}
# local asset geometry: blade -Z. Remove only the disconnected built-in planar FX from visibility, not the solid weapon.
fx=pm.data.materials[1].copy();fx.name='R10 native PMX FX plane muted (blocking only)';fx.use_nodes=True
nd=fx.node_tree.nodes;nd.clear();trans=nd.new('ShaderNodeBsdfTransparent');out=nd.new('ShaderNodeOutputMaterial');fx.node_tree.links.new(trans.outputs[0],out.inputs['Surface']);pm.data.materials[1]=fx
solid_ids=sorted({i for p in pm.data.polygons if p.material_index==0 for i in p.vertices})
blade_ids=sorted({i for p in pm.data.polygons if p.material_index==0 for i in p.vertices if any(pm.vertex_groups[z.group].name=='Ctr_Wp_Blade_01' and z.weight>.5 for z in pm.data.vertices[i].groups)})
assert blade_ids
tipidx=min(blade_ids,key=lambda i:pm.data.vertices[i].co.z)
TIP=pm.data.vertices[tipidx].co.copy(); assert TIP.z<.02
axis=V((0,0,-1));scale=.88
socketR=V((.824,0,1.60));socketL=V((.824,0,1.385))
# Acyclic two-handed rig: independently animated primary driver -> weapon child-of;
# both socket empties have actual CHILD_OF to the weapon, and wrist bones have world
# COPY_TRANSFORMS to sockets. FK arm two-link solver provides matching elbows.
driver=empty('CLASH/primary_right_grip_driver')
prop.rotation_mode='QUATERNION';prop.matrix_world=Matrix.Scale(scale,4)@Matrix.Translation(-socketR)
co=prop.constraints.new('CHILD_OF');co.name='Rigid prop follows primary right grip driver';co.target=driver;co.inverse_matrix=Matrix.Identity(4)
grips={}; wristLocal={}; palmLocal={}
for side,so,sg in [('R',socketR,-1),('L',socketL,1)]:
 # local Y is sideward; palm length aims from wrist toward the shaft.
 direction=V((0,-sg,.12)).normalized()
 hand=b['hand.'+side];rest=hand.bone.matrix_local.to_quaternion()
 # bone Y must point into grip; twist around Y preserved from native rest.
 q=(rest@V((0,1,0))).rotation_difference(direction)@rest
 loc=so-direction*(hand.bone.length*.35/scale)
 obj=empty('CLASH/hand_socket_'+side)
 obj.matrix_world=Matrix.Translation(loc)@q.to_matrix().to_4x4()@Matrix.Scale(1/scale,4)
 c=obj.constraints.new('CHILD_OF');c.name='Child-Of actual weapon '+side;c.target=prop;c.inverse_matrix=Matrix.Identity(4)
 grips[side]=obj;wristLocal[side]=loc;palmLocal[side]=so
 # enforce hand transform and avoid parenting prop to a constrained hand (cycle).
 c=hand.constraints.new('COPY_TRANSFORMS');c.name='R10 two handed grip '+side;c.target=obj;c.target_space='WORLD';c.owner_space='WORLD'
# Proxy sword: flat solid with chamfered double blade. Local X thickness, Y width, Z length.
sword=empty('PLACEHOLDER sword rig')
def blade(n,z0,z1):
 sg=1 if z1>z0 else -1;zmid=z0+(z1-z0)*.76
 points=[(-.055,-.15,z0),(.055,-.15,z0),(.055,.15,z0),(-.055,.15,z0),
 (-.055,-.13,zmid),(.055,-.13,zmid),(.055,.13,zmid),(-.055,.13,zmid),
 (0,0,z1)]
 faces=[(0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,8),(5,6,8),(6,7,8),(7,4,8)]
 m=bpy.data.meshes.new(n);m.from_pydata(points,[],faces);m.update();o=O.new(n,m);s.collection.objects.link(o);o.parent=sword;o.data.materials.append(steel);return o
blades=[blade('PLACEHOLDER sword steel positive',.20,1.40),blade('PLACEHOLDER sword steel negative',-.20,-1.40)]
h=cube('PLACEHOLDER sword handle',(0,0,0),(.12,.18,.40),dark);h.parent=sword
boss=empty('PLACEHOLDER Thanos body root')
tor=sphere('PLACEHOLDER torso',(0,0,0),(.31,.46,.48),gold);pel=sphere('PLACEHOLDER pelvis',(0,0,0),(.27,.35,.22),navy);head=sphere('PLACEHOLDER head',(0,0,0),(.21,.23,.25),purple)
arms={k:[limb('PLACEHOLDER upper '+k,.15,gold),limb('PLACEHOLDER fore '+k,.13,navy),sphere('PLACEHOLDER hand '+k,(0,0,0),(.12,.10,.12),purple)] for k in 'LR'}
legs={k:[limb('PLACEHOLDER thigh '+k,.19,navy),limb('PLACEHOLDER shin '+k,.15,gold),cube('PLACEHOLDER planted boot '+k,(0,0,0),(.43,.26,.18),navy)] for k in 'LR'}
# contact light is physically in scene; no light before contact.
ld=bpy.data.lights.new('R10 collision local blue','POINT');ld.color=(.08,.46,1);ld.shadow_soft_size=.21;lo=O.new('R10 collision local blue',ld);s.collection.objects.link(lo)
def camera(n,lens):
 c=bpy.data.cameras.new(n);c.lens=lens;c.clip_end=100;o=O.new(n,c);s.collection.objects.link(o);o.rotation_mode='QUATERNION';return o
cams=[camera('A low heroic',45),camera('B close start',52),camera('C low wide follow',26)]
for name,f,cam in [('A_continuation',487,cams[0]),('B_cut',563,cams[1]),('C_cut',588,cams[2])]:
 m=s.timeline_markers.new(name,frame=f);m.camera=cam
s.camera=cams[0]
def smooth(u):u=max(0,min(1,u));return u*u*(3-2*u)
def lerp(a,b,t):return a+(b-a)*t
def curve(f,points,linear=False):
 if f<=points[0][0]:return points[0][1]
 for (a,x),(c,y) in zip(points,points[1:]):
  if f<=c:return lerp(x,y,(f-a)/(c-a) if linear else smooth((f-a)/(c-a)))
 return points[-1][1]
def place_cam(cam,loc,look,roll,f):
 cam.location=loc;q=(V(look)-cam.location).to_track_quat('-Z','Y');cam.rotation_quaternion=q@Quaternion((0,0,1),roll);key(cam,f,('location','rotation_quaternion'))
def basis(aim):
 z=-V(aim).normalized();x=(V((0,0,1))-z*z.z).normalized();y=z.cross(x).normalized();return Matrix((x,y,z)).transposed().to_quaternion()
def addrot(pb,angles):
 q=pb.bone.matrix_local.to_quaternion();p=Quaternion((0,0,1),angles[2])@Quaternion((0,1,0),angles[1])@Quaternion((1,0,0),angles[0]);pb.rotation_mode='QUATERNION';pb.rotation_quaternion=q.inverted()@p@q
def wp(pb):return arm.matrix_world@pb.head
def aim_bone(pb,dir):
 want=(arm.matrix_world.to_3x3().inverted()@dir).normalized();now=(pb.tail-pb.head).normalized()
 m=(now.rotation_difference(want).to_matrix()@pb.matrix.to_3x3()).to_4x4();m.translation=pb.matrix.translation;pb.matrix=m;update()
def two_joint(a,c,l1,l2,pole):
 v=c-a;l=v.length;u=v.normalized();L=max(abs(l1-l2)+.0001,min(l,l1+l2-.0001))
 h=(l1*l1-l2*l2+L*L)/(2*L);r=math.sqrt(max(0,l1*l1-h*h));p=V(pole)-u*V(pole).dot(u)
 if p.length<.001:p=u.cross(V((0,0,1)))
 return a+u*h+p.normalized()*r,l-(l1+l2)
def wrist_solve(side):
 u=b['upper_arm.'+side];e=b['forearm.'+side];goal=grips[side].matrix_world.translation.copy();a=wp(u)
 elbow,ex=two_joint(a,goal,u.bone.length,e.bone.length,(.0,-1 if side=='R' else 1,-.40))
 aim_bone(u,elbow-a);aim_bone(e,goal-wp(e))
 return ex
def set_foot(side,goal):
 pb=b['foot_ik.'+side];mat=pb.matrix.copy();mat.translation+=arm.matrix_world.inverted().to_3x3()@(goal-wp(pb));pb.matrix=mat;update()
# native evaluated sole IDs, each foot separately
groups={i:v.name for i,v in enumerate(mesh.vertex_groups)}
feet={}
for side,sg in [('L',1),('R',-1)]:
 pref='左' if side=='L' else '右'
 cs=[v for v in mesh.data.vertices if v.co.x*sg>.02 and v.co.z<.09 and sum(w.weight for w in v.groups if groups[w.group].startswith(pref) and ('足' in groups[w.group] or 'つま先' in groups[w.group] or 'ひざ' in groups[w.group]))>.4]
 mn=min(v.co.z for v in cs);feet[side]=[v.index for v in cs if v.co.z<mn+.038]
 assert len(feet[side])>10
print('TIP',tipidx,list(TIP),'SOLE',[(k,len(v)) for k,v in feet.items()],flush=True)
def sole(side):
 em=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get());p=[em.matrix_world@em.data.vertices[i].co for i in feet[side]]
 return min(x.z for x in p),sum(p,V())/len(p)
# Primary paths: facing +X. Positions in meters; contact f607; root approaches/holds and recoils.
# f487–562 stance; f563–587 load & first step; f588–606 rapid run; f607–609 3 frame hit-stop.
# All stance targets are planted world coordinates; swing uses smooth lift. Recoil begins after burst.
def hx(f):return curve(f,[(487,-4.30),(535,-4.30),(562,-4.30),(563,-4.30),(577,-4.43),(588,-4.05),(595,-3.56),(601,-2.76),(606,-1.83),(607,-1.64),(609,-1.64),(617,-1.70),(650,-1.68),(665,-1.69),(669,-1.74),(676,-2.14),(690,-2.73),(707,-2.93),(729,-3.05)])
def bx(f):return curve(f,[(487,4.7),(588,3.75),(595,2.94),(601,1.88),(606,1.02),(607,.77),(609,.77),(617,.77),(665,.77),(669,.89),(676,1.68),(690,2.4),(707,2.62),(729,2.75)])
# Plant sequence: (swing start, landing frame, world foot X, lift). Start positions are explicit.
# A slow preparation + two steps with flight across the hit; no planted target translation.
plans={
'L':(-4.13,[(570,581,-4.03,.14),(588,598,-3.15,.20),(599,607,-1.72,.20),(670,683,-2.63,.20),(693,705,-2.96,.15)]),
'R':(-4.51,[(580,590,-3.80,.17),(593,604,-2.32,.22),(605,611,-1.97,.16),(676,690,-2.85,.18),(705,716,-3.18,.12)])}
bp={'L':(4.43,[(565,578,3.98,.18),(588,597,2.64,.22),(598,607,.50,.27),(670,683,1.95,.25),(696,710,2.55,.18)]),'R':(4.98,[(577,588,4.10,.20),(593,601,2.08,.24),(602,611,1.10,.20),(676,691,2.70,.24),(711,724,2.98,.14)])}
def footpath(f,pl):
 x,seq=pl
 for a,c,z,h in seq:
  if f<a:return x,0,True
  if f<c:
   u=(f-a)/(c-a);return lerp(x,z,smooth(u)),h*math.sin(math.pi*u)**1.2,False
  x=z
 return x,0,True
# For prop direction, tilt up on pose and level at hit; front is local -Z.
# World contact point is on the sword's front steel face at local (-.055,0,.52).
C=V((0,0,1.48))
swordq0=Quaternion((1,0,0),-.63)
# swing toward contact in a single blade-facing direction. Native tip positions are solved from desired grip.
def motion_time(f):
 if 607<=f<=609:return 607
 if 609<f<615:return 607+(f-609)*8/6
 return f
rows=[];anchors={}; oldrot={}
# initialize skin and bone channels. No source imagery is used.
for f in range(487,730):
 s.frame_set(f)
 t=motion_time(f)
 x=hx(t);bxv=bx(t)
 pitch=curve(t,[(487,.12),(516,.08),(562,.08),(577,.28),(588,.42),(600,.68),(607,.63),(609,.63),(617,.48),(650,.53),(665,.57),(678,-.10),(692,-.20),(707,.10),(729,.12)])
 crouch=curve(t,[(487,-.07),(562,-.07),(576,-.16),(588,-.13),(600,-.10),(607,-.18),(609,-.18),(619,-.20),(665,-.19),(682,-.13),(729,-.07)])
 # limit stretch using stance distance: lower pelvis during extended stride, lift only when both feet swing.
 fs={k:footpath(t,plans[k]) for k in 'LR'}
 maxdx=max(abs(p[0]-x) for p in fs.values())
 crouch-=max(0,maxdx-.33)*.48
 hero.location=(x,0,crouch);hero.rotation_quaternion=Quaternion((0,0,1),math.pi/2);key(hero,f)
 for pb in b.values():
  if pb.name in {b[k].name for k in ('spine','chest','head','neck','upper_arm.L','upper_arm.R','forearm.L','forearm.R','foot_ik.L','foot_ik.R')}:
   pb.rotation_mode='QUATERNION';pb.rotation_quaternion=Quaternion();pb.location=(0,0,0)
 # local -Y front. Rx positive rotates +Z toward -Y.
 addrot(b['spine'],(pitch*.54,0,.035*math.sin((t-487)*.18)))
 addrot(b['chest'],(pitch*.37,0,.04*math.sin((t-487)*.15)))
 addrot(b['neck'],(-pitch*.27,0,0));addrot(b['head'],(-pitch*.38,0,0))
 # Secondary motion staggered: hair reacts to approach and then post-impact; cape follows after 3–5 frames.
 impulse=curve(t,[(487,0),(562,0),(588,.30),(603,.76),(607,1),(609,1),(620,.08),(665,.10),(675,1),(692,0),(729,0)])
 for name,amp,lag in [('Ctr_B_Hair_D_01_1',.11,0),('Ctr_L_Cape_A_01',.065,3),('Ctr_R_Cape_A_01',.055,5),('Ctr_B_Cape_01_1',.07,4)]:
  pb=arm.pose.bones.get(name)
  if pb:
   v=curve(t-lag,[(487,0),(562,0),(588,.30),(603,.76),(607,1),(609,1),(620,.08),(665,.1),(675,1),(692,0),(729,0)])
   addrot(pb,(-amp*v,0,.018*v));key(pb,f,('rotation_quaternion',))
 update()
 # solve native foot IK and sole height, with fixed per-stance evaluated center target.
 for side in 'LR':
  px,lift,stance=fs[side];y=.145 if side=='L' else -.145
  pb=b['foot_ik.'+side];p=V((px,y,.151+lift));ident=side
  if not stance:anchors.pop(ident,None)
  a=anchors.get(ident)
  for it in range(10):
   set_foot(side,p);gap,ct=sole(side)
   dz=.004+lift-gap;dx=(a.x-ct.x) if a is not None else 0;dy=(a.y-ct.y) if a is not None else 0
   if abs(dz)<.0015 and math.hypot(dx,dy)<.002:break
   p+=V((max(-.035,min(.035,dx)),max(-.035,min(.035,dy)),max(-.045,min(.045,dz))))
   p.z=max(-.12,min(.75,p.z))
  if stance and a is None:anchors[ident]=ct.copy()
  key(pb,f,('location','rotation_quaternion'))
 # Desired axis points forward; contact/hold align actual blade tip by geometry.
 elevation=curve(t,[(487,.55),(510,.86),(540,.43),(562,.28),(577,.10),(588,.07),(603,.22),(607,.34),(609,.34),(650,.30),(665,.34),(680,.36),(702,.42),(729,.25)])
 aim=V((math.cos(elevation),.035*math.sin((t-487)*.085),math.sin(elevation))).normalized()
 # average shoulders as stable anatomical target. At contact choose grip via exact blade tip.
 shoulder=(wp(b['upper_arm.L'])+wp(b['upper_arm.R']))*.5
 gripR=shoulder+V((.205,-.015,-.115))
 # max forward reach is bounded. Contact position will be derived from the tip of the reachable two-hand pose,
 # rather than moving the arm beyond anatomical length; sword surface follows that same point.
 q=basis(aim)
 driver.location=gripR;driver.rotation_quaternion=q;key(driver,f,('location','rotation_quaternion'))
 update()
 stretch={side:wrist_solve(side) for side in 'LR'}
 for side in 'LR':
  for k in ('upper_arm','forearm'):
   key(b[k+'.'+side],f,('location','rotation_quaternion'))
 for k in ('spine','chest','neck','head'):key(b[k],f,('location','rotation_quaternion'))
 update()
 # actual evaluated blade tip, not +Z blue cap or prop origin.
 ev=pm.evaluated_get(bpy.context.evaluated_depsgraph_get());tip=ev.matrix_world@ev.data.vertices[tipidx].co
 # proxy sword's blade face at -X, local positive blade midspan z=.52. During contact
 # actual face point coincides with tip. During approach, sword moves with boss and closes separation.
 if f==607:C=tip.copy()
 sbq=Quaternion((1,0,0),curve(t,[(487,-.78),(588,-.78),(602,-.74),(607,-.78),(609,-.78),(665,-.78),(676,-.86),(729,-.76)]))
 # steel face normal is +X across the actual double blade; use max solid mesh X
 # to guarantee a tiny physical clearance rather than an overlapping tangent.
 sp=V((-.055,0,.42))
 max_x=max((ev.matrix_world@ev.data.vertices[i].co).x for i in solid_ids)
 if 607<=f<=665:
  goal=V((max_x+.0015,tip.y,tip.z))
 elif 602<=f<607:
  goal=V((max_x+.0015+.4*(607-f),tip.y,tip.z))
 else:
  goal=V((max(bxv-.65,max_x+.005),tip.y if f>=588 else 0,curve(t,[(487,1.55),(588,1.50),(600,1.52),(606,1.50),(607,1.50),(665,1.50),(676,1.65),(729,1.56)])))
 sword.location=goal-sbq@sp;sword.rotation_quaternion=sbq;key(sword,f);update()
 # Keep the proxy arms within actual reach throughout; body center tracks grip, not vice versa.
 bxv=sword.location.x+.59;by=sword.location.y*.82
 boss.location=(bxv,by,0);key(boss,f);update()
 load=curve(t,[(487,0),(588,.15),(600,.35),(607,.55),(609,.55),(617,.43),(665,.48),(677,-.14),(692,-.08),(729,.08)])
 zhip=1.18-.20*max(0,load);zshould=1.89-.30*max(0,load)
 center=V((bxv,by,zhip));should=V((bxv-.25*load,by,zshould))
 orient(tor,(center+should)*.5,Quaternion((0,1,0),-.24*load),(.31,.46,.48),f)
 orient(pel,center,Quaternion(),(.27,.35,.22),f)
 orient(head,should+V((-.08*load,0,.35)),Quaternion((0,1,0),-.1*load),(.21,.23,.25),f)
 for side,sg in [('L',1),('R',-1)]:
  A=should+V((0,.38*sg,-.06));gr=sword.matrix_world@V((0,0,.11*sg))
  elbow,_=two_joint(A,gr,.47,.43,(.1,sg,-.6));ob=arms[side];pose_limb(ob[0],A,elbow,.16,.16,f);pose_limb(ob[1],elbow,gr,.13,.13,f);orient(ob[2],gr,Quaternion(),(.12,.10,.12),f)
  px,lift,stance=footpath(t,bp[side]);F=V((px,.25*sg,.09+lift));H=center+V((0,.20*sg,-.08));K,_=two_joint(H,F,.58,.56,(-1,0,.15));ob=legs[side];pose_limb(ob[0],H,K,.19,.18,f);pose_limb(ob[1],K,F,.15,.14,f);orient(ob[2],F,Quaternion(),(.43,.26,.18),f)
 # Hero expression, blink as small support beat; deforming hair/cape deferred to next art pass.
 for name,value in [('怒り目',curve(f,[(487,.18),(563,.25),(588,.55),(607,.73),(665,.72),(681,.46),(729,.3)])),('まばたき',max(0,1-abs(f-538)/3)*.8),('口横狭め',curve(f,[(487,.10),(587,.28),(607,.45),(665,.4),(680,.1)]))]:
  sk=mesh.data.shape_keys.key_blocks.get(name)
  if sk:sk.value=value;sk.keyframe_insert(data_path='value',frame=f)
 # camera cuts at exact frame markers. Low angle, C follows shared contact, no new cut during FX.
 if f<563:
  u=(f-487)/75;loc=V((x+2.2-1.0*u,-4.8+.5*u,.55+.10*u));look=V((x+.20,0,1.18))
  place_cam(cams[0],loc,look, -.045, f);cam=cams[0]
 elif f<588:
  u=(f-563)/24;loc=V((x+1.35,-2.7+.30*u,.80));look=V((x+.25,0,1.31))
  place_cam(cams[1],loc,look,-.06-.04*u,f);cam=cams[1]
 else:
  t=curve(f,[(588,0),(607,1),(609,1),(650,1.18),(665,1.23),(676,.62),(729,.36)])
  # rear three-quarter, both silhouettes separated laterally on screen, tracking the hit point.
  centerx=curve(f,[(588,-.60),(607,-.12),(665,-.02),(690,-.05),(729,-.12)])
  loc=V((centerx-1.65,-(7.2-2.25*t),.64+.12*(1-t)))
  look=V((centerx+.25,0,1.22))
  shake=0 if f<607 else .042*math.exp(-(f-607)/6)*math.sin((f-607)*2.1)
  if f>=666:shake+=.07*math.exp(-(f-666)/15)*math.sin((f-666)*1.5)
  place_cam(cams[2],loc,look,-.10*t+shake,f);cam=cams[2]
 lo.location=tip;key(lo,f,('location',))
 ld.energy=0 if f<607 else curve(f,[(607,180),(608,800),(611,350),(620,95),(665,140),(666,3200),(668,700),(671,16000),(672,3100),(676,1400),(687,180),(710,0)])
 ld.keyframe_insert(data_path='energy',frame=f)
 if f%20==0 or f==607:print('BAKE',f,'tip',list(tip),'reach',stretch,flush=True)
# turn all baked curves to linear, no overshooting the contact or foot targets.
for action in bpy.data.actions:
 for fc in action.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
# Reopen-style actual evaluated readback, sample geometry and hand constraints.
for f in range(487,730):
 s.frame_set(f);update()
 ev=pm.evaluated_get(bpy.context.evaluated_depsgraph_get());tip=ev.matrix_world@ev.data.vertices[tipidx].co
 axisW=(prop.matrix_world.to_3x3()@axis).normalized()
 handerr={};reacherr={};foot={}
 for k in 'LR':
  h=b['hand.'+k];u=b['upper_arm.'+k];e=b['forearm.'+k]
  palm=arm.matrix_world@(h.head+(h.tail-h.head)*.35)
  handerr[k]=(palm-prop.matrix_world@palmLocal[k]).length
  reacherr[k]=(wp(h)-arm.matrix_world@e.tail).length
  gap,c=sole(k);foot[k]={'stance':footpath(motion_time(f),plans[k])[2],'gap_m':gap,'xy':list(c.xy)}
 # actual closest sword triangles, including face point (no centerline estimate)
 dmin=1e6;closest=None
 for ob in blades:
  me=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me.data.calc_loop_triangles()
  bt=BVHTree.FromPolygons([me.matrix_world@v.co for v in me.data.vertices],[tuple(q.vertices) for q in me.data.loop_triangles],all_triangles=True)
  cp,n,idx,dist=bt.find_nearest(tip)
  if dist<dmin:dmin=dist;closest=list(cp)
 row={'f':f,'camera':s.camera.name,'hero_root':list(hero.location),'boss_root':list(boss.location),'tip':list(tip),'sword_nearest':closest,'gap_m':dmin,'blade_forward_dot':axisW.dot(V((1,0,0))),'hand_socket_m':handerr,'wrist_chain_gap_m':reacherr,'feet':foot}
 if f in [487,562,563,587,588,603,606,607,608,609,610,665,666,671,676,729]:
  uv=world_to_camera_view(s,s.camera,tip);row['tip_uv']=[uv.x,1-uv.y,uv.z]
 rows.append(row)
(W/'witness/geometry.json').write_text(json.dumps({'tip_index':tipidx,'tip_local':list(TIP),'blade_group':'Ctr_Wp_Blade_01','weapon_socket_local':{k:list(v) for k,v in palmLocal.items()},'foot_ids':feet,'rows':rows},indent=2))
# Native compositor events, not source frames or 2D pasted artwork.
s.use_nodes=True;nt=s.node_tree;nt.nodes.clear();n=nt.nodes;L=nt.links
rl=n.new('CompositorNodeRLayers')
iv=n.new('CompositorNodeInvert');iv.name='f666–667 negative (timing proxy)';L.new(rl.outputs['Image'],iv.inputs['Color'])
sat=n.new('CompositorNodeHueSat');sat.name='f668–670 monochrome (timing proxy)';L.new(iv.outputs['Color'],sat.inputs['Image'])
mx=n.new('CompositorNodeMixRGB');mx.blend_type='MIX';mx.name='f671 single white flash';L.new(sat.outputs['Image'],mx.inputs[1]);mx.inputs[2].default_value=(1,1,1,1)
comp=n.new('CompositorNodeComposite');L.new(mx.outputs[0],comp.inputs['Image'])
for f in range(487,730):
 iv.inputs['Fac'].default_value=float(f in (666,667));iv.inputs['Fac'].keyframe_insert('default_value',frame=f)
 sat.inputs['Saturation'].default_value=0 if 668<=f<=670 else 1;sat.inputs['Saturation'].keyframe_insert('default_value',frame=f)
 mx.inputs[0].default_value=float(f==671);mx.inputs[0].keyframe_insert('default_value',frame=f)
s.frame_set(607);bpy.context.preferences.filepaths.save_version=0
s.render.filepath=str(W/'render/f_');bpy.ops.wm.save_as_mainfile(filepath=str(W/'clash_blocking.blend'))
for f in [487,563,588,607,671,729]:
 s.frame_set(f);s.render.filepath=str(W/'witness'/f'canary_f{f}.png');bpy.ops.render.render(write_still=True)
print('CANARIES_DONE',flush=True)

