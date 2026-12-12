import bpy,collections
s=bpy.context.scene
for name in ['颜','颜.001','颜.002','前发','衣','Charcoal scree','Backlit ash clouds','Layered light shafts','Glacial shale and mud','Dust density','Distant burning debris','Ember core']:
 m=bpy.data.materials.get(name)
 if not m:continue
 print('MAT',name)
 for n in m.node_tree.nodes:
  print(n.name,n.type,[(i.name,str(i.default_value) if not hasattr(i.default_value,'__len__') else str(list(i.default_value)),[(l.from_node.name,l.from_socket.name) for l in i.links]) for i in n.inputs if hasattr(i,'default_value')][:30])
  if n.type=='TEX_IMAGE':print('IMAGE',n.image.name if n.image else None,n.image.packed_file is not None if n.image else None)
for n in s.world.node_tree.nodes:
 print('WORLD',n.name,n.type,[(i.name,str(i.default_value),[(l.from_node.name,l.from_socket.name) for l in i.links]) for i in n.inputs if hasattr(i,'default_value')])
for o in s.objects:
 if any(x in o.name.lower() for x in ['cloud wall','ridge','haze','dust','fog','volume','fire','ember','ruin','shaft']) and not o.name[-3:].isdigit():
  print('OBJ',o.name,o.type,tuple(round(v,2) for v in o.location),tuple(round(v,2) for v in o.dimensions),o.hide_render,[(tuple(round(v,2) for v in o.matrix_world @ __import__('mathutils').Vector(p))) for p in o.bound_box[:2]] if o.type=='MESH' else '')
for o in s.objects:
 if o.type=='LIGHT': print('L',o.name,o.data.energy,o.data.animation_data is not None,o.animation_data is not None,o.data.size if o.data.type=='AREA' else '')
print('RENDER',s.render.engine,s.camera.data.dof.use_dof,s.camera.data.dof.aperture_fstop,s.world.node_tree.nodes.get('Background').inputs[1].default_value)
