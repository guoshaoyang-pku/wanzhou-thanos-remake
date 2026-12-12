import bpy,json
from mathutils import Vector
def inspect():
 for o in bpy.context.scene.objects:
  print('OBJ',o.name,o.type,'parent',o.parent.name if o.parent else None, 'loc',tuple(o.matrix_world.translation),'scale',tuple(o.matrix_world.to_scale()))
  if o.type=='MESH':
   v=[o.matrix_world@Vector(c) for c in o.bound_box]
   print('BBOX',[(min(p[i] for p in v),max(p[i] for p in v)) for i in range(3)])
  if o.type=='ARMATURE':
   for p in o.pose.bones:
    if p.name in ['頭','上半身','上半身2','センター','左腕','右腕','左ひじ','右ひじ','左手首','右手首','左足','右足','左ひざ','右ひざ','左足首','右足首','左足ＩＫ','右足ＩＫ','左目','右目','操作中心','全ての親','腰','Bip003 Prop1','Skn_Cpl_C_Weapon_01']:
     print('BONE',p.name,tuple(o.matrix_world@p.head),tuple(o.matrix_world@p.tail),[(c.name,c.type,c.influence) for c in p.constraints])
   print('SHAPES',[(x.name,[k.name for k in x.data.shape_keys.key_blocks]) for x in bpy.context.scene.objects if x.type=='MESH' and x.data.shape_keys])
inspect()
