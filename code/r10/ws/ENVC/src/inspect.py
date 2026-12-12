import bpy
s=bpy.context.scene
print('RANGE',s.frame_start,s.frame_end,s.render.engine,s.camera.name, s.world.name if s.world else None)
print('MARKERS',[(m.frame,m.name,m.camera.name if m.camera else None) for m in sorted(s.timeline_markers,key=lambda m:m.frame)])
def walk(c,d=0):
  print('  '*d+'COL',c.name,len(c.objects),'hr',c.hide_render)
  for ch in c.children: walk(ch,d+1)
walk(s.collection)
for o in sorted(s.objects,key=lambda o:o.name):
  if o.type in('ARMATURE',) and o.library: continue
  print('OBJ',o.type,repr(o.name),'lib' if o.library else '','ovr' if o.override_library else '','hr',o.hide_render,[c.name for c in o.users_collection], tuple(round(x,2) for x in o.location), (o.data.energy if o.type=='LIGHT' else ''), (o.data.type if o.type=='LIGHT' else ''), [m.name for m in o.data.materials] if o.type=='MESH' else '', bool(o.animation_data and o.animation_data.action))
if s.node_tree:
  for n in s.node_tree.nodes: print('COMP',n.name,n.bl_idname,[ (l.from_node.name) for i in n.inputs for l in i.links])
if s.world and s.world.node_tree:
  for n in s.world.node_tree.nodes: print('WORLD',n.name,n.bl_idname)
print('VIEW',s.view_settings.view_transform,s.view_settings.look,s.view_settings.exposure,s.eevee.use_volumetric_shadows if hasattr(s.eevee,'use_volumetric_shadows') else '')
