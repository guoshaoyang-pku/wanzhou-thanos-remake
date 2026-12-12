import bpy,json,hashlib
from pathlib import Path
O=Path(__file__).resolve().parents[1];lib=O.parent.parent/'TITAN/round2/TITAN_rigged.blend'
s=bpy.context.scene;v=bpy.context.view_layer
text=(O/'sword-probe.log').read_text();names=json.loads(next(x.removeprefix('HIERARCHY_JSON ') for x in text.splitlines() if x.startswith('HIERARCHY_JSON ')))
# All objects are linked by name, including independent sword hierarchy; source has no actor collection.
col=bpy.data.collections.new('TITAN | live library override');s.collection.children.link(col)
with bpy.data.libraries.load(str(lib),link=True) as (src,dst):
 assert all(n in src.objects for n in names);dst.objects=names
linked=dst.objects
for o in linked:col.objects.link(o)
v.update()
root=next(x for x in linked if x.name=='TITAN_ROOT')
sw=next(x for x in linked if x.name=='TITAN_SWORD_GRIP')
r=root.override_hierarchy_create(s,v,do_fully_editable=True)
v.update()
print('ROOT_OVERRIDE',r.name,r.override_library.reference.name,flush=True)
# The sword is a separate root with a dependency on the armature. Create its override,
# then confirm it targets the same armature override rather than a second copy.
def ovs(n):return [o for o in s.objects if o.override_library and o.override_library.reference.name==n]
print('RIG_OVS',[(o.name,o.override_library.hierarchy_root.name) for o in ovs('TITAN_RIG')],flush=True)
if not ovs('TITAN_SWORD_GRIP'):
  o=sw.override_hierarchy_create(s,v,do_fully_editable=True);print('SWORD_OVERRIDE',o.name,flush=True)
v.update()
for n in ['TITAN_ROOT','TITAN_RIG','TITAN_SWORD_GRIP','Line001_Sable_0','TITAN.body']:
 print('OVS',n,[(o.name,o.override_library.hierarchy_root.name) for o in ovs(n)],flush=True)
rig=ovs('TITAN_RIG')[0];sword=ovs('TITAN_SWORD_GRIP')[0]
print('SWORD CON',[(c.name,c.target.name if c.target else None,c.target==rig,c.influence) for c in sword.constraints],flush=True)
# Explicitly remove any duplicate linked object directly from scene. Its datablock stays as override reference.
for o in list(col.objects):
 if o.library is not None:col.objects.unlink(o)
v.update()
print('SCENE_OVERRIDES',[(o.name,o.override_library.reference.name,o.data.library.filepath if o.type in ('MESH','ARMATURE') and o.data.library else None) for o in s.objects if o.override_library],flush=True)
# Do not mutate linked rig; override values only.
rig['TwoHandGrip']=0.;rig.update_tag()
print('TEST_WRITABLE',rig.pose.bones[0].rotation_quaternion,flush=True)
print('RIG_DRIVERS',[(f.data_path,[(t.id.name if t.id else None,t.id==rig) for v in f.driver.variables for t in v.targets]) for f in rig.animation_data.drivers][:3],flush=True)
assert len(ovs('TITAN_RIG'))==1
assert sword.constraints[0].target==rig
for o in s.objects:
 if o.name.startswith('TITAN_REPLACE_'):o.hide_render=True;o.hide_set(True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(O/'linked.blend'))
(O/'link_receipt.json').write_text(json.dumps({'source':str(lib),'source_sha256':hashlib.sha256(lib.read_bytes()).hexdigest(),'objects':[o.name for o in linked],'root':r.name,'rig':rig.name,'sword':sword.name,'source_named_collection':False,'override_count':sum(bool(x.override_library) for x in s.objects)},indent=2))
