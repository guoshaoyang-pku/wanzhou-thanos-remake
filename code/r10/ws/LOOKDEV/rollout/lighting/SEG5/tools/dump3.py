import bpy
w=bpy.context.scene.world
for n in w.node_tree.nodes:
    if n.type=='VALUE': print('DUMP',n.name,n.outputs[0].default_value,[ (l.to_node.name,l.to_socket.name) for l in n.outputs[0].links])
ad=w.node_tree.animation_data; print('DUMP anim', ad and ad.action)
