import bpy,math,json
from pathlib import Path
from mathutils import Vector,Quaternion
O=Path(__file__).resolve().parents[1];s=bpy.context.scene;V=Vector
# B4 observed actual sword plate crossing. Move camera behind the sword's near clip,
# increase focal length to preserve close-up and retain silver petals at right.
c=bpy.data.objects['B04'];loc=V((.31676996,3.4808743,3.15));look=V((-.43,.20,.69216));q=(look-loc).to_track_quat('-Z','Y')
for f in range(1089,1101):
 s.frame_set(f);t=f-1095;c.location=loc
 c.rotation_quaternion=q@Quaternion((0,1,0),math.radians(.24*t))@Quaternion((1,0,0),math.radians(.11*t))
 c.data.lens=74
 c.keyframe_insert('location',frame=f);c.keyframe_insert('rotation_quaternion',frame=f);c.data.keyframe_insert('lens',frame=f)
# B3 restore tiny reference pan instead of static phase-correlation result.
c=bpy.data.objects['B03']
for f in range(1015,1089):
 s.frame_set(f);c.rotation_quaternion=c.rotation_quaternion@Quaternion((0,1,0),math.radians(.18*(f-1052)));c.keyframe_insert('rotation_quaternion',frame=f)
# B5 soften the arc just enough; retain exact physical shield front orientation.
c=bpy.data.objects['B05'];s.frame_set(1108);l0=c.location.copy();q0=c.rotation_quaternion.copy();z0=c.data.lens
for f in range(1101,1116):
 s.frame_set(f);c.location=l0.lerp(c.location,.90);c.rotation_quaternion=q0.slerp(c.rotation_quaternion,.90);c.data.lens=z0+(c.data.lens-z0)*.90
 c.keyframe_insert('location',frame=f);c.keyframe_insert('rotation_quaternion',frame=f);c.data.keyframe_insert('lens',frame=f)
s.frame_set(1052);bpy.context.preferences.filepaths.save_version=0;s.render.filepath=str(O/'frames/f')
bpy.ops.wm.save_as_mainfile(filepath=str(O/'SHIELD-r3.blend'))
for f in list(range(1015,1089))+list(range(1089,1116)):
 s.frame_set(f);s.render.filepath=str(O/'frames'/f'f{f:04d}.png');bpy.ops.render.render(write_still=True)
print('POLISH101_OK',flush=True)
