import bpy
from mathutils import Vector as V
s=bpy.context.scene;O=bpy.data.objects
ov={o.override_library.reference.name:o for o in s.objects if o.override_library}
sw=ov['TITAN_SWORD_GRIP'];ta=ov['TITAN_RIG']
s.frame_set(990)
inv=sw.matrix_world.inverted()
print('SWS',sw.matrix_world.to_scale()[:], 'parent',sw.parent, [ (c.type,c.target.name if c.target else None,c.subtarget) for c in sw.constraints])
for o in sw.children_recursive:
  if o.type!='MESH':continue
  vs=[inv@o.matrix_world@v.co for v in o.data.vertices]
  print('L',o.name,[round(min(v[i] for v in vs),3) for i in range(3)],[round(max(v[i] for v in vs),3) for i in range(3)])
h=ta.pose.bones['hand_r_61_63']
print('hand world',(ta.matrix_world@h.head)[:],'sword origin',sw.matrix_world.translation[:])
print('hand_l',(ta.matrix_world@ta.pose.bones['hand_l_33_35'].head)[:])
print('scene unit',s.unit_settings.scale_length)
