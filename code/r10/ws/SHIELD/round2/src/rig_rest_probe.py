import bpy, math
from mathutils import Vector
r=bpy.data.objects['德蕾琪娜_arm']
for side in ['左','右']:
 print(side)
 for name in ['手首','人指１','人指２','人指３','中指１','中指２','中指３','薬指１','小指１','親指０','親指１','親指２','足首','足ＩＫ','つま先ＩＫ']:
  b=r.data.bones.get(side+name)
  if b:
   print(b.name,'h',tuple(round(x,5) for x in b.head_local),'t',tuple(round(x,5) for x in b.tail_local),'axes',[[round(x,3) for x in b.matrix_local.to_3x3().col[i]] for i in range(3)])
