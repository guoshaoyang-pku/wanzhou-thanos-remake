import bpy
s=bpy.context.scene; s.use_nodes=True
g=s.node_tree.nodes.new('CompositorNodeGlare')
print('GL',[p.identifier for p in g.bl_rna.properties][:40]); print('IN',[i.name for i in g.inputs])
