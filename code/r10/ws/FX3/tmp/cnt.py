import bpy
print('CNT', len(bpy.data.collections['FX3'].all_objects), sum(1 for n in bpy.context.scene.node_tree.nodes if n.name.startswith('FX3')), len([m for m in bpy.data.materials if m.name.startswith('FX3') and m.users]))
