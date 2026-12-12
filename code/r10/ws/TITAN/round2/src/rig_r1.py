import bpy, math, json, pathlib, re
from mathutils import Vector, Matrix, Quaternion
from math import radians as rad
from collections import defaultdict
W=pathlib.Path(__file__).resolve().parent.parent
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
bpy.context.preferences.filepaths.save_version=0
bpy.ops.import_scene.gltf(filepath=str(W/'assets/character/scene.gltf'))
arm=next(o for o in bpy.data.objects if o.type=='ARMATURE')
body=[o for o in bpy.data.objects if o.type=='MESH' and o.vertex_groups]
body.sort(key=lambda x:x.name)
for o,n in zip(body,['TITAN.body','TITAN.gauntlet','TITAN.gems','TITAN.face','TITAN.helmet']):
 o.name=n
 o.data.name=n
 for m in o.modifiers:
  if m.type=='ARMATURE':m.use_deform_preserve_volume=True
helmet=body[-1];helmet.hide_render=True;helmet.hide_set(True)
arm.name='TITAN_RIG'
# Asset is 21.35 Blender units tall; retain native rig/rest transforms, scale top-level hierarchy uniformly.
def empty(name,loc=(0,0,0)):
 o=bpy.data.objects.new(name,None);scene.collection.objects.link(o);o.location=loc;return o
root=empty('TITAN_ROOT')
orig=set(bpy.data.objects)-{root}
for o in orig:
 if o.parent is None:
  mw=o.matrix_world.copy();o.parent=root;o.matrix_world=mw
root.scale=(3.6/21.3494,)*3
bpy.context.view_layer.update()
# Targeted body shoulder/elbow weight repair, weld UV duplicate samples for stable seam weights.
# Never overwrite original asset; only the imported body mesh.
o=body[0];m=o.data
clusters=defaultdict(list)
for v in m.vertices:clusters[tuple(round(x,3) for x in v.co)].append(v.index)
groups=list(clusters.values());idx={i:k for k,vv in enumerate(groups) for i in vv}
adj=[set() for _ in groups]
for e in m.edges:
 i,j=map(idx.get,e.vertices)
 if i!=j:adj[i].add(j);adj[j].add(i)
weights=[];region=[]
for vv in groups:
 v=m.vertices[vv[0]];p=o.matrix_world@v.co
 w=defaultdict(float)
 for i in vv:
  for g in m.vertices[i].groups:w[g.group]+=g.weight/len(vv)
 weights.append(dict(w))
 # limited to shoulder and elbow, outside chest and hand/forearm armor
 region.append(0.31<abs(p.x)<.91 and 2.18<p.z<3.32)
original=[w.copy() for w in weights]
for _ in range(10):
 result=[]
 for k,w in enumerate(weights):
  if not region[k] or not adj[k]:result.append(w);continue
  z=defaultdict(float)
  for g,x in w.items():z[g]+=.32*x
  for j in adj[k]:
   for g,x in weights[j].items():z[g]+=.60*x/len(adj[k])
  for g,x in original[k].items():z[g]+=.08*x
  result.append(dict(z))
 weights=result
for k,vv in enumerate(groups):
 if not region[k]:continue
 w=weights[k];w={g:x for g,x in w.items() if x>0.001};total=sum(w.values())
 for i in vv:
  for g in list(m.vertices[i].groups):o.vertex_groups[g.group].remove([i])
  for g,x in w.items():o.vertex_groups[g].add([i],x/total,'REPLACE')
# Locally rigidize upper shoulder gold shell to clavicle, based on rest region and source bone dominance.
# Retain transition weights for the adjacent sleeve / deltoid.
for k,vv in enumerate(groups):
 v=m.vertices[vv[0]];p=o.matrix_world@v.co
 if not (.36<abs(p.x)<.91 and 2.80<p.z<3.30):continue
 side='l' if p.x>0 else 'r'
 cg=next(g.index for g in o.vertex_groups if g.name.startswith('clavicle_'+side+'_'))
 src=original[k].get(cg,0)
 if src<.20:continue
 gain=min(.85,max(0,(p.z-2.80)/.17)*min(1,(src-.20)/.22))
 if gain<=0:continue
 w={g:x*(1-gain) for g,x in weights[k].items()};w[cg]=w.get(cg,0)+gain
 w={g:x for g,x in w.items() if x>.001};total=sum(w.values())
 for i in vv:
  for g in list(m.vertices[i].groups):o.vertex_groups[g.group].remove([i])
  for g,x in w.items():o.vertex_groups[g].add([i],x/total,'REPLACE')
