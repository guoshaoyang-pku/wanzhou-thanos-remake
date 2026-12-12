import bpy
from mathutils import Vector as V
for o in bpy.context.scene.objects:
 if o.type in ('ARMATURE','MESH') or o.parent is None:
  print(o.name,o.type,'parent',o.parent.name if o.parent else '', 'world',tuple(o.matrix_world.translation),'scale',tuple(o.matrix_world.to_scale()))
 if o.type=='MESH':
  ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());v=[ev.matrix_world@x.co for x in ev.data.vertices]
  print('BBOX',[(min(p[i] for p in v),max(p[i] for p in v)) for i in range(3)], 'materials',[x.material.name if x.material else '' for x in o.material_slots])
 if o.type=='ARMATURE':
  for name in ['頭','上半身','上半身2','首','腰','左腕','右腕','左ひじ','右ひじ','左手首','右手首','左足ＩＫ','右足ＩＫ','左つま先ＩＫ','右つま先ＩＫ','Bip001 Prop1','Bip002 Prop1','Ctr_Wp_Blade_01','Ctr_Wp_Pole_01','Ctr_Wp_Pole_02','Ctr_Wis_Weapon_Brand_01','Ctr_Wis_Weapon_Follow_01','左中指１','右中指１','左人指１','右人指１']:
   p=o.pose.bones.get(name)
   if p:print('BONE',name,'h',tuple(round(x,4) for x in o.matrix_world@p.head),'t',tuple(round(x,4) for x in o.matrix_world@p.tail))
 if o.type=='MESH' and o.data.shape_keys:print('KEYS', [x.name for x in o.data.shape_keys.key_blocks][:90])
