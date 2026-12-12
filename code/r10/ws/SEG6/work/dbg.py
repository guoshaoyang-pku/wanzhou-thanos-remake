import bpy
s=bpy.context.scene; a=[o for o in s.objects if o.type=='ARMATURE' and o.name.startswith('FATHER')][0]
print('ARM',a.name, a.override_library is not None)
for f in (3060,3260,3300,3320):
    s.frame_set(f)
    for n in ('upperarm_r_67_61','lowerarm_r_64_62','upperarm_l_39_33'):
        p=a.pose.bones[n]; d=(a.matrix_world.to_3x3()@(p.tail-p.head)).normalized(); print(f,n,[round(x,2) for x in d], [round(x,3) for x in p.rotation_quaternion])
ad=a.animation_data; print('ACT',ad.action.name if ad and ad.action else None, len(ad.action.fcurves) if ad and ad.action else 0)
fc=[c for c in ad.action.fcurves if 'upperarm_r_67_61' in c.data_path]
for c in fc[:4]: print(c.data_path,c.array_index,[(round(k.co.x),round(k.co.y,3)) for k in c.keyframe_points][-8:])
