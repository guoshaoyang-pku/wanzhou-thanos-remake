import bpy
for mn in ['TITAN brushed bronze','TITAN Skin • warmer purple','TITAN dark violet skin','Material.001','TITAN armor underlayer']:
  m=bpy.data.materials[mn]; print('MAT',mn)
  for n in m.node_tree.nodes:
    ins=[]
    for i in n.inputs:
      if i.is_linked: ins.append((i.name,'<-'+i.links[0].from_node.name)); continue
      if not hasattr(i,'default_value') or i.hide_value: continue
      v=i.default_value
      try: v=tuple(round(x,3) for x in v)
      except TypeError: v=round(v,3) if isinstance(v,float) else v
      if n.type=='BSDF_PRINCIPLED' and i.name not in ('Base Color','Metallic','Roughness','Specular Tint','Coat Weight','Sheen Weight','Emission Strength'): continue
      ins.append((i.name,v))
    outs=[(o.name,[l.to_node.name+'.'+l.to_socket.name for l in o.links]) for o in n.outputs if o.links]
    ex=getattr(n,'blend_type','') if n.type=='MIX_RGB' else (n.image.name if n.type=='TEX_IMAGE' and n.image else (n.node_tree.name if n.type=='GROUP' else (getattr(n,'operation','') )))
    print('  N',n.type,repr(n.name),ex,ins,'->',outs)
