import bpy,json
from pathlib import Path
W=Path.cwd();p=(W/'../../TITAN/round2/TITAN_rigged.blend').resolve();s=bpy.context.scene
names=json.loads((W/'witness/link_names.json').read_text())['names'];names=[x for x in names if x!='Icosphere']
col=bpy.data.collections.new('R3 TITAN library object assembly');s.collection.children.link(col)
with bpy.data.libraries.load(str(p),link=True) as (src,dst):
 assert all(n in src.objects for n in names);dst.objects=names
for ob in dst.objects:col.objects.link(ob)
bpy.context.view_layer.update()
print('LINKED',len(dst.objects),[(o.name,o.library is not None) for o in col.objects if o.name in ['TITAN_ROOT','TITAN_RIG','TITAN_SWORD_GRIP']],flush=True)
root=next(o for o in col.objects if o.name=='TITAN_ROOT')
# override the root dependency graph with all editable descendants, not mesh datablocks
r=root.override_hierarchy_create(s,bpy.context.view_layer,do_fully_editable=True)
print('OV ROOT',r,flush=True)
bpy.context.view_layer.update()
for o in list(col.objects):
 if o.name.startswith('TITAN') or 'Sable' in o.name:print('AFTER',o.name,o.library, o.override_library.reference.name if o.override_library else None,'parent',o.parent.name if o.parent else None)
# sword is separate source root (linked Child-Of to the rig). See whether it was brought in by hierarchy.
for o in bpy.data.objects:
 if o.name.startswith('TITAN_SWORD_GRIP'): print('SWORD',o.name,o.library,o.override_library.reference.name if o.override_library else None,[(c.target.name,c.target.library,c.target.override_library is not None) for c in o.constraints if getattr(c,'target',None)])
print('ALL OVERRIDES',[(o.name,o.override_library.reference.name) for o in bpy.data.objects if o.override_library],flush=True)

