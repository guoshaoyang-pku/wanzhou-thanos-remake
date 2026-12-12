import bpy,json,hashlib
from pathlib import Path
O=Path(__file__).resolve().parents[1];lib=O.parent.parent/'TITAN/round2/TITAN_rigged.blend';s=bpy.context.scene;v=bpy.context.view_layer
names=json.loads(next(x.removeprefix('HIERARCHY_JSON ') for x in (O/'sword-probe.log').read_text().splitlines() if x.startswith('HIERARCHY_JSON ')))
col=bpy.data.collections.new('TITAN live | object overrides');s.collection.children.link(col)
with bpy.data.libraries.load(str(lib),link=True) as (a,b):b.objects=list(names)
linked=list(b.objects)
# Link only the selected objects; source's master collection is not a named asset.
# Each override is a standalone ID, avoiding Blender treating sword leaves as hierarchy roots.
mapping={}
for o in linked:
 new=o.override_create(remap_local_usages=True);mapping[o]=new
 if new.name not in col.objects:col.objects.link(new)
v.update()
def remap_target(c,p):
 if hasattr(c,p):
  t=getattr(c,p)
  if t in mapping:setattr(c,p,mapping[t])
for ref,new in mapping.items():
 if ref.parent in mapping:new.parent=mapping[ref.parent]
 for c in new.constraints:
  for prop in ['target','pole_target','space_object']:remap_target(c,prop)
 for m in new.modifiers:
  remap_target(m,'object')
 if new.type=='ARMATURE':
  for bone in new.pose.bones:
   for c in bone.constraints:
    for prop in ['target','pole_target','space_object']:remap_target(c,prop)
 if new.animation_data:
  for f in new.animation_data.drivers:
   for var in f.driver.variables:
    for t in var.targets:
     if t.id in mapping:t.id=mapping[t.id]
v.update()
for o in s.objects:
 if o.name.startswith('TITAN_REPLACE_'):o.hide_render=True;o.hide_set(True)
# No glTF helper nor cameras/lights in scene; source data linked.
r=mapping[next(x for x in linked if x.name=='TITAN_RIG')]
sw=mapping[next(x for x in linked if x.name=='TITAN_SWORD_GRIP')]
root=mapping[next(x for x in linked if x.name=='TITAN_ROOT')]
assert sw.constraints[0].target==r
assert r.data.library
assert all(x.override_library for x in mapping.values())
print('OVERRIDE',len(mapping),'root',root.name,'rig',r.name,'sword',sw.name,'data',r.data.library.filepath,flush=True)
print('DOC',root.override_library.hierarchy_root,root.override_library.is_system_override,flush=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(O/'linked.blend'))
(O/'link_receipt.json').write_text(json.dumps({'source':str(lib),'source_sha256':hashlib.sha256(lib.read_bytes()).hexdigest(),'objects':names,'root':root.name,'rig':r.name,'sword':sw.name,'method':'individual ID Library Overrides + remapped local parent/constraint/driver references','override_count':len(mapping)},indent=2))
