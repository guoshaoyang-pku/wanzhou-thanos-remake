import bpy
from mathutils import Vector as V
s=bpy.context.scene;O=bpy.data.objects
over={o.override_library.reference.name:o for o in s.objects if o.override_library}
ta=over['TITAN_RIG']
def tb(n):return next(p for p in ta.pose.bones if p.name==n or p.name.startswith(n+'_'))
s.frame_set(607)
A=ta.matrix_world
print('TAMW',[list(map(lambda x:round(x,4),r)) for r in A])
for n in ['pelvis','spine_01','spine_05','neck_01','head','clavicle_r','upperarm_r','lowerarm_r','hand_r','upperarm_l','lowerarm_l','hand_l','CTRL_Grip_L','thigh_r','calf_r','foot_r']:
  p=tb(n);print('TB',n,[round(x,3) for x in A@p.head],[round(x,3) for x in A@p.tail],p.rotation_mode)
sw=over['TITAN_SWORD_GRIP'];h=tb('hand_r');K=(A@h.matrix).inverted()@sw.matrix_world
s.frame_set(640);K2=(ta.matrix_world@tb('hand_r').matrix).inverted()@sw.matrix_world
print('KDIFF',max(abs(K[i][j]-K2[i][j]) for i in range(4) for j in range(4)))
print('LIGHT',[(fc.data_path,fc.array_index) for fc in O['R10 collision local blue'].animation_data.action.fcurves],O['R10 collision local blue'].data.animation_data and [(fc.data_path) for fc in O['R10 collision local blue'].data.animation_data.action.fcurves])
ha=O['艾尔妲_arm'];print('HAMW',[list(map(lambda x:round(x,4),r)) for r in ha.matrix_world],ha.parent.name)
for n in ['右腕','右ひじ','右手首','左腕','左ひじ','左手首','上半身','頭','右足ＩＫ','右つま先ＩＫ','右足','右ひざ','右足首']:
  p=ha.pose.bones[n];print('HB',n,p.rotation_mode,round(p.bone.length,3),[round(x,3) for x in ha.matrix_world@p.head],[round(x,3) for x in ha.matrix_world@p.tail],p.parent.name if p.parent else None)
hd=O['CLASH/primary_right_grip_driver'];print('HD',hd.rotation_mode,hd.parent)
c=O['C low wide follow'];print('CAM',c.rotation_mode,c.data.lens,c.data.sensor_fit,c.data.sensor_width,c.data.name,c.data.users)
print('RES',s.render.resolution_x,s.render.resolution_y,s.render.fps)
print('HERO',O['SB_ELDREDA'].rotation_mode,list(O['SB_ELDREDA'].rotation_quaternion))
