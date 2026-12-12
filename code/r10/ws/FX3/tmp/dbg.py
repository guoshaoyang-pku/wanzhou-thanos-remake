import bpy
s=bpy.context.scene; nt=s.node_tree
print('AD', nt.animation_data, nt.animation_data.action if nt.animation_data else None)
for f in [1390,1394,1660]:
    s.frame_set(f)
    print(f, nt.nodes['FX3 beat grade'].inputs['Fac'].default_value, nt.nodes['FX3 dispersion'].inputs['Dispersion'].default_value)
print([ (l.from_node.name,l.to_node.name) for l in nt.links])