print('WEIGHT_REPAIR',sum(len(groups[k]) for k in range(len(groups)) if region[k]),flush=True)
# Corrective smooth, locally mask shoulder/armpit/elbow; preserve rest form via ORCO.
mask=o.vertex_groups.new(name='QA_ShoulderCorrective')
for v in m.vertices:
 p=o.matrix_world@v.co
 if .32<abs(p.x)<.96 and 2.12<p.z<3.27:
  w=min(1,(abs(p.x)-.32)/.08,(.96-abs(p.x))/.08,(p.z-2.12)/.10,(3.27-p.z)/.10)
  mask.add([v.index],w,'REPLACE')
cs=o.modifiers.new('Shoulder/armpit corrective', 'CORRECTIVE_SMOOTH')
cs.factor=.65;cs.iterations=10;cs.vertex_group=mask.name;cs.rest_source='ORCO'
# Separate main facial skin material from eyes and teeth using weighted surface connectivity.
fo=body[3];fm=fo.data
skinmat=fm.materials[0].copy();skinmat.name='TITAN Skin • warmer purple';fm.materials.append(skinmat)
# main head surface connected by coincident vertices / edges
parents=list(range(len(fm.vertices)));lookup={}
def find(i):
 while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
 return i
def join(i,j):parents[find(j)]=find(i)
for v in fm.vertices:
 key=tuple(round(x,3) for x in v.co)
 if key in lookup:join(v.index,lookup[key])
 else:lookup[key]=v.index
for e in fm.edges:join(*e.vertices)
parts=defaultdict(list)
for v in fm.vertices:parts[find(v.index)].append(v.index)
skin=set(max(parts.values(),key=len))
for f in fm.polygons:
 if all(i in skin for i in f.vertices):f.material_index=1
nt=skinmat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
bc=bs.inputs['Base Color'];mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.inputs[2].default_value=(1,.72,.9,1)
if bc.is_linked:nt.links.new(bc.links[0].from_socket,mix.inputs[1])
else:mix.inputs[1].default_value=bc.default_value
nt.links.new(mix.outputs[0],bc)
bs.inputs['Subsurface Weight'].default_value=.08
bs.inputs['Subsurface Scale'].default_value=.025
# no global change to eyes/teeth
# Prefix map, preserving original weighted joint names.
def bone(prefix):
 return next(p for p in arm.pose.bones if p.name.startswith(prefix+'_') or p.name==prefix)
def eb(prefix):
 return arm.data.edit_bones[bone_names[prefix]]
names=['pelvis','spine_01','spine_02','spine_03','spine_04','spine_05','neck_01','neck_02','head','C_jaw']
for side in 'lr':
 names += [f'{a}_{side}' for a in ('clavicle','upperarm','lowerarm','hand','weapon','thigh','calf','foot','ball')]
bone_names={n:bone(n).name for n in names}
# IK bones use original joint centers. Change leg rest axes only, no joint centers / weights.
bpy.context.view_layer.objects.active=arm
bpy.ops.object.mode_set(mode='EDIT')
for side in 'lr':
 th,ca,fo=[eb(f'{a}_{side}') for a in ('thigh','calf','foot')]
 th.tail=ca.head.copy();ca.tail=fo.head.copy()
 # consistent bend plane: projected original knee-to-ankle direction
 axis=(ca.head-th.head).cross(fo.head-ca.head)
 if axis.length<.001:axis=Vector((1,0,0))
 th.align_roll(axis);ca.align_roll(axis)
 ca.use_connect=True
 for label,point in [('Foot_IK',fo.head.copy()),('Knee_Pole',ca.head.copy()+Vector((0,-80,0)))]:
  b=arm.data.edit_bones.new(f'CTRL_{label}.{side.upper()}')
  b.head=point;b.tail=point+Vector((0,0,8));b.use_deform=False
  b.parent=None
