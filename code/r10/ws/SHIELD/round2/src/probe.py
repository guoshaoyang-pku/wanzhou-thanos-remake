import bpy,json
from mathutils import Vector
s=bpy.context.scene;r=bpy.data.objects['德蕾琪娜_arm'];h=bpy.data.objects['SB_DRACAENE'];m=bpy.data.objects['德蕾琪娜_mesh']
for f in [990,1052,1175,1313]:
 s.frame_set(f);bpy.context.view_layer.update()
 print('FRAME',f,'root',tuple(h.location),tuple(h.rotation_quaternion))
 for n in ['腰','センター','下半身','上半身','上半身2','首','頭','左肩','左腕','左ひじ','左手首','左手先','右腕','右ひじ','右手首','左足','左ひざ','左足首','左足ＩＫ','右足','右ひざ','右足首','右足ＩＫ','左人指１','左中指１','左親指１','Ctr_L_HairA_01']:
  p=r.pose.bones.get(n)
  if p:
   print(n,'parent',p.parent.name if p.parent else '-', 'conn',p.bone.use_connect,'h',tuple(round(x,4) for x in r.matrix_world@p.head),'t',tuple(round(x,4) for x in r.matrix_world@p.tail),'q',tuple(round(x,3) for x in p.rotation_quaternion),'constraints',[(c.type,c.name,c.influence) for c in p.constraints])
 print('MESH',m.hide_render,'modifiers',[(x.name,x.type) for x in m.modifiers])
