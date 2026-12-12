"""A3 R3 composition. Input R2, only camera/new light/static character root locations."""
import bpy,sys,json,hashlib,math,array
import numpy as np
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
args=sys.argv[sys.argv.index('--')+1:];w=Path(args[0]);s=bpy.context.scene;cam=s.camera
version=args[1] if len(args)>1 else 'a'
# deterministic action hash for each actor action (not the authorized camera slots)
def action_hash():
 h=hashlib.sha256();count=0
 for o in sorted(s.objects,key=lambda o:o.name):
  if o.type=='CAMERA':continue
  for id in (o,o.data if o.type=='MESH' else None, o.data.shape_keys if o.type=='MESH' else None):
   if id is None or not getattr(id,'animation_data',None):continue
   ad=id.animation_data;a=ad.action
   if not a:continue
   h.update(repr((o.name,id.name,a.name,ad.action_slot.handle)).encode())
   for la in a.layers:
    for st in la.strips:
     for bag in st.channelbags:
      if bag.slot_handle!=ad.action_slot.handle:continue
      for fc in sorted(bag.fcurves,key=lambda fc:(fc.data_path,fc.array_index)):
       h.update(repr((fc.data_path,fc.array_index,fc.extrapolation,[(tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),k.interpolation,k.handle_left_type,k.handle_right_type) for k in fc.keyframe_points])).encode());count+=len(fc.keyframe_points)
 return h.hexdigest(),count
def mesh_hash():
 h=hashlib.sha256();count=0
 for o in sorted(s.objects,key=lambda o:o.name):
  if o.type!='MESH' or not any('SUNBRINGER' in c.name for c in o.users_collection):continue
  h.update(o.name.encode());h.update(repr((len(o.data.vertices),len(o.data.polygons))).encode())
  a=array.array('f',[0.])*len(o.data.vertices)*3;o.data.vertices.foreach_get('co',a);h.update(a.tobytes());count+=len(o.data.vertices)
 return h.hexdigest(),count
a0=action_hash();g0=mesh_hash()
s.frame_set(47)
roots=[bpy.data.objects[x] for x in ['SB_ELDREDA','SB_DRACAENE','SB_LINDVERNE']]
orig={r.name:list(r.location) for r in roots}
# Calibrated from actual evaluated head vertices and knee bones at f200.
# z kept near original terrain level; root rotations unchanged.
positions=[(-.43,-.81,-.035),(.225,1.20,.04),(.60,1.93,.06)]
for r,p in zip(roots,positions):assert not r.animation_data or not r.animation_data.action;r.location=p
roots[0].rotation_euler.z-=.13
# Separate camera-only action; leave shared old action and all character slots untouched.
cam.animation_data_clear();cam.data.animation_data_clear()
cam.data.lens=43.;cam.data.dof.use_dof=True;cam.data.dof.focus_object=None;cam.data.dof.aperture_fstop=10.;cam.data.dof.aperture_blades=7
cam.rotation_euler=(1.5272,0,-.0141)
# Keep BG center stable by optical-axis offset (film shift), only foreground parallax.
# x final -0.11; foreground settles at local frame 31. Lens/shift/DOF keyed solely on camera.
key=[(1,.89,3.5),(4,.89,3.5),(15,.87,3.5),(20,.65,3.1),(23,.48,2.45),(26,.30,1.87),(30,.10,1.51),(34,.012,1.43),(38,0,1.43),(75,0,1.43)]
if version=='b':
 key=[(1,.89,3.5),(4,.89,3.5),(15,.87,3.5),(20,.65,3.1),(23,.48,2.45),(26,.30,1.87),(30,.10,1.51),(34,.012,1.43),(38,0,1.43),(75,0,1.43)]
for f,d,focus in key:
 cam.location=(-.11+d,-2.1,1.52)
 cam.data.shift_x=-(43/36)*d/3.75
 cam.data.dof.focus_distance=focus
 cam.keyframe_insert(data_path='location',frame=f)
 cam.data.keyframe_insert(data_path='shift_x',frame=f)
 cam.data.keyframe_insert(data_path='dof.focus_distance',frame=f)
# Do not animate lens, rotation or aperture; use auto-clamped handles for nonovershooting tracks.
for id in [cam,cam.data]:
 ad=id.animation_data
 for la in ad.action.layers:
  for st in la.strips:
   for bag in st.channelbags:
    for fc in bag.fcurves:
     for k in fc.keyframe_points:k.interpolation='BEZIER';k.handle_left_type='AUTO_CLAMPED';k.handle_right_type='AUTO_CLAMPED'
