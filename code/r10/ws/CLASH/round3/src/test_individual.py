import bpy,json
from pathlib import Path
from mathutils import Vector as V,Quaternion as Q
W=Path.cwd();s=bpy.context.scene
L=(W/'../../TITAN/round2/TITAN_rigged.blend').resolve()
names=json.loads((W/'witness/link_names.json').read_text())['names'];names=[x for x in names if x!='Icosphere']
col=bpy.data.collections.new('R3 linked objects individual overrides');s.collection.children.link(col)
with bpy.data.libraries.load(str(L),link=True) as (a,b):b.objects=names
orig={o.name:o for o in b.objects}
for o in orig.values():col.objects.link(o)
bpy.context.view_layer.update()
print('DOC',orig['TITAN_ROOT'].override_create.__doc__,flush=True)
# Snapshot reference relationships before local remapping.
parents={k:(o.parent.name if o.parent else None) for k,o in orig.items()}
worlds={k:o.matrix_world.copy() for k,o in orig.items()}
basis={k:o.matrix_basis.copy() for k,o in orig.items()};parent_inverse={k:o.matrix_parent_inverse.copy() for k,o in orig.items()}
local={}
for k,o in orig.items():
 x=o.override_create(remap_local_usages=True)
 local[k]=x
 if x.name not in col.objects:col.objects.link(x)
 print('OV',k,x.name,x.override_library.hierarchy_root.name if x.override_library.hierarchy_root else None,x.override_library.is_system_override,flush=True) if k in ['TITAN_RIG','TITAN_ROOT','TITAN_SWORD_GRIP'] else None
for o in list(col.objects):
 if o.library:col.objects.unlink(o)
# Explicitly rebind dependencies; local overrides as independent IDs remain stable on reopen.
for k,x in local.items():
 if parents[k] in local:
  x.parent=local[parents[k]];x.matrix_parent_inverse=parent_inverse[k];x.matrix_basis=basis[k]
 for c in x.constraints:
  t=getattr(c,'target',None)
  if t and t.name in local:c.target=local[t.name]
 if x.type=='ARMATURE':
  for p in x.pose.bones:
   for c in p.constraints:
    for prop in ('target','pole_target'):
     t=getattr(c,prop,None)
     if t and t.name in local:setattr(c,prop,local[t.name])
 if x.type=='MESH':
  for m in x.modifiers:
   if m.type=='ARMATURE' and m.object and m.object.name in local:m.object=local[m.object.name]
 if x.animation_data:
  for fc in x.animation_data.drivers:
   for v in fc.driver.variables:
    for t in v.targets:
     if t.id and isinstance(t.id,bpy.types.Object) and t.id.name in local:t.id=local[t.id.name]
bpy.context.view_layer.update()
root=local['TITAN_ROOT'];a=local['TITAN_RIG'];sw=local['TITAN_SWORD_GRIP']
print('BEFORE',root.matrix_world.translation[:],a.matrix_world.to_scale()[:],sw.matrix_world.translation[:],flush=True)
root.location=(1.23,.4,0);root.rotation_mode='QUATERNION';root.rotation_quaternion=Q((0,0,1),-1.57);root.scale=(.20319,)*3
bpy.context.view_layer.update()
root.keyframe_insert('location',frame=607);root.keyframe_insert('scale',frame=607);root.keyframe_insert('rotation_quaternion',frame=607)
a.pose.bones['pelvis_118_14'].location.z+=2
a.pose.bones['pelvis_118_14'].keyframe_insert('location',frame=607)
s.frame_set(607);bpy.context.view_layer.update()
out={'root':list(root.matrix_world.translation),'arm_scale':list(a.matrix_world.to_scale()),'sword':list(sw.matrix_world.translation),'root_scale':list(root.scale),'parents':{k:(x.parent.name if x.parent else None) for k,x in local.items()},'links':len(local),'target_is_arm':sw.constraints[0].target==a}
print('SAVE TEST',out,flush=True)
(W/'witness/individual_before.json').write_text(json.dumps(out,indent=2))
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(W/'individual_test.blend'))

