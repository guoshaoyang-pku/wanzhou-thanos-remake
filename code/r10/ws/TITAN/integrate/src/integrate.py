import bpy, pathlib, json, math, sys
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
from math import radians as rad
W=pathlib.Path(__file__).resolve().parents[1]
P=json.loads((W/'qa/poses.json').read_text())
shot=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'A1'
base=W/'input'/f'{shot}_r10v3.blend'
bpy.ops.wm.open_mainfile(filepath=str(base));bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene;camera=sc.camera;N=106 if shot=='A1' else 103
assert (sc.frame_start,sc.frame_end)==(1,N)
def update():bpy.context.view_layer.update()
def cam_state():
 m=camera.matrix_world;d=camera.data
 return [float(v) for row in m for v in row]+[d.lens,d.shift_x,d.shift_y,d.sensor_width,d.sensor_height,d.clip_start,d.clip_end]
old=[];oldjaw=bpy.data.objects['hero/head continuous manifold'].data.shape_keys.key_blocks['Speech / lower jaw']
for f in range(1,N+1):
 sc.frame_set(f);old.append({'cam':cam_state(),'jaw':float(oldjaw.value),'head':list(bpy.data.objects['titan/head'].matrix_world.translation),'sword':list(bpy.data.objects['titan/sword'].matrix_world.translation)})
sc.frame_set(1)
# Delete entire old character tree, not intro-named terrain and sky.
oldroot=bpy.data.objects['titan'];gone=[oldroot,*oldroot.children_recursive]
removed=[o.name for o in gone]
for o in reversed(gone):bpy.data.objects.remove(o,do_unlink=True)
assert not any(o.name.startswith(('titan/','hero/')) for o in sc.objects)
environment=[o.name for o in sc.objects]
col=bpy.data.collections.new('TITAN | new bare-hand rig');sc.collection.children.link(col)
with bpy.data.libraries.load(str(W/'input/TITAN_rigged.blend'),link=False) as (src,dst):
 dst.objects=[n for n in P['objects'] if n!='Icosphere' and n in src.objects]
for o in dst.objects:
 if o is not None and o.name not in col.objects:col.objects.link(o)
a=bpy.data.objects['TITAN_RIG'];root=bpy.data.objects['TITAN_ROOT'];sword=bpy.data.objects['TITAN_SWORD_GRIP']
# Retain source material, driver, constraints; no studio lights/cameras appended.
bpy.data.objects['TITAN.helmet'].hide_render=True
assert not any('gauntlet' in o.name.lower() or 'gems' in o.name.lower() for o in sc.objects)
assert sword.constraints[0].target==a
# Make camera resolution contract explicit. Camera transform/lens/keyframes remain untouched.
sc.render.engine='BLENDER_EEVEE_NEXT';sc.eevee.taa_render_samples=12
sc.render.resolution_x=960;sc.render.resolution_y=540;sc.render.resolution_percentage=100
sc.render.fps=30;sc.render.fps_base=1
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
sc.render.film_transparent=False
sc.render.filepath=str(W/'renders'/shot/'f_')
a['TwoHandGrip']=0.0; a.animation_data.action=None
for n in ('JawOpen','Smirk','Blink','FaceBrow','TwoHandGrip'):
 a[n]=float(a[n])
root.animation_data_clear();root.rotation_mode='QUATERNION'
rigscale=float(root.scale.x)
def bone(n):return next(b for b in a.pose.bones if b.name.startswith(n+'_'))
def smooth(t):return max(0,min(1,t))**2*(3-2*max(0,min(1,t)))
def curve(x,points):
 if x<=points[0][0]:return points[0][1]
 for (f,p),(g,q) in zip(points,points[1:]):
  if x<=g:return p+(q-p)*smooth((x-f)/(g-f))
 return points[-1][1]
