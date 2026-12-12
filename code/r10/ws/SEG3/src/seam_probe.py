import bpy,json
from mathutils import Vector
s=bpy.context.scene;s.frame_set(1383);bpy.context.view_layer.update()
r=bpy.data.objects['TITAN_RIG'];root=bpy.data.objects['TITAN_ROOT'];sw=bpy.data.objects['TITAN_SWORD_GRIP']
b=lambda n:next(p for p in r.pose.bones if p.name.startswith(n+'_'))
print('T ROOT',list(root.location),list(root.rotation_quaternion),'scale',list(root.scale),'SWORD',list(sw.matrix_world.translation),list(sw.matrix_world.to_quaternion()),list(sw.matrix_world.to_scale()))
for n in ['head','pelvis','spine_04','hand_r','hand_l','foot_r','foot_l']:print(n,list(r.matrix_world@b(n).head))
for n in ['SB_DRACAENE','SB_DRACAENE_PROP','徳蕾琪娜_arm','德蕾琪娜_arm']:
 o=bpy.data.objects.get(n)
 if o:print(n,list(o.matrix_world.translation),list(o.matrix_world.to_quaternion()))
print('TwoHandGrip',r['TwoHandGrip'])
print('ground',[(o.name,list(o.location),list(o.scale)) for o in s.objects if o.name=='ground'])
print('props',[(o.name,o.type,o.data.name if o.type=='MESH' else '') for o in s.objects if o.name.startswith('TITAN.')])