# For left-hand following, use two real joint-to-joint rest axes; right arm unchanged.
u,l,h=[eb(a+'_l') for a in ('upperarm','lowerarm','hand')]
u.tail=l.head.copy();l.tail=h.head.copy();l.use_connect=True
ax=(l.head-u.head).cross(h.head-l.head)
if ax.length>.001:u.align_roll(ax);l.align_roll(ax)
b=arm.data.edit_bones.new('CTRL_Grip_L');b.head=h.head.copy();b.tail=b.head+Vector((0,0,8));b.use_deform=False;b.parent=eb('hand_r')
bpy.ops.object.mode_set(mode='OBJECT')
bpy.context.view_layer.update()
# Non-stretch two-bone IK with explicit pole. Calibrate pole offset against rest knee.
ik={}
for side in 'lr':
 ca=bone('calf_'+side);c=ca.constraints.new('IK');c.name='Foot IK (2 bone, no stretch)'
 c.target=arm;c.subtarget='CTRL_Foot_IK.'+side.upper()
 c.pole_target=arm;c.pole_subtarget='CTRL_Knee_Pole.'+side.upper();c.chain_count=2;c.use_stretch=False
 c.influence=1
 for p in (bone('thigh_'+side),ca):p.ik_stretch=0
 target=ca.bone.head_local.copy()
 best=None
 for i in range(72):
  c.pole_angle=-math.pi+2*math.pi*i/72
  bpy.context.view_layer.update()
  e=(ca.head-target).length
  if best is None or e<best[0]:best=(e,c.pole_angle)
 c.pole_angle=best[1];ik[side]=c
 bpy.context.view_layer.update()
 print('IK_CAL',side,best,flush=True)
# Face sliders are bone drivers; rotation axes transformed from the armature X axis into bone local.
arm['JawOpen']=0.;arm['Blink']=0.;arm['Smirk']=0.;arm['FaceBrow']=0.
for n in ('JawOpen','Blink','Smirk','FaceBrow'):
 arm.id_properties_ui(n).update(min=0,max=1,soft_min=0,soft_max=1)
def driver(p,channel,i,prop,coef):
 f=p.driver_add(channel,i);d=f.driver;d.type='SCRIPTED';v=d.variables.new();v.name='v';v.type='SINGLE_PROP';v.targets[0].id=arm;v.targets[0].data_path='["'+prop+'"]';d.expression=f'v*({coef:.9f})'
def loc_driver(p,prop,xyz):
 v=p.bone.matrix_local.to_3x3().inverted()@Vector(xyz)
 for i,c in enumerate(v):driver(p,'location',i,prop,c)
jaw=bone('C_jaw');jaw.rotation_mode='XYZ'
axis=jaw.bone.matrix_local.to_3x3().inverted()@Vector((1,0,0))
for i,c in enumerate(axis):driver(jaw,'rotation_euler',i,'JawOpen',c*rad(14))
for s in 'LR':
 for p in arm.pose.bones:
  if p.name.startswith(s+'_eye_lid_upper_mid_'):loc_driver(p,'Blink',(0,0,-.48))
  if p.name.startswith(s+'_eye_lid_lower_mid_'):loc_driver(p,'Blink',(0,0,.20))
  if p.name.startswith(s+'_lip_corner_'):loc_driver(p,'Smirk',((.36 if s=='L' else -.36),.06,.82 if s=='R' else .29))
  if p.name.startswith(s+'_brow_mid_'):loc_driver(p,'FaceBrow',(0,-.13,-.23))
# Preserve full sword parts and textures. World-bake all sword meshes into a handle-centered local space.
pre=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(W/'assets/sword/scene.gltf'))
bpy.context.view_layer.update()
added=set(bpy.data.objects)-pre
sword_mesh=[o for o in added if o.type=='MESH']
sword=empty('TITAN_SWORD_GRIP')
grip=Vector((0,0,8.16));factor=3.8/529.75
for o in sword_mesh:
 mw=o.matrix_world.copy()
 o.parent=sword;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix.Identity(4)
 o.data.transform(Matrix.Scale(factor,4)@Matrix.Translation(-grip)@mw)
for o in added:
 if o.type!='MESH':bpy.data.objects.remove(o,do_unlink=True)