base0=P['TITAN_rigged']['bones'];deep=P['pose_f248']['bones']
# Upright variant preserves crouch arm/hand shape until scripted wrist lift. Keep the native leg IK and relaxed arm.
stand={k:{**v} for k,v in base0.items()}
for n,v in stand.items():
 if n.startswith(('spine_','neck_','pelvis_','head_')):
  v['quat']=[1,0,0,0]
 if n.startswith('pelvis_'):v['loc']=[-3,1,0]
 if n.startswith('CTRL_Foot_IK.'):v['loc']=[5 if n.endswith('.L') else -5,0,0]
# All authored channels are based on accepted round2 poses. No keyframe on driven facial bones.
drivers={fc.data_path for fc in a.animation_data.drivers} if a.animation_data else set()
# not needed to key all auxiliary bones; key changed matrices / ordinary transform channels, with driver-owned channels skipped.
def blend_pose(u,v,t):
 for b in a.pose.bones:
  p=u[b.name];q=v[b.name];b.rotation_mode='QUATERNION' if b.name not in ('C_jaw_86_104',) else b.rotation_mode
  if any(b.path_from_id(ch) in drivers for ch in ('location','rotation_euler','rotation_quaternion')):continue
  b.location=Vector(p['loc']).lerp(Vector(q['loc']),t)
  b.rotation_quaternion=Quaternion(p['quat']).slerp(Quaternion(q['quat']),t)
  b.scale=Vector(p['scale']).lerp(Vector(q['scale']),t)
 update()
def rotate_local_global(b,axis,deg):
 axis=b.bone.matrix_local.to_3x3().inverted()@Vector(axis)
 b.rotation_quaternion=b.rotation_quaternion@Quaternion(axis,rad(deg))
def aim_joint(b,ch,d):
 old=ch.head-b.head;d=Vector(d)
 if old.length<1e-5 or d.length<1e-5:return
 q=old.normalized().rotation_difference(d.normalized())
 b.matrix=Matrix.Translation(b.head)@q.to_matrix().to_4x4()@Matrix.Translation(-b.head)@b.matrix;update()
def arm_to(target,pole):
 u,l,h=[bone(x+'_r') for x in ('upperarm','lowerarm','hand')]
 a0=u.head.copy();t=Vector(target);d=t-a0;L1=(l.head-a0).length;L2=(h.head-l.head).length
 n=d.normalized();D=max(abs(L1-L2)+.01,min(d.length,L1+L2-.01));pp=Vector(pole)-a0;perp=pp-n*pp.dot(n)
 if perp.length<.001:perp=Vector((-1,0,0))-n*(-n.x)
 perp.normalize();x=(L1*L1-L2*L2+D*D)/(2*D);y=math.sqrt(max(0,L1*L1-x*x));el=a0+n*x+perp*y
 aim_joint(u,l,el-a0);aim_joint(l,h,a0+n*D-l.head)
def rigworld(v):return a.matrix_world@Vector(v)
def armspace(v):return a.matrix_world.inverted()@Vector(v)
def world_sword_axis():return (sword.matrix_world.to_3x3()@Vector((0,1,0))).normalized()
def orient_wrist(axis):
 # Rotate hand itself, so the Child-Of keeps palm/finger relative grip, not a floating prop.
 h=bone('hand_r');cur=world_sword_axis();desired=Vector(axis).normalized()
 dq=cur.rotation_difference(desired)
 R=a.matrix_world.to_3x3().normalized()
 q=(R.inverted()@dq.to_matrix()@R).to_quaternion()
 h.matrix=Matrix.Translation(h.head)@q.to_matrix().to_4x4()@Matrix.Translation(-h.head)@h.matrix;update()
def fit_cap(side,t):
 k=side.upper();b=a.pose.bones['CTRL_Armor.'+k];cl=bone('clavicle_'+side);up=bone('upperarm_'+side)
 dc=(cl.matrix.to_3x3()@cl.bone.matrix_local.to_3x3().inverted()).to_quaternion()
 du=(up.matrix.to_3x3()@up.bone.matrix_local.to_3x3().inverted()).to_quaternion()
 q=dc.slerp(du,.40 if t<.1 else .40+.1*t);pivot=up.head.copy()
 b.matrix=Matrix.Translation(pivot)@q.to_matrix().to_4x4()@Matrix.Translation(-b.bone.head_local)@b.bone.matrix_local;update()
