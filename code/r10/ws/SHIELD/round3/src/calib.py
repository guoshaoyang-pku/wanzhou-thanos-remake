import bpy,math,json
from mathutils import Vector
s=bpy.context.scene;T={x:bpy.data.objects['TITAN_REPLACE_'+x] for x in ['head','hips','shoulderL','shoulderR','bootL','bootR','blade']};r=bpy.data.objects['TITAN_RIG'];rt=bpy.data.objects['TITAN_ROOT']
print('LIBS',[(l.name,l.filepath) for l in bpy.data.libraries])
print('overrides',r.override_library.reference.name,r.data.library.filepath)
for f in [990,994,998,999,1006,1013,1015,1020,1052,1095,1108,1116,1130,1135,1154,1165,1175,1203,1204,1232,1249,1260,1262,1276,1313,1360,1383]:
 s.frame_set(f);bpy.context.view_layer.update()
 b=T['blade'];d=b.rotation_quaternion@Vector((0,0,1));g=b.location+d*1.1*1.405
 print(f,'tip',tuple(round(x,2) for x in b.location),'d',tuple(round(x,2) for x in d),'grip',tuple(round(x,2) for x in g),'hip',tuple(round(x,2) for x in T['hips'].location),'head',tuple(round(x,2) for x in T['head'].location),'feet',[(round(T[k].location.x,2),round(T[k].location.y,2),round(T[k].location.z,2)) for k in ['bootL','bootR']])
