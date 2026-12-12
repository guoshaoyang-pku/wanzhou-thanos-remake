import bpy
mats={}
for o in bpy.context.scene.objects:
  if o.name.startswith('TITAN') and o.type=='MESH':
    for m in o.data.materials:
      if m: mats.setdefault(m.name,[]).append(o.name)
for mn,obs in mats.items():
  m=bpy.data.materials[mn]; print('MAT',repr(mn),obs, m.library)
  for n in m.node_tree.nodes:
    ins=[]
    for i in n.inputs:
      if i.is_linked: ins.append((i.name,'<-'+i.links[0].from_node.name)); continue
      if not hasattr(i,'default_value'): continue
      v=i.default_value
      try: v=tuple(round(x,3) for x in v)
      except TypeError: v=round(v,3) if isinstance(v,float) else v
      ins.append((i.name,v))
    extra=''
    if n.type=='TEX_IMAGE' and n.image: extra=n.image.name
    if n.type=='MIX_RGB': extra=n.blend_type
    if n.type=='GROUP': extra=n.node_tree.name
    print('  N',n.type,repr(n.name),extra,[x for x in ins if x[0] in('Fac','Color1','Color2','Base Color','Metallic','Roughness','Hue','Saturation','Value','Color','Specular Tint','Coat Weight','Emission Strength','Emission Color','Value_001','A','B','Factor')])