def ob_tree(ob):
 ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
 v=[ev.matrix_world@p.co for p in me.vertices];f=[tuple(p.vertices) for p in me.polygons];ev.to_mesh_clear()
 return BVHTree.FromPolygons(v,f),v
def support_gap():
 cap,_=ob_tree(bpy.data.objects['TITAN.shell.R'])
 best=(1e9,None)
 for ob in sword.children_recursive:
  if not ob.name.startswith(('Line001','Line003','Box004','Box036')):continue
  _,vs=ob_tree(ob)
  for p in vs:
   hit=cap.find_nearest(p)
   if hit[3]<best[0]:best=(hit[3],hit[0]-p)
 return best
def settle_shoulder(lift):
 # translate wrist via FK solve, preserve the same sword-to-hand transform.
 if lift<.74:return
 w=bone('hand_r');u=bone('upperarm_r');desired=world_sword_axis()
 gain=smooth((lift-.74)/.26)
 for _ in range(3):
  gap,delta=support_gap()
  if gap<.022 or delta is None:break
  step=delta.normalized()*min(.075,max(0,gap-.022))*.70*gain
  t=armspace(rigworld(w.head)+step)
  arm_to(t,u.head+Vector((-42,-13,-17)));orient_wrist(desired);fit_cap('r',lift)
def apply_pose(i):
 root.location=(0,0,0);root.rotation_quaternion=(1,0,0,0);root.scale=(rigscale,)*3;update()
 if shot=='A1':
  blend_pose(base0,base0,0)
  # f0-f9 screen left, slow return by f30; small syllabic head bob, 1-2 blinks.
  yaw=curve(i,[(0,-20),(9,-23),(30,0),(48,3),(65,-2),(81,1),(105,6)])
  roll=curve(i,[(0,-4),(9,-5),(30,11),(57,8),(80,10),(105,13)])
  pitch=curve(i,[(0,5),(9,6),(30,-1),(42,-4),(49,2),(54,-4),(63,2),(74,-2),(88,3),(98,-3),(105,-1)])
  rotate_local_global(bone('head'),(0,0,1),yaw);rotate_local_global(bone('head'),(0,1,0),roll);rotate_local_global(bone('neck_02'),(1,0,0),pitch)
  # subtle breath distributed across torso
  rotate_local_global(bone('spine_05'),(1,0,0),.8*math.sin(i*.12))
  jaw=0 if i<=9 else max(0,min(1,(old[i]['jaw']-.025)*1.07))
  if i in range(15,22):jaw=max(jaw,.13*math.sin((i-15)/7*math.pi))
  smirk=curve(i,[(0,.92),(9,.88),(22,.58),(48,.20),(69,.50),(82,.28),(105,.40)])
  blink=max(0,1-abs(i-34)/3,1-abs(i-91)/3)
  a['JawOpen']=float(jaw);a['Smirk']=float(smirk);a['Blink']=float(blink);a['FaceBrow']=curve(i,[(0,.45),(32,.35),(49,.65),(77,.48),(105,.60)])
  lift=0
 else:
  # 4K f229 + i. Deepest at f248, upright by f278.
  if i<=19:blend_pose(base0,deep,curve(i,[(0,.35),(19,1)]))
  else:blend_pose(deep,stand,curve(i,[(19,0),(33,.45),(49,1)]))
  rotate_local_global(bone('head'),(0,0,1),curve(i,[(0,-10),(19,-15),(49,8),(102,-5)]))
  rotate_local_global(bone('head'),(0,1,0),curve(i,[(0,-4),(19,6),(49,-3),(102,-5)]))
  rotate_local_global(bone('neck_02'),(1,0,0),curve(i,[(0,2),(19,-4),(38,-7),(49,0),(68,-3),(102,1)]))
  jaw=max(0,min(1,(old[i]['jaw']-.02)*1.02))
  jaw=max(jaw,curve(i,[(0,.12),(14,.53),(19,.78),(27,.40),(40,.20),(49,.12),(102,0)]))
  a['JawOpen']=float(jaw);a['Smirk']=curve(i,[(0,.58),(19,.90),(37,.80),(49,.48),(70,.64),(102,.38)])
  a['Blink']=float(max(0,1-abs(i-32)/3,1-abs(i-83)/3));a['FaceBrow']=.47+.12*math.sin(i*.09)
  lift=curve(i,[(0,0),(34,0),(49,.26),(70,1),(102,1)])
 a.update_tag();update()
 if shot=='A4' and lift>0:
  # solve a bent elbow with wrist near right shoulder, moving continuously from accepted grasp.
  u=bone('upperarm_r');h=bone('hand_r');orig=h.head.copy()
  target=u.head+Vector((-12,-16,13))
  arm_to(orig.lerp(target,lift),u.head+Vector((-42,-13,-17)))
  # axis leans back and to screen-left, resting near shoulder rather than passing through face.
  axis=Vector((-.10,0,1)).lerp(Vector((-.53,.82,.22)),lift).normalized()
  orient_wrist(axis)
  fit_cap('r',lift)
 # Keep left cap tied to shoulder and avoid a separate weapon transform.
 if shot=='A4':fit_cap('l',0)
 # Root orientation used for overall body heading, not changing camera.
 yaw=curve(i,[(0,-5),(30,-1),(105,1)]) if shot=='A1' else curve(i,[(0,-9),(19,-12),(49,-16),(102,-17)])
 root.rotation_quaternion=Quaternion((0,0,1),rad(yaw));update()
 # after yaw orient shaft to exact vertical in early pose; preserve grip.
 if shot=='A1' or lift<.001:orient_wrist((-.07,0,1))
 elif shot=='A4':settle_shoulder(lift)
