import bpy,json,hashlib
from pathlib import Path
O=Path(__file__).resolve().parents[1];bridge=O/'titan_bridge.blend';s=bpy.context.scene;v=bpy.context.view_layer
with bpy.data.libraries.load(str(bridge),link=True) as (a,b):b.collections=['TITAN_live_actor']
c=b.collections[0];s.collection.children.link(c);v.update()
co=c.override_hierarchy_create(s,v,do_fully_editable=True);v.update()
print('COLLECTION_OVERRIDE',co.name,'objects',len(co.all_objects),flush=True)
if c in s.collection.children.values():s.collection.children.unlink(c)
def ov(n):return [o for o in s.objects if o.override_library and o.override_library.reference.name==n]
for n in ['TITAN_ROOT','TITAN_RIG','TITAN_SWORD_GRIP','TITAN.body','Line001_Sable_0']:
 print('OBJ',n,[(o.name,o.override_library.hierarchy_root.name,o.override_library.reference.library.filepath) for o in ov(n)],flush=True)
assert len(ov('TITAN_RIG'))==len(ov('TITAN_ROOT'))==len(ov('TITAN_SWORD_GRIP'))==1
rig=ov('TITAN_RIG')[0];sw=ov('TITAN_SWORD_GRIP')[0]
assert sw.constraints[0].target==rig
print('rig data library',rig.data.library.filepath,flush=True)
for o in s.objects:
 if o.name.startswith('TITAN_REPLACE_'):o.hide_render=True;o.hide_set(True)
 if o.name=='Icosphere' and o.override_library:o.hide_render=True;o.hide_set(True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(O/'linked_collection.blend'))
print('OK',flush=True)
