"""Stage 0: replace round-1 pre-tinted local sword copies with fresh, untinted local copies of the
linked TITAN materials (object-linked slots, names keep the source prefix so r10/src/sword_bronze.py
matches them), and give TITAN.face local material copies so the script's eye-emission fix persists.
Blender -b ../SEG2-final.blend --python r2_mat.py -- OUT.blend"""
import bpy, sys
out = sys.argv[sys.argv.index('--') + 1]
s = bpy.context.scene
ov = {o.override_library.reference.name: o for o in s.objects if o.override_library}
sw = ov['TITAN_SWORD_GRIP']
lib = {m.name: m for m in bpy.data.materials if m.library}
made = {}
for o in list(sw.children_recursive):
    if o.type != 'MESH':
        continue
    for i, sl in enumerate(o.material_slots):
        base = o.data.materials[i]  # linked mesh material = untinted library source
        if base is None:
            continue
        if base.name not in made:
            c = base.copy(); c.name = base.name + ' R2'; made[base.name] = c
        sl.link = 'OBJECT'; sl.material = made[base.name]
face = [o for o in s.objects if o.name.startswith('TITAN.face') and o.type == 'MESH']
for o in face:
    for i, sl in enumerate(o.material_slots):
        base = o.data.materials[i]
        if base is None:
            continue
        if base.name not in made:
            c = base.copy(); c.name = base.name + ' R2face'; made[base.name] = c
        sl.link = 'OBJECT'; sl.material = made[base.name]
old = [m for m in bpy.data.materials if m.name.endswith('SEG2 bronze local')]
for m in old:
    bpy.data.materials.remove(m)
print('R2MAT copies', sorted(x.name for x in made.values()), 'removed_r1', len(old), flush=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=out)