def evalpts(ob):
 ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
 pts=[ev.matrix_world@v.co for v in me.vertices];ev.to_mesh_clear();return pts
def measure():
 # face projection excludes helmet; shoulder cap projection not whole-body/wings.
 fp=evalpts(bpy.data.objects['TITAN.face']);sp=[p for side in 'LR' for p in evalpts(bpy.data.objects['TITAN.shell.'+side])]
 uv=[world_to_camera_view(sc,camera,p) for p in fp];sv=[world_to_camera_view(sc,camera,p) for p in sp]
 h=(min(v.x for v in uv),min(v.y for v in uv),max(v.x for v in uv),max(v.y for v in uv))
 sh=(min(v.x for v in sv),min(v.y for v in sv),max(v.x for v in sv),max(v.y for v in sv))
 return h,sh
def fit(i):
 # Position character only. Fit in 2D using root x,z and uniform scale, fixed depth. Fit targets are artistic anchors not source measurements.
 if shot=='A1':
  ux=curve(i,[(0,.435),(9,.435),(30,.455),(60,.465),(105,.49)])
  vy=1-curve(i,[(0,.25),(9,.25),(30,.235),(60,.23),(105,.225)])
  sw=curve(i,[(0,.59),(50,.595),(105,.60)])
  ry=-.85
 else:
  ux=curve(i,[(0,.45),(19,.43),(49,.54),(70,.58),(102,.64)])
  vy=1-curve(i,[(0,.30),(19,.39),(49,.22),(70,.215),(102,.225)])
  sw=curve(i,[(0,.55),(19,.58),(49,.61),(70,.63),(102,.64)])
  ry=-.75
 root.location=(0,ry,0);root.scale=(rigscale*1.20,)*3;update()
 # iterative closed-form correction using camera's world right/up, scale factor, head ray.
 for _ in range(4):
  h,b=measure();w=max(.001,b[2]-b[0]);cx=(h[0]+h[2])/2;cy=(h[1]+h[3])/2
  ratio=max(.82,min(1.22,sw/w))
  root.scale*=ratio;update()
  h,b=measure();cx=(h[0]+h[2])/2;cy=(h[1]+h[3])/2
  head=rigworld(bone('head').head);dist=-(camera.matrix_world.inverted()@head).z
  fw=dist*camera.data.sensor_width/camera.data.lens;fh=fw*540/960
  right=camera.matrix_world.to_3x3()@Vector((1,0,0));up=camera.matrix_world.to_3x3()@Vector((0,1,0))
  root.location+=right*((ux-cx)*fw)+up*((vy-cy)*fh)
  update()
 h,b=measure()
 return {'target':[ux,1-vy,sw],'head_uv':[(h[0]+h[2])/2,1-(h[1]+h[3])/2],'head_bbox':list(h),'shoulder_width':b[2]-b[0],'root_loc':list(root.location),'root_scale':root.scale.x/rigscale}
