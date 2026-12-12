"""Point the scene's father library at round2/assets/father.blend, rebuild overrides' new objects, save as round2/SEG6.blend.
Blender -b SEG6.blend --python relink.py -- out.blend newlib.blend"""
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]; out, lib = a
for L in bpy.data.libraries:
    if L.filepath.endswith('father.blend'): print('RELINK', L.filepath, '->', lib); L.filepath = lib; L.reload()
s = bpy.context.scene
fo = next(c for c in s.collection.children if c.name.startswith('FATHER'))
print('OVERRIDE COLL', fo.name, len(fo.all_objects))
# new library objects (eye flames/halos) are not in the old override: link them into the override collection directly
lib_c = next(c for c in bpy.data.collections if c.library and c.name == 'FATHER')
have = {o.override_library.reference.name for o in fo.all_objects if o.override_library}
rig = next(o for o in fo.all_objects if o.type == 'ARMATURE')
for o in lib_c.objects:
    if o.name not in have:
        ov = o.override_create(remap_local_usages=True); fo.objects.link(ov)
        if ov.parent is None or ov.parent.library: ov.parent = rig; ov.parent_type = 'BONE'; ov.parent_bone = o.parent_bone
        print('ADDED', ov.name)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True, relative_remap=False)
print('RELINK_OK')
