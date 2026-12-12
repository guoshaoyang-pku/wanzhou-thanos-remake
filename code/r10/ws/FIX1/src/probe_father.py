import bpy
for o in bpy.data.objects:
    if o.type == 'MESH':
        print('OBJ', o.name, [m.name if m else None for m in o.data.materials], [(md.type, md.name, getattr(md, 'node_group', None) and md.node_group.name) for md in o.modifiers], len(o.data.vertices))
for m in bpy.data.materials:
    if not m.use_nodes: continue
    nodes = [(n.bl_idname.replace('ShaderNode', ''), n.name, getattr(getattr(n, 'image', None), 'name', None)) for n in m.node_tree.nodes]
    print('MAT', m.name, m.users, nodes)
print('IMAGES', [(i.name, i.size[:], i.filepath) for i in bpy.data.images])
print('COLL', [c.name for c in bpy.data.collections])
