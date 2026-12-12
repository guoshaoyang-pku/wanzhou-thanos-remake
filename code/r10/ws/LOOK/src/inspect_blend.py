import bpy,json,collections
s=bpy.context.scene
def v(x):return [round(t,3) for t in x]
print("SCENE",s.frame_start,s.frame_end,s.camera.name,s.camera.data.lens,s.view_settings.view_transform,s.view_settings.look,s.view_settings.exposure)
for f in [s.frame_start,15 if s.frame_end==48 else 47,s.frame_end]:
 s.frame_set(f); c=s.camera
 print("CAM",f,v(c.matrix_world.translation),v(c.matrix_world.to_quaternion() @ __import__('mathutils').Vector((0,0,-1))))
for o in s.objects:
 if o.type=='LIGHT': print("LIGHT",o.name,o.data.type,o.data.energy,v(o.data.color),v(o.location),v(o.rotation_euler))
print("WORLD",[(n.name,n.bl_idname) for n in s.world.node_tree.nodes])
for n in s.world.node_tree.nodes:
 if n.type=='BACKGROUND':print(n.name,n.inputs[0].is_linked,v(n.inputs[0].default_value),n.inputs[1].default_value)
print("COLLS",[(c.name,len(c.all_objects)) for c in bpy.data.collections])
for o in s.objects:
 if o.type=='MESH' and (o.parent is None or o.parent.type=='ARMATURE' or len(o.data.materials)>5):
  print("MESH",o.name,"parent",o.parent.name if o.parent else "",v(o.matrix_world.translation),v(o.dimensions),[m.name if m else '' for m in o.data.materials][:70])
print("MAT_ALL",[(m.name, m.use_nodes) for m in bpy.data.materials])
for m in bpy.data.materials:
 if any(t in m.name.lower() for t in ['face','skin','脸','顔','肌','body','地面','ground','floor','lava','ruin','ridge','fire','titan','hair','髪','头发','头部','身体']):
  print("MAT",m.name,[(n.name,n.bl_idname,[(i.name,round(i.default_value,3) if isinstance(i.default_value,float) else v(i.default_value) if hasattr(i.default_value,'__len__') and not isinstance(i.default_value,str) else str(i.default_value),i.is_linked) for i in n.inputs if i.name in ['Base Color','Roughness','Metallic','Emission Color','Emission Strength','Strength','Color','Alpha'] and hasattr(i,'default_value')]) for n in m.node_tree.nodes] if m.use_nodes else '')