sword['GripMode']=0 # right=0; two-hand =1
arm['TwoHandGrip']=0.
arm.id_properties_ui('TwoHandGrip').update(min=0,max=1)
# Parent-independent sword control: Child Of to actual right hand. On attach, calibrate inverse.
co=sword.constraints.new('CHILD_OF');co.name='Right hand / grip center';co.target=arm;co.subtarget=bone('hand_r').name;co.influence=0
# Left wrist follow in same armature, avoids object dependency cycle.
lc=bone('lowerarm_l').constraints.new('IK');lc.name='Two hand IK';lc.target=arm;lc.subtarget='CTRL_Grip_L';lc.chain_count=2;lc.use_stretch=False;lc.influence=0
hc=bone('hand_l').constraints.new('COPY_ROTATION');hc.name='Two hand wrist';hc.target=arm;hc.subtarget='CTRL_Grip_L';hc.target_space='POSE';hc.owner_space='POSE';hc.influence=0
for c in (lc,hc):
 fc=c.driver_add('influence');dr=fc.driver;dr.type='SCRIPTED';v=dr.variables.new();v.name='v';v.type='SINGLE_PROP';v.targets[0].id=arm;v.targets[0].data_path='["TwoHandGrip"]';dr.expression='v'
# Use world matrices for pose setting; armature local space is canonical.
def update():bpy.context.view_layer.update()
def rot(p,axis,degrees):
 p.rotation_mode='QUATERNION'
 a=p.bone.matrix_local.to_3x3().inverted()@Vector(axis)
 p.rotation_quaternion=Quaternion(a,rad(degrees));update()
def move(p,xyz):
 p.location=p.bone.matrix_local.to_3x3().inverted()@Vector(xyz);update()
def set_dir(p,child,direction):
 old=child.head-p.head;direction=Vector(direction)
 if old.length<1e-6 or direction.length<1e-6:return
 delta=old.normalized().rotation_difference(direction.normalized())
 m=p.matrix.copy();p.matrix=Matrix.Translation(p.head)@delta.to_matrix().to_4x4()@Matrix.Translation(-p.head)@m;update()
def arm_to(side,target,pole):
 u,l,h=[bone(x+'_'+side) for x in ('upperarm','lowerarm','hand')]
 a=u.head.copy();q=Vector(target);d=q-a;L1=(l.head-a).length;L2=(h.head-l.head).length
 n=d.normalized();D=min(d.length,L1+L2-.01);D=max(D,abs(L1-L2)+.01)
 pp=Vector(pole)-a;perp=pp-n*pp.dot(n)
 if perp.length<.001:perp=Vector((0,1,0))-n*n.y
 perp.normalize();x=(L1*L1-L2*L2+D*D)/(2*D);y=math.sqrt(max(0,L1*L1-x*x));el=a+n*x+perp*y
 set_dir(u,l,el-a);set_dir(l,h,a+n*D-l.head)
 return (h.head-q).length
# Palm center approximated by hand+weapon bone positions; orient local sword Y along grip axis.
def palm(side):
 h=bone('hand_'+side);p=bone('weapon_'+side)
 return arm.matrix_world@p.head
def grip_hand(side,axis_world):
 h=bone('hand_'+side)
 get=lambda n:bone(n+'_'+side)
 ix=get('index_01');pk=get('pinky_01');mi=get('middle_01')
 a=(ix.head-pk.head).normalized();b=mi.head-h.head;b=(b-a*b.dot(a)).normalized();c=a.cross(b).normalized()
 wa=arm.matrix_world.to_3x3().inverted()@Vector(axis_world);wa.normalize()
 # palm points towards grip/forward, avoid aligning with blade axis
 wb=Vector((0,-1,0));wb=(wb-wa*wb.dot(wa)).normalized()
 wc=wa.cross(wb).normalized()
 M=Matrix((wa,wb,wc)).transposed()@Matrix((a,b,c)).transposed().inverted()
 h.matrix=Matrix.Translation(h.head)@M.to_4x4()@Matrix.Translation(-h.head)@h.matrix;update()
 # curl fingers around local palm using measured segment direction toward thumb side
 for name in ('index','middle','ring','pinky'):
  for k in (1,2):
   p=get(f'{name}_{k:02d}');ch=get(f'{name}_{k+1:02d}')
   d=ch.head-p.head
   if d.length<1e-6:continue
   # pivot around palm width, choose curl toward inward-facing palm normal
   w=wa.copy()
   sign=1 if d.cross(w).dot(wc)>0 else -1
   q=Quaternion(w,rad(sign*((10 if k==1 else 12) if side=='l' else (35 if k==1 else 48))))
   p.matrix=Matrix.Translation(p.head)@q.to_matrix().to_4x4()@Matrix.Translation(-p.head)@p.matrix;update()
def attach(axis):
 co.influence=0;update()
 p=palm('r');y=Vector(axis).normalized();x=Vector((0,-1,0));x=(x-y*x.dot(y)).normalized();z=x.cross(y).normalized()
 sword.matrix_world=Matrix.Translation(p)@Matrix((x,y,z)).transposed().to_4x4()
 update()
 co.inverse_matrix=(arm.matrix_world@bone('hand_r').matrix).inverted()
 co.influence=1;update()
