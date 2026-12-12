import bpy,json
from pathlib import Path
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
ranges=[(990,999,994,.50),(1089,1101,1095,.30),(1116,1154,1135,.55)]
for a,b,k,g in ranges:
 s.frame_set(k);c=s.camera;pos=c.location.copy();q=c.rotation_quaternion.copy();lens=c.data.lens
 old={}
 for f in range(a,b):
  s.frame_set(f);old[f]=(c.location.copy(),c.rotation_quaternion.copy(),c.data.lens)
 for f,(p,r,z) in old.items():
  s.frame_set(f);c.location=pos.lerp(p,g);c.rotation_quaternion=q.slerp(r,g);c.data.lens=lens+(z-lens)*g
  c.keyframe_insert('location',frame=f);c.keyframe_insert('rotation_quaternion',frame=f);c.data.keyframe_insert('lens',frame=f)
s.frame_set(1052);bpy.context.preferences.filepaths.save_version=0
s.render.filepath=str(O/'motion_trial/f');bpy.ops.wm.save_as_mainfile(filepath=str(O/'SHIELD-r2-motion-test.blend'))
for a,b,k,g in ranges:
 for f in range(a,b):
  s.frame_set(f);s.render.filepath=str(O/'motion_trial'/f'f{f:04d}.png');bpy.ops.render.render(write_still=True)
