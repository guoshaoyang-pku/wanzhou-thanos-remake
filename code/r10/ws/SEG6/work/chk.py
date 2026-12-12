import bpy
s=bpy.context.scene
for o in s.objects:
    if 'eye' in o.name: print('O',o.name,bool(o.override_library),o.library is not None,o.parent.name if o.parent else None,o.parent_bone)
print([ (m.name, m.library is not None) for m in bpy.data.materials if 'FATHER' in m.name])