def reset():
 co.influence=0
 arm['TwoHandGrip']=0.;sword['GripMode']=0;arm.update_tag();update()
 for p in arm.pose.bones:
  if p.name!='CTRL_Grip_L':p.matrix_basis=Matrix.Identity(4)
 for k in ('JawOpen','Blink','Smirk','FaceBrow'):arm[k]=0.
 arm.update_tag();update()
def control_to(name,worldpos):
 p=arm.pose.bones[name];m=p.matrix.copy();m.translation=arm.matrix_world.inverted()@Vector(worldpos);p.matrix=m;update()
def local_from_world(v):return arm.matrix_world.inverted()@Vector(v)
def world_from_local(v):return arm.matrix_world@Vector(v)
def pose(label):
 reset()
 sword.hide_render=(label=='T')
 for o in sword_mesh:o.hide_render=(label=='T')
 if label=='T':
  for side,s in [('l',1),('r',-1)]:
   u,l,h=[bone(x+'_'+side) for x in ('upperarm','lowerarm','hand')]
   set_dir(bone('clavicle_'+side),u,(s,0,.18));set_dir(u,l,(s,0,0));set_dir(l,h,(s,0,0))
  return
 if label in ('f0','f60','blink','f248'):
  move(bone('pelvis'),(0,0,-9 if label=='f248' else -3))
  for i in range(1,6):rot(bone('spine_%02d'%i),(1,0,0),4.3 if label=='f248' else 1.7)
  rot(bone('neck_01'),(1,0,0),-5 if label=='f248' else -3)
  rot(bone('head'),(0,1,0),-7 if label=='f0' else 0)
  arm['Smirk']=.75 if label=='f0' else .23
  arm['JawOpen']=.62 if label=='f60' else (.42 if label=='f248' else .0)
  arm['Blink']=1. if label=='blink' else .0
  arm['FaceBrow']=.30
  arm.update_tag();update()
  for side,sign in [('r',-1),('l',1)]:
   set_dir(bone('clavicle_'+side),bone('upperarm_'+side),(sign,-.10,.25))
  # wrist positions relative to posed shoulder, forward (negative y) and down
  for side,s in [('r',-1),('l',1)]:
   u=bone('upperarm_'+side)
   off=Vector((s*(30 if side=='r' else 20),-32 if side=='r' else -13,-16 if side=='r' else (-37 if label=='f248' else -45)))
   arm_to(side,u.head+off,u.head+Vector((s*48,18,-12)))
  grip_hand('r',(-.08,0,1))
  attach((-.08,0,1))
 else:
  move(bone('pelvis'),(0,0,-4))
  for side,s in [('r',-1),('l',1)]:
   control_to('CTRL_Foot_IK.'+side.upper(),world_from_local(bone('foot_'+side).bone.head_local+Vector((s*5,0,4))))
  for i in range(1,6):rot(bone('spine_%02d'%i),(1,0,0),-1.0)
  h=bone('head');rot(h,(1,0,0),6);arm['JawOpen']=.45;arm['FaceBrow']=.7
  arm.update_tag();update()
  # Raised hands around sword center, elbows splayed.
  for side,sign in [('r',-1),('l',1)]:
   set_dir(bone('clavicle_'+side),bone('upperarm_'+side),(sign,.10,1.0))
  u=bone('upperarm_r')
  arm_to('r',Vector((-10,-10,222)),u.head+Vector((-45,12,28)))
  grip_hand('r',(1,.1,.13))
  attach((1,.1,.13))
  # Left hand reaches secondary grip, actual wrist adjusted by hand->weapon offset.
  axis=sword.matrix_world.to_3x3()@Vector((0,1,0));axis.normalize()
  goal=sword.matrix_world.translation+axis*.28
  for _ in range(3):
   offset=palm('l')-(arm.matrix_world@bone('hand_l').head)
   arm_to('l',local_from_world(goal-offset),bone('upperarm_l').head+Vector((45,12,28)))
   grip_hand('l',axis)
  arm.pose.bones['CTRL_Grip_L'].matrix=bone('hand_l').matrix.copy();update()
  arm['TwoHandGrip']=1.;sword['GripMode']=1;arm.update_tag();update()
 update()
