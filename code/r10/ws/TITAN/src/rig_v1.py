import bpy, math, json, pathlib, re
from mathutils import Vector, Matrix, Quaternion
from math import radians as rad
W=pathlib.Path(__file__).resolve().parent.parent
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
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
  if p.name.startswith(s+'_eye_lid_upper_mid_'):loc_driver(p,'Blink',(0,0,-.66))
  if p.name.startswith(s+'_eye_lid_lower_mid_'):loc_driver(p,'Blink',(0,0,.20))
  if p.name.startswith(s+'_lip_corner_'):loc_driver(p,'Smirk',((.36 if s=='L' else -.36),.06,.55 if s=='R' else .33))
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
sword['GripMode']=0 # right=0; two-hand =1, helper for authored poses
# Parent-independent sword control: Child Of to actual right hand. On attach, calibrate inverse.
co=sword.constraints.new('CHILD_OF');co.name='Right hand / grip center';co.target=arm;co.subtarget=bone('hand_r').name;co.influence=0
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
def attach(axis):
 co.influence=0;update()
 p=palm('r');sword.matrix_world=Matrix.Translation(p)@Vector((0,1,0)).rotation_difference(Vector(axis).normalized()).to_matrix().to_4x4()
 update()
 co.inverse_matrix=(arm.matrix_world@bone('hand_r').matrix).inverted()
 co.influence=1;update()
def reset():
 co.influence=0
 for p in arm.pose.bones:p.matrix_basis=Matrix.Identity(4)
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
   set_dir(u,l,(s,0,0));set_dir(l,h,(s,0,0))
  return
 if label in ('f0','f60','blink','f248'):
  move(bone('pelvis'),(0,0,-9 if label=='f248' else -3))
  for i in range(1,6):rot(bone('spine_%02d'%i),(1,0,0),3.2 if label=='f248' else 1.7)
  rot(bone('neck_01'),(1,0,0),-5 if label=='f248' else -3)
  rot(bone('head'),(0,1,0),-7 if label=='f0' else 0)
  arm['Smirk']=.75 if label=='f0' else .23
  arm['JawOpen']=.62 if label=='f60' else (.42 if label=='f248' else .0)
  arm['Blink']=1. if label=='blink' else .0
  arm['FaceBrow']=.30
  arm.update_tag();update()
  # wrist positions relative to posed shoulder, forward (negative y) and down
  for side,s in [('r',-1),('l',1)]:
   u=bone('upperarm_'+side)
   off=Vector((s*(26 if side=='r' else 20),-35 if side=='r' else -13,-37 if label=='f248' else -45))
   arm_to(side,u.head+off,u.head+Vector((s*48,18,-12)))
  attach((-.08,0,1))
 else:
  move(bone('pelvis'),(0,0,-4))
  for side,s in [('r',-1),('l',1)]:
   control_to('CTRL_Foot_IK.'+side.upper(),world_from_local(bone('foot_'+side).bone.head_local+Vector((s*5,0,4))))
  for i in range(1,6):rot(bone('spine_%02d'%i),(1,0,0),-1.0)
  h=bone('head');rot(h,(1,0,0),6);arm['JawOpen']=.45;arm['FaceBrow']=.7
  arm.update_tag();update()
  # Raised hands around sword center, elbows splayed.
  u=bone('upperarm_r')
  arm_to('r',Vector((-10,-10,222)),u.head+Vector((-45,12,28)))
  attach((1,.1,.13))
  # Left hand reaches secondary grip, actual wrist adjusted by hand->weapon offset.
  axis=sword.matrix_world.to_3x3()@Vector((0,1,0));axis.normalize()
  goal=sword.matrix_world.translation+axis*.28
  for _ in range(3):
   offset=palm('l')-(arm.matrix_world@bone('hand_l').head)
   arm_to('l',local_from_world(goal-offset),bone('upperarm_l').head+Vector((45,12,28)))
  sword['GripMode']=1
 update()
# Camera/light stage independent of old master.
def camera(name,pos,at,lens):
 data=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);o.location=pos;o.rotation_euler=(Vector(at)-o.location).to_track_quat('-Z','Y').to_euler();data.lens=lens;return o
cam_full=camera('QA_full',(4.8,-10,4.2),(0,0,1.85),43)
cam_front=camera('QA_front',(0,-8,2.8),(0,0,2.65),53)
cam_detail=camera('QA_detail',(1.8,-4.8,3.0),(0,0,3.12),65)
cam_over=camera('QA_overhead',(3.3,-8,1.9),(0,0,2.35),39)
def light(name,loc,power,size,color,target):
 d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=color
 o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
light('Warm rim',(-3,2.5,5),1200,3.0,(1,.74,.46),(0,0,2.2))
light('Soft key',(-3,-4,5),850,3.5,(1,.85,.74),(0,0,2.3))
light('Cool fill',(4,-2,3.6),500,4,(.65,.77,1),(0,0,2.0))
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
for label,cam in [('T',cam_full),('f0',cam_front),('f60',cam_front),('blink',cam_detail),('f248',cam_front),('f1000',cam_over)]:
 pose(label);scene.camera=cam;records[label]=qa(label);print('POSE_QA',label,json.dumps(records[label]),flush=True)
 scene.render.filepath=str(W/'renders'/f'{label}.png')
 bpy.ops.file.pack_all()
 bpy.ops.wm.save_as_mainfile(filepath=str(W/f'pose_{label}.blend'),compress=True)
 bpy.ops.render.render(write_still=True)
 if label in ('f60','f248','f1000'):
  # close view on torso, front and side, for material/weight review
  scene.camera=cam_detail if label=='f60' else cam_front
  scene.render.filepath=str(W/'renders'/f'{label}_detail.png')
  bpy.ops.render.render(write_still=True)
pose('f0');scene.camera=cam_front
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(W/'TITAN_rigged.blend'),compress=True)
(W/'qa.json').write_text(json.dumps(records,indent=2))
print('BUILD_DONE',flush=True)
