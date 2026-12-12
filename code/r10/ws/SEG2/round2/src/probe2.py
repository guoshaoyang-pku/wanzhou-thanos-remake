import bpy
m=bpy.data.materials['Sable']
for n in m.node_tree.nodes:
  if n.type=='TEX_IMAGE': print('IMG',n.name,n.image.filepath if n.image else None, n.image.colorspace_settings.name if n.image else None, [l.to_node.name+'.'+l.to_socket.name for o in n.outputs for l in o.links])
  if n.type=='BSDF_PRINCIPLED':
    for i in n.inputs:
      if i.name in('Base Color','Metallic','Roughness','Emission Color','Emission Strength'):print('IN',i.name,i.is_linked,getattr(i,'default_value',None)[:] if hasattr(getattr(i,'default_value',None),'__len__') else getattr(i,'default_value',None))
for n in m.node_tree.nodes:
  if n.type=='SEPARATE_COLOR': print('SEP',[ (o.name,[l.to_node.name+'.'+l.to_socket.name for l in o.links]) for o in n.outputs])