# Camera/light stage independent of old master.
def camera(name,pos,at,lens):
 data=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);o.location=pos;o.rotation_euler=(Vector(at)-o.location).to_track_quat('-Z','Y').to_euler();data.lens=lens;return o
cam_full=camera('QA_full',(4.8,-10,4.2),(0,0,1.85),43)
cam_front=camera('QA_front',(0,-4.9,2.7),(0,0,2.86),51)
cam_detail=camera('QA_detail',(1.25,-3.4,2.95),(0,0,2.91),53)
cam_f248=camera('QA_f248',(1.65,-4.65,2.65),(0,-.20,2.72),49)
cam_side=camera('QA_side',(3.4,-2.8,2.75),(0,0,2.58),50)
cam_over=camera('QA_overhead',(2.4,-7.7,1.4),(0,0,2.35),39)
def light(name,loc,power,size,color,target):
 d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=color
 o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
light('Warm rim',(-3,2.5,5),1200,3.0,(1,.74,.46),(0,0,2.2))
light('Soft key',(-3,-4,5),850,3.5,(1,.85,.74),(0,0,2.3))
light('Cool fill',(4,-2,3.6),500,4,(.83,.85,1),(0,0,2.0))
scene.world=bpy.data.worlds.new('QA ambient');scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.12,.13,.16,1);scene.world.node_tree.nodes['Background'].inputs[1].default_value=.45
scene.render.engine='BLENDER_EEVEE_NEXT';scene.eevee.taa_render_samples=16
scene.render.resolution_x=960;scene.render.resolution_y=540;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
scene.view_settings.view_transform='AgX';scene.render.fps=30
# Save reusable blend with pose keys for T + samples; no raw reference images loaded.
# Evaluate and record original weight retention, IK residual, face movement and extreme edge strain.
def vertices(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
 arr=[ev.matrix_world@v.co for v in me.vertices];ev.to_mesh_clear();return arr
reset();rest={o.name:vertices(o) for o in body}
records={}
def qa(label):
 r={}
 for o in body[:-1]:
  a=rest[o.name];b=vertices(o)
  ratios=[]
  for e in o.data.edges:
   i,j=e.vertices;den=(a[i]-a[j]).length
   if den>.002:ratios.append((b[i]-b[j]).length/den)
  ratios.sort()
  r[o.name]={'verts':len(b),'edge_p99':ratios[int(.99*(len(ratios)-1))],'edge_max':max(ratios),'edges_gt2':sum(x>2 for x in ratios),'mean_move':sum((v-w).length for v,w in zip(a,b))/len(a)}
 r['IK']={s:round((arm.matrix_world@bone('foot_'+s).head-arm.matrix_world@arm.pose.bones['CTRL_Foot_IK.'+s.upper()].head).length,6) for s in 'lr'}
 if label!='T':
  r['right_grip_error_m']=(sword.matrix_world.translation-palm('r')).length
  if label=='f1000':
   axis=sword.matrix_world.to_3x3()@Vector((0,1,0));axis.normalize();r['left_grip_error_m']=(sword.matrix_world.translation+axis*.28-palm('l')).length
 return r
# Each pose stored via named timeline markers; Child Of inverse changes per pose so use separate pose .blend snapshots, main f0.
for label,cam in [('T',cam_full),('f0',cam_front),('f60',cam_front),('blink',cam_detail),('f248',cam_f248),('f1000',cam_over)]:
 pose(label);scene.camera=cam;records[label]=qa(label);print('POSE_QA',label,json.dumps(records[label]),flush=True)
 scene.render.filepath=str(W/'renders'/f'{label}.png')
 bpy.ops.file.pack_all()
 bpy.ops.wm.save_as_mainfile(filepath=str(W/f'pose_{label}.blend'),compress=True)
 bpy.ops.render.render(write_still=True)
 if label in ('f60','f248','f1000'):
  # close view on torso, front and side, for material/weight review
  scene.camera=cam_detail
  scene.render.filepath=str(W/'renders'/f'{label}_detail.png')
  bpy.ops.render.render(write_still=True)
  scene.camera=cam_side
  scene.render.filepath=str(W/'renders'/f'{label}_side.png')
  bpy.ops.render.render(write_still=True)
pose('f0');scene.camera=cam_front
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(W/'TITAN_rigged.blend'),compress=True)
(W/'qa.json').write_text(json.dumps(records,indent=2))
print('BUILD_DONE',flush=True)
