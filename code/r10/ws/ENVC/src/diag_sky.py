import bpy,sys
s=bpy.context.scene;out=sys.argv[sys.argv.index('--')+1]
g=next(n for n in s.node_tree.nodes if n.type=='GLARE');print('GLARE',g.glare_type,[ (i.name,i.default_value) for i in g.inputs if hasattr(i,'default_value') and not hasattr(i.default_value,'__len__')])
s.frame_set(1625)
def r(tag):
  s.render.filepath=out+'/'+tag+'.png';bpy.ops.render.render(write_still=True)
r('base')
g.mute=True;r('noglare')
for o in s.objects:
  if o.name.startswith('ENVC ') and o.type=='MESH' and o.data.materials and o.data.materials[0].node_tree and o.data.materials[0].node_tree.nodes.get('Material Output') is None:
    pass
vols=[o for o in s.objects if o.name.startswith('ENVC ') and o.type=='MESH' and any(n.type in('VOLUME_SCATTER','PRINCIPLED_VOLUME','VOLUME_ABSORPTION') for n in o.data.materials[0].node_tree.nodes)]
print('VOLS',[o.name for o in vols])
for o in vols:o.hide_render=True
r('novol_noglare')
