import bpy,pathlib,math,sys,json
from mathutils import Vector,Matrix,Quaternion
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
W=pathlib.Path(__file__).resolve().parents[1];shot=sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=str(W.parent/f'{shot}_titan.blend'))
bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene;cam=sc.camera;a=bpy.data.objects['TITAN_RIG'];root=bpy.data.objects['TITAN_ROOT'];sword=bpy.data.objects['TITAN_SWORD_GRIP']
N=106 if shot=='A1' else 103
assert (sc.frame_start,sc.frame_end)==(1,N)
def update():bpy.context.view_layer.update()
def bone(prefix):return next(b for b in a.pose.bones if b.name.startswith(prefix+'_'))
def smooth(x):x=max(0,min(1,x));return x*x*(3-2*x)
def curve(i,ps):
 if i<=ps[0][0]:return ps[0][1]
 for (x,y),(u,v) in zip(ps,ps[1:]):
  if i<=u:return y+(v-y)*smooth((i-x)/(u-x))
 return ps[-1][1]
def replace_input(nt,sock,output):
 for l in list(sock.links):nt.links.remove(l)
 nt.links.new(output,sock)
def set_const(nt,sock,val):
 for l in list(sock.links):nt.links.remove(l)
 sock.default_value=val
# Retain all source textures and material partitions. Tweak only skin and gold, not eye/teeth, ground or light.
def material():
 out={}
 for m in (bpy.data.materials['TITAN dark violet skin'],bpy.data.materials['TITAN Skin • warmer purple']):
  nt=m.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
  mix=next(n for n in nt.nodes if n.type=='MIX_RGB')
  old=list(mix.inputs[2].default_value)
  # old blue-heavy violet tint -> neutral gray-purple red-biased multiplier, then reduce chroma
  mix.inputs[2].default_value=(.82,.40,.43,1)
  inp=bs.inputs['Base Color'];src=inp.links[0].from_socket
  hs=nt.nodes.new('ShaderNodeHueSaturation');hs.name='R10v2 skin gray-purple';hs.label='Desaturate purple, retain skin texture';hs.inputs['Saturation'].default_value=.76
  nt.links.new(src,hs.inputs['Color']);replace_input(nt,inp,hs.outputs['Color'])
  set_const(nt,bs.inputs['Metallic'],0.)
  set_const(nt,bs.inputs['Specular IOR Level'],.36)
  bs.inputs['Subsurface Weight'].default_value=.13
  bs.inputs['Subsurface Scale'].default_value=.026
  bs.inputs['Subsurface Radius'].default_value=(1,.38,.24)
  out[m.name]={'old_tint':old,'new_tint':list(mix.inputs[2].default_value),'saturation':.76,'SSS':.13,'specular':.36}
 m=bpy.data.materials['TITAN brushed bronze'];nt=m.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 # roughness texture remains upstream; new floor .68 instead of .49
 inp=bs.inputs['Roughness'];src=inp.links[0].from_socket
 floor=nt.nodes.new('ShaderNodeMath');floor.operation='MAXIMUM';floor.name='R10v2 gold roughness floor';floor.inputs[1].default_value=.68;nt.links.new(src,floor.inputs[0]);replace_input(nt,inp,floor.outputs[0])
 set_const(nt,bs.inputs['Specular IOR Level'],.27)
 bs.inputs['Anisotropic'].default_value=.44
 # narrow streaks in UV space, low-strength micro bump for brushed texture (texture-driven metallic and gold color unchanged)
 tex=nt.nodes.new('ShaderNodeTexCoord');vm=nt.nodes.new('ShaderNodeVectorMath');vm.operation='MULTIPLY';vm.inputs[1].default_value=(36,420,1)
 noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1.;noise.inputs['Detail'].default_value=2.
 bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.12;bump.inputs['Distance'].default_value=.004
 nt.links.new(tex.outputs['UV'],vm.inputs[0]);nt.links.new(vm.outputs[0],noise.inputs['Vector']);nt.links.new(noise.outputs['Fac'],bump.inputs['Height'])
 n=bs.inputs['Normal']
 if n.is_linked:nt.links.new(n.links[0].from_socket,bump.inputs['Normal'])
 replace_input(nt,n,bump.outputs['Normal'])
 out[m.name]={'roughness_floor':.68,'specular':.27,'anisotropic':.44,'micro_bump_strength':.12}
 return out
