import bpy,collections
s=bpy.context.scene
print('OBJECTS',len(s.objects),collections.Counter(o.type for o in s.objects))
for o in s.objects:
 if o.type=='ARMATURE':
  C=collections.Counter(c.type for p in o.pose.bones for c in p.constraints);targets=collections.Counter(c.target.name for p in o.pose.bones for c in p.constraints if hasattr(c,'target') and c.target)
  print('ARM',o.name,len(o.pose.bones),C,targets.most_common(15))
  print('drivers',len(o.animation_data.drivers) if o.animation_data else 0)
print('roots',[(o.name,o.type) for o in s.objects if o.parent is None][:30])
print('mesh counts',collections.Counter('rigid' if 'rigid' in o.name.lower() else 'joint' if 'joint' in o.name.lower() else 'other' for o in s.objects if o.type=='MESH'))
print('constraint_targets',collections.Counter(c.target.name for o in s.objects if o.type=='ARMATURE' for p in o.pose.bones for c in p.constraints if hasattr(c,'target') and c.target).most_common(10))
