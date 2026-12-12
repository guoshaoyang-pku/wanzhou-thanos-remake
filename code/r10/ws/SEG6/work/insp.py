import bpy
for c in bpy.data.collections: print('COL',c.name,[o.name for o in c.objects][:40])
for o in bpy.data.objects:
    print('OBJ',o.name,o.type,o.parent.name if o.parent else None, o.parent_bone, tuple(round(x,3) for x in o.location), o.hide_render, len(o.data.vertices) if o.type=='MESH' else '', [m.type for m in o.modifiers] if o.type=='MESH' else '', (len(o.data.shape_keys.key_blocks) if o.type=='MESH' and o.data.shape_keys else ''))
a=[o for o in bpy.data.objects if o.type=='ARMATURE']
for r in a:
    print('ARM',r.name,len(r.data.bones)); print([b.name for b in r.data.bones])
for o in bpy.data.objects:
    if o.type=='MESH' and o.data.shape_keys: print('SK',o.name,[k.name for k in o.data.shape_keys.key_blocks])
for m in bpy.data.materials: print('MAT',m.name)