mat=material()
def meshpts(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();v=[e.matrix_world@p.co for p in m.vertices];f=[tuple(p.vertices) for p in m.polygons];e.to_mesh_clear();return v,f
def tree(o):
 v,f=meshpts(o);return BVHTree.FromPolygons(v,f),v
def uv(p):
 x=world_to_camera_view(sc,cam,p);return Vector((x.x,1-x.y))
def fit_measure():
 f=meshpts(bpy.data.objects['TITAN.face'])[0];s=[p for k in 'LR' for p in meshpts(bpy.data.objects['TITAN.shell.'+k])[0]]
 fu=[uv(p) for p in f];su=[uv(p) for p in s]
 bb=[min(p.x for p in fu),min(p.y for p in fu),max(p.x for p in fu),max(p.y for p in fu)]
 return (bb, max(p.x for p in su)-min(p.x for p in su))
def cbasis():
 return [cam.matrix_world.to_3x3().col[i].normalized() for i in range(3)]
def fit(i):
 # smooth larger composition, only after f263. head top remains in picture.
 bb,w=fit_measure();target=curve(i,[(34,w),(42,.71),(49,.80),(62,.79),(82,.72),(102,.71)])
 u=curve(i,[(34,(bb[0]+bb[2])/2),(49,.52),(70,.57),(102,.64)])
 top=curve(i,[(34,bb[1]),(49,.012),(65,.018),(102,.025)])
 for _ in range(5):
  bb,w=fit_measure();root.scale*=max(.75,min(1.4,target/w));update()
  bb,w=fit_measure();cu=(bb[0]+bb[2])/2;ct=bb[1]
  X,Y,_=cbasis();dist=-(cam.matrix_world.inverted()@(a.matrix_world@bone('head').head)).z;fw=dist*cam.data.sensor_width/cam.data.lens;fh=fw*540/960
  root.location+=X*(u-cu)*fw+Y*(ct-top)*fh;update()
 return target,u,top
def aim_joint(p,ch,d):
 cur=ch.head-p.head;d=Vector(d)
 if cur.length<1e-6 or d.length<1e-6:return
 q=cur.normalized().rotation_difference(d.normalized());p.matrix=Matrix.Translation(p.head)@q.to_matrix().to_4x4()@Matrix.Translation(-p.head)@p.matrix;update()
def arm_to(target):
 u,l,h=[bone(n+'_r') for n in ('upperarm','lowerarm','hand')]
 p=u.head.copy();d=Vector(target)-p;L1=(l.head-p).length;L2=(h.head-l.head).length
 n=d.normalized();D=max(abs(L1-L2)+.05,min(d.length,L1+L2-.05))
 pole=p+Vector((-42,-13,-17));k=pole-p-n*(pole-p).dot(n)
 if k.length<.001:k=Vector((-1,0,0))-n*(-n.x)
 k.normalize();x=(L1*L1-L2*L2+D*D)/(2*D);y=math.sqrt(max(0,L1*L1-x*x))
 e=p+n*x+k*y;aim_joint(u,l,e-p);aim_joint(l,h,p+n*D-l.head)
def wrist_to_q(q):
 h=bone('hand_r');cur=sword.matrix_world.to_3x3().normalized().to_quaternion();dq=q@cur.inverted();R=a.matrix_world.to_3x3().normalized();rot=R.inverted()@dq.to_matrix()@R
 h.matrix=Matrix.Translation(h.head)@rot.to_4x4()@Matrix.Translation(-h.head)@h.matrix;update()
def capfit(t):
 b=a.pose.bones['CTRL_Armor.R'];cl=bone('clavicle_r');up=bone('upperarm_r')
 dc=(cl.matrix.to_3x3()@cl.bone.matrix_local.to_3x3().inverted()).to_quaternion();du=(up.matrix.to_3x3()@up.bone.matrix_local.to_3x3().inverted()).to_quaternion()
 q=dc.slerp(du,.4+.10*t);p=up.head.copy();b.matrix=Matrix.Translation(p)@q.to_matrix().to_4x4()@Matrix.Translation(-b.bone.head_local)@b.bone.matrix_local;update()
def desired_q(i,grip,base_x):
 # perspective-correct screen direction. +Y is the continuously tracked upper tip.
 theta=math.radians(curve(i,[(34,90),(49,76),(68,56),(102,55)]))
 X,Y,Z=cbasis();p=cam.matrix_world.inverted()@grip;dep=-p.z
 # z component away from camera. correction ensures projected pixel slope is tan(theta)
 dz=-curve(i,[(34,0),(49,.14),(68,.30),(102,.30)])
 dy=math.sin(theta)-p.y/dep*dz;dx=math.cos(theta)-p.x/dep*dz
 sy=(X*dx+Y*dy+Z*dz).normalized()
 # camera-facing blade normal reduced to thin profile with some broad face visible.
 vx=(cam.matrix_world.translation-grip).normalized();vx=(vx-sy*vx.dot(sy)).normalized()
 edge=sy.cross(vx).normalized()
 old=(base_x-sy*base_x.dot(sy)).normalized()
 # select edge sign continuously from original handedness
 if edge.dot(old)<0:edge=-edge
 # normal initially remains same as old, final |dot(normal,view)| ~.25.
 norm=(edge*.96+vx*(.28 if old.dot(vx)>=0 else -.28)).normalized()
 g=curve(i,[(34,0),(49,.3),(68,1),(102,1)])
 nx=old.lerp(norm,g).normalized();nz=nx.cross(sy).normalized();nx=sy.cross(nz).normalized()
 return Matrix((nx,sy,nz)).transposed().to_quaternion()
def support():
 t,_=tree(bpy.data.objects['TITAN.shell.R']);best=(1e9,None)
 for o in sword.children_recursive:
  if not o.name.startswith(('Line001','Line003','Box004','Box036')):continue
  vs,_=meshpts(o)
  for p in vs:
   h=t.find_nearest(p)
   if h[3]<best[0]:best=(h[3],h[0]-p)
 return best
def blade_collision():
 cap,_=tree(bpy.data.objects['TITAN.shell.R']);face,_=tree(bpy.data.objects['TITAN.face'])
 ov=0;fv=0;gap=1e9
 for o in sword.children_recursive:
  if not o.name.startswith(('Line001','Line003','Box004','Box036')):continue
  bt,vs=tree(o);ov+=len(bt.overlap(cap));fv+=len(bt.overlap(face))
  gap=min(gap,min(cap.find_nearest(p)[3] for p in vs))
 return ov,fv,gap
def avoid_cap(i,base_x):
 X,Y,Z=cbasis();ov,fv,gap=blade_collision()
 if ov==0 and fv==0:return
 # Search smallest collision-free depth offset from the prior pose, with the exact same hand-relative grasp.
 bs=[bone(n) for n in ('upperarm_r','lowerarm_r','hand_r')]+[a.pose.bones['CTRL_Armor.R']]
 original=[b.matrix_basis.copy() for b in bs];w0=a.matrix_world@bone('hand_r').head
 best=(1e8,None);t=curve(i,[(34,0),(49,.78),(68,1),(102,1)])
 def trial(off):
  for b,m in zip(bs,original):b.matrix_basis=m
  update();arm_to(a.matrix_world.inverted()@(w0+off));wrist_to_q(desired_q(i,sword.matrix_world.translation,base_x));capfit(t)
  wrist_to_q(desired_q(i,sword.matrix_world.translation,base_x))
  o,f,g=blade_collision()
  # Collision-free takes priority; a short residual gap is more honest than intersection.
  cost=20000*f+200*o+abs(g-.015)*8+off.length*.35
  return cost,[b.matrix_basis.copy() for b in bs],o,f,g
 # try toward camera first, then small lateral correction if required. No camera/prop-only transform.
 for sx in (0,-.08,.06):
  for dz in (0,.04,.08,.12,.16,.20,.25,.31,.39,.47,-.05,-.11):
   off=Z*dz+X*sx
   r=trial(off)
   if r[0]<best[0]:best=(r[0],r)
   if r[2]==0 and r[3]==0 and r[4]<.035:break
  if best[1] and best[1][2]==0 and best[1][3]==0 and best[1][4]<.035:break
 for b,m in zip(bs,best[1][1]):b.matrix_basis=m
 update()
def fix_sword(i,base_x):
 if i<=34:return
 t=curve(i,[(34,0),(49,.78),(68,1),(102,1)])
 X,Y,Z=cbasis()
 # Grip in front of right shoulder, rising as wrist bends. Solve wrist position, not sword translation.
 cap=meshpts(bpy.data.objects['TITAN.shell.R'])[0]
 # target near upper half of cap, slightly left and toward camera, avoiding face.
 center=a.matrix_world@bone('upperarm_r').head
 size=root.scale.x/.1686
 g0=sword.matrix_world.translation.copy()
 target=center+X*(-.22*size)+Y*(.015*size)+Z*(.35*size)
 target=g0.lerp(target,t)
 for _ in range(4):
  q=desired_q(i,sword.matrix_world.translation,base_x);wrist_to_q(q)
  err=target-sword.matrix_world.translation
  wrist=a.matrix_world@bone('hand_r').head
  arm_to(a.matrix_world.inverted()@(wrist+err));wrist_to_q(q);capfit(t)
 # approach actual shoulder with small translation along depth/normal; preserve blade angle.
 if t>.75:
  for _ in range(3):
   gap,d=support()
   if gap<.025 or d is None:break
   step=d.normalized()*min(.065,(gap-.025)*.72)*smooth((t-.75)/.25)
   step-=Y*max(0,step.dot(Y))*.8
   step-=X*max(0,step.dot(X))*.85
   wrist=a.matrix_world@bone('hand_r').head
   q=desired_q(i,sword.matrix_world.translation,base_x)
   arm_to(a.matrix_world.inverted()@(wrist+step));wrist_to_q(q);capfit(t)
 wrist_to_q(desired_q(i,sword.matrix_world.translation,base_x))
 if i>=54:avoid_cap(i,base_x)
def camstate():
 return [float(v) for row in cam.matrix_world for v in row]+[cam.data.lens,cam.data.shift_x,cam.data.shift_y,cam.data.sensor_width,cam.data.sensor_height,cam.data.clip_start,cam.data.clip_end]
def snapshot():
 return {'root':(root.location.copy(),root.rotation_quaternion.copy(),root.scale.copy()),'bones':{n:bone(n).matrix_basis.copy() for n in ('upperarm_r','lowerarm_r','hand_r')},'cap':a.pose.bones['CTRL_Armor.R'].matrix_basis.copy(),'cam':camstate(),'face':[float(a[k]) for k in ('JawOpen','Smirk','Blink','FaceBrow')],'blade_x':sword.matrix_world.to_3x3().col[0].normalized()}
before=[]
for f in range(1,N+1):sc.frame_set(f);update();before.append(snapshot())
# choose reference facing normal from first lifting frame. Stable side sign across shot; no arbitrary flip.
base_x=before[34]['blade_x']
data=[]
for i in range(N):
 f=i+1;sc.frame_set(f);update()
 b=before[i]
 assert max(abs(x-y) for x,y in zip(camstate(),b['cam']))<1e-7
 if shot=='A4' and i>34:
  root.location,root.rotation_quaternion,root.scale=b['root']
  for n,m in b['bones'].items():bone(n).matrix_basis=m
  a.pose.bones['CTRL_Armor.R'].matrix_basis=b['cap'];update()
  fit(i);fix_sword(i,base_x)
  for ch in ('location','scale'):root.keyframe_insert(ch,frame=f)
  for p in (bone('upperarm_r'),bone('lowerarm_r'),bone('hand_r'),a.pose.bones['CTRL_Armor.R']):
   for ch in ('location','rotation_quaternion','scale'):p.keyframe_insert(ch,frame=f,group=p.name)
 # projected grip/tip from actual world matrix. + tip = same blade as beginning, no flip.
 g=sword.matrix_world.translation;tip=sword.matrix_world@Vector((0,2.004,0));gu=uv(g);tu=uv(tip)
 dx=(tu.x-gu.x)*960;dy=(gu.y-tu.y)*540;angle=math.degrees(math.atan2(dy,dx))
 vdir=(cam.matrix_world.translation-g).normalized();dot=abs(sword.matrix_world.to_3x3().col[0].normalized().dot(vdir))
 bb,sw=fit_measure()
 fr={'scene_frame':f,'4k_frame':i+(0 if shot=='A1' else 229),'head_bbox':bb,'shoulder_width':sw,'grip_uv':list(gu),'positive_tip_uv':list(tu),'positive_tip_angle_deg':angle,'blade_face_dot':dot,'axis_world':list(sword.matrix_world.to_3x3().col[1].normalized()),'cam_diff':max(abs(x-y) for x,y in zip(camstate(),b['cam'])),'face_diff':max(abs(float(a[k])-x) for k,x in zip(('JawOpen','Smirk','Blink','FaceBrow'),b['face']))}
 if f in (1,20,35,42,50,60,71,85,N) or (shot=='A4' and i>=34):
  st,_=tree(bpy.data.objects['TITAN.shell.R']);ft,_=tree(bpy.data.objects['TITAN.face']);ov=0;sd=1e9;so=0
  for ob in sword.children_recursive:
   if ob.name.startswith(('Line001','Line003','Box004','Box036')):
    bt,bp=tree(ob);ov+=len(bt.overlap(ft));so+=len(bt.overlap(st));sd=min(sd,min(st.find_nearest(p)[3] for p in bp))
  fr['blade_face_overlap_pairs']=ov;fr['blade_shoulder_overlap_pairs']=so;fr['blade_shoulder_min_m']=sd
  if f in (1,20,35,42,50,60,71,85,N):print('FIT',shot,json.dumps(fr),flush=True)
 data.append(fr)
sc.frame_set(1);update()
assert not any(o.name.startswith(('titan/','hero/')) or 'gauntlet' in o.name.lower() or 'gems' in o.name.lower() for o in sc.objects)
bpy.ops.file.pack_all();sc.render.filepath=str(W/'renders'/shot/'f_')
bpy.ops.wm.save_as_mainfile(filepath=str(W/f'{shot}_titan.blend'),compress=True)
(W/'qa'/f'{shot}_revise.json').write_text(json.dumps({'material':mat,'frames':data},indent=2))
for f in ([1,49,106] if shot=='A1' else [20,35,42,50,60,71,85,103]):
 sc.frame_set(f);sc.render.filepath=str(W/'preview'/f'{shot}_{f:03}.png');bpy.ops.render.render(write_still=True)
print('BUILD_OK',shot,flush=True)