# Keyframe only intended body pose channels, exclude facial bone channels driven by custom props.
# Bake every integer frame; constant grasp relation via Child Of. Preserve exact camera.
def key(f):
 for ch in ('location','rotation_quaternion','scale'):root.keyframe_insert(ch,frame=f,group='TITAN staging')
 for n in ('JawOpen','Smirk','Blink','FaceBrow','TwoHandGrip'):a.keyframe_insert(data_path='["'+n+'"]',frame=f,group='Face / grip')
 for b in a.pose.bones:
  if b.name.startswith(('C_','L_','R_','faceAttach','teeth','tongue')):continue
  if b.name in ('CTRL_Grip_L',):continue
  if b.name.startswith(('pelvis','spine','neck','head','clavicle','upperarm','lowerarm','hand_','CTRL_')):
   for ch in ('location','rotation_quaternion','scale'):b.keyframe_insert(ch,frame=f,group=b.name)
  # preserve right fingers from accepted pose; their pose is static except interpolating f248.
  elif b.name.startswith(('index_','middle_','ring_','pinky_','thumb_')):
   b.keyframe_insert('rotation_quaternion',frame=f,group=b.name)
data=[]
for i in range(N):
 f=i+1;sc.frame_set(f);apply_pose(i);m=fit(i);key(f)
 m.update({'f':f,'jaw':float(a['JawOpen']),'blink':float(a['Blink']),'smirk':float(a['Smirk']),'sword_axis':list(world_sword_axis()),'sword_grip':list(sword.matrix_world.translation),'cam_maxdiff':max(abs(x-y) for x,y in zip(cam_state(),old[i]['cam']))})
 data.append(m)
 if i%20==0 or i==N-1:print('FIT',shot,f,m,flush=True)
# Make baked channels linear between frames, preserving per-frame baked pose.
for ob in (root,a):
 ad=ob.animation_data
 if ad and ad.action:
  try:
   for fc in ad.action.fcurves:
    for k in fc.keyframe_points:k.interpolation='LINEAR'
  except AttributeError:pass
sc.frame_set(1);update()
assert len([o for o in sc.objects if o.type=='CAMERA'])==1
assert max(x['cam_maxdiff'] for x in data)<1e-5
assert sword.constraints[0].target==a
# Save packed output; no reference images.
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(W/f'{shot}_titan.blend'),compress=True)
(W/'qa'/f'{shot}_fit.json').write_text(json.dumps({'removed':removed,'environment':environment,'frames':data},indent=2))
for f in ([1,10,31,49,80,106] if shot=='A1' else [1,20,50,71,103]):
 sc.frame_set(f);sc.render.filepath=str(W/'preview'/f'{shot}_{f:03}.png');bpy.ops.render.render(write_still=True)
print('BUILD_OK',shot,flush=True)