# Static light adjustments only; physically aim warm back/edge at relocated two background figures.
def area(name,loc,aim,power,color,size,sy):
 col=bpy.data.collections.get('LOOK3 lighting')
 if not col:col=bpy.data.collections.new('LOOK3 lighting');s.collection.children.link(col)
 l=bpy.data.lights.new(name,'AREA');l.energy=power;l.color=color;l.shape='RECTANGLE';l.size=size;l.size_y=sy
 o=bpy.data.objects.new(name,l);col.objects.link(o);o.location=loc;o.rotation_euler=(Vector(aim)-o.location).to_track_quat('-Z','Y').to_euler();return o
area('LOOK3 warm background duo edge',(2.6,3.3,2.5),(.33,1.5,1.15),350,(1,.72,.42),1.6,2.5)
# Reposition R2 hair edge because foreground has moved ~0.8 m deeper.
rim=bpy.data.objects.get('LOOK2 close warm hair edge')
if rim:rim.location=(1.1,.70,2.15);rim.rotation_euler=(Vector((-.43,-.81,1.55))-rim.location).to_track_quat('-Z','Y').to_euler()
# Target measurements: actual evaluated PMX vertices in face and upper hair subset.
names=['艾尔妲','德蕾琪娜','林德薇恩']
def projected(f):
 s.frame_set(f);dg=bpy.context.evaluated_depsgraph_get();result={}
 for n in names:
  o=bpy.data.objects[n+'_mesh'];ev=o.evaluated_get(dg);m=ev.to_mesh()
  v=np.array([(ev.matrix_world@x.co)[:] for x in m.vertices]);face=set();hair=set()
  for p in m.polygons:
   mat=o.material_slots[p.material_index].material.name.split('.')[0]
   if mat=='颜':face.update(p.vertices)
   if mat in ['前发','后发','前发+','后发+','发','发+','发呆毛','头饰','发饰']:hair.update(p.vertices)
  fv=v[list(face)];hv=v[list(hair)];hv=hv[hv[:,2]>=fv[:,2].min()-.01];q=np.vstack([fv,hv])
  def proj(points):return np.array([world_to_camera_view(s,cam,Vector(p))[:] for p in points])
  head=proj(q);alluv=proj(v[::3]);lo=head.min(0);hi=head.max(0)
  coreids=set()
  for p in m.polygons:
   mat=o.material_slots[p.material_index].material.name.split('.')[0]
   if mat in ['颜','前发','后发','前发+','后发+','发','发+','发呆毛']:coreids.update(p.vertices)
  cv=v[list(coreids)];cv=cv[cv[:,2]>=fv[:,2].min()-.01];core=proj(cv)
  cl=core.min(0);ch=core.max(0)
  arm=bpy.data.objects[n+'_arm'];knees=[world_to_camera_view(s,cam,arm.matrix_world@arm.pose.bones[b].head)[:] for b in ['左ひざ','右ひざ']]
  knee=float(np.mean([k[1] for k in knees]))
  result[n]={'head_core_u_center':float((cl[0]+ch[0])/2),'head_core_h':float(ch[1]-cl[1]),'head_core_top_y':float(1-ch[1]),'head_core_bottom_y':float(1-cl[1]),'head_u_center':float((lo[0]+hi[0])/2),'head_h':float(hi[1]-lo[1]),'head_top_screen_y':float(1-hi[1]),'head_bottom_screen_y':float(1-lo[1]),'head_to_knee_h':float(hi[1]-knee),'knee_screen_y':float(1-knee),'head_depth':float(np.median(head[:,2])),'full_mesh_bbox_uv':[alluv.min(0).tolist(),alluv.max(0).tolist()],'head_bbox_uv':[lo.tolist(),hi.tolist()]}
  ev.to_mesh_clear()
 return result
metrics={str(f+153):projected(f) for f in [1,17,32,47,72,75]}
s.frame_set(47);a1=action_hash();g1=mesh_hash()
assert a0==a1 and g0==g1,(a0,a1,g0,g1)
s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.eevee.taa_render_samples=12;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.render.filepath=str(w/'render/A3/f_');bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(w/'A3_round3.blend'),compress=True)
(w/'logs'/'geometry.json').write_text(json.dumps({'version':version,'actors_actions_before':a0,'actors_actions_after':a1,'actor_mesh_before':g0,'actor_mesh_after':g1,'roots_before':orig,'roots_after':{r.name:list(r.location) for r in roots},'camera_key':[list(k) for k in key],'lens':cam.data.lens,'fstop':cam.data.dof.aperture_fstop,'projection':metrics},ensure_ascii=False,indent=2))
print('METRICS',json.dumps(metrics['200'],ensure_ascii=False),flush=True)
for f in [17,32,47,72]:
 s.frame_set(f);s.render.filepath=str(w/'samples'/f'f{f+153}.png');bpy.ops.render.render(write_still=True)
