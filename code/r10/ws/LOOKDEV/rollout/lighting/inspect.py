import bpy
s=bpy.context.scene
print('SCENE',s.name,s.view_settings.view_transform,s.view_settings.look,s.view_settings.exposure,s.view_settings.gamma, s.render.engine)
w=s.world; print('WORLD',w and w.name)
if w and w.node_tree:
  for n in w.node_tree.nodes:
    print('  WN',n.type,n.name,[ (i.name, getattr(i,'default_value',None) if not hasattr(getattr(i,'default_value',None),'__len__') else tuple(i.default_value)) for i in n.inputs if not i.is_linked][:4])
for o in s.objects:
  if o.type=='LIGHT': print('LIGHT',o.name,o.data.type,round(o.data.energy,2),tuple(round(c,2) for c in o.data.color),o.hide_render, round(getattr(o.data,'volume_factor',1),2))
for o in s.objects:
  if o.type=='MESH' and o.active_material and any(n.type in('PRINCIPLED_VOLUME','VOLUME_SCATTER','VOLUME_ABSORPTION') for m in o.data.materials if m and m.node_tree for n in m.node_tree.nodes): print('VOLMESH',o.name,o.hide_render)
  if o.type=='VOLUME': print('VOLUME',o.name,o.hide_render)
print('OBJS',len(s.objects),[o.name for o in s.objects if o.type=='MESH' and not o.hide_render][:60])
