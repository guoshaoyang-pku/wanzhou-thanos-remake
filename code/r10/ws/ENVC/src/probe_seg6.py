import bpy
s=bpy.context.scene
for f in (3000,3060,3150,3300):
  s.frame_set(f)
  for o in s.objects:
    if o.type=='ARMATURE' and not o.hide_render:
      b=o.pose.bones[0];p=o.matrix_world@b.head
      print('ARM',f,o.name,[c.name for c in o.users_collection],tuple(round(x,1) for x in p))
for o in s.objects:
  if o.type in('MESH','LIGHT','CURVE') and not o.library and not any(c.name.startswith(('SUNBRINGER','CHAR_ROBIN')) for c in o.users_collection) and (not o.hide_render or o.animation_data):
    import mathutils
    bb=[o.matrix_world@mathutils.Vector(c) for c in o.bound_box]
    print('O',o.type,repr(o.name),o.hide_render,bool(o.animation_data),[c.name for c in o.users_collection][:1],[round(min(v[i] for v in bb),1) for i in range(3)],[round(max(v[i] for v in bb),1) for i in range(3)],(o.data.type,o.data.energy) if o.type=='LIGHT' else '')
