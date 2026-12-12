import bpy,json,hashlib
from pathlib import Path
s=bpy.context.scene;W=Path.cwd();lib={o.override_library.reference.name:o for o in s.objects if o.override_library}
r=lib['TITAN_ROOT'];a=lib['TITAN_RIG'];sw=lib['TITAN_SWORD_GRIP']
s.frame_set(607);bpy.context.view_layer.update()
src=Path(bpy.path.abspath(a.override_library.reference.library.filepath)).resolve()
def targets(ob):
 out=[]
 for c in ob.constraints:
  t=getattr(c,'target',None)
  if t:out.append([c.name,c.type,t.name,t.override_library is not None,getattr(c,'subtarget','')])
 return out
obj=[]
for n,o in lib.items():
 obj.append({'reference':n,'name':o.name,'type':o.type,'ref_lib':o.override_library.reference.library.filepath,'data_lib':o.data.library.filepath if o.data and o.data.library else None,'parent':o.parent.name if o.parent else None,'parent_override':bool(o.parent and o.parent.override_library),'constraints':targets(o),'local_action':o.animation_data.action.name if o.animation_data and o.animation_data.action else None})
bad=[o for o in obj if o['type'] in ('CAMERA','LIGHT')]
assert not bad and len(a.pose.bones)==133
assert sw.constraints[0].target==a and a['TwoHandGrip']==1
assert all(o['data_lib'] for o in obj if o['type']=='MESH')
# Native constraint/driver targets and linked mesh data ownership.
tgt=[]
for p in a.pose.bones:
 for c in p.constraints:
  for k in ('target','pole_target'):
   t=getattr(c,k,None)
   if t:tgt.append([p.name,c.name,k,t.name,t==a])
dr=[]
for fc in a.animation_data.drivers:
 for v in fc.driver.variables:
  for t in v.targets:
   if t.id:dr.append([fc.data_path,t.id.name,t.id==a])
assert all(x[-1] for x in tgt) and all(x[-1] for x in dr)
out={'source_path':str(src),'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'objects':obj,'override_count':len(obj),'root_scale':list(r.scale),'armature_world_scale':list(a.matrix_world.to_scale()),'bone_count':len(a.pose.bones),'pose_constraint_targets':tgt,'driver_targets':dr,'sword_constraint_targets':targets(sw),'no_qa_camera_light':not bad,'two_hand':a['TwoHandGrip']}
(W/'witness/link_audit.json').write_text(json.dumps(out,indent=2))
print('LINK_AUDIT',len(obj),len(a.pose.bones),len(tgt),len(dr),str(src),out['source_sha256'],flush=True)
