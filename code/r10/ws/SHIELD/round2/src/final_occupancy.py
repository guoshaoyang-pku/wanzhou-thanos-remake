"""Local camera tweaks for B02/B06 from visible silhouette readback; no pose changes."""
import bpy, math,json
from mathutils import Vector,Quaternion
from pathlib import Path
O=Path(__file__).resolve().parents[1];s=bpy.context.scene;V=Vector
# Candidate B2: preserve shoulder/head within frame, allow legs to leave bottom, no false height claim.
# Camera height same 0.65m; target focal length 52.5.
for f in range(1013,1015):
 s.frame_set(f);c=s.camera;q=c.rotation_quaternion.copy()
 c.rotation_quaternion=q@Quaternion((0,1,0),math.radians(2.0))
 c.data.lens*=1.56
 c.keyframe_insert('rotation_quaternion',frame=f);c.data.keyframe_insert('lens',frame=f)
for f in range(1116,1154):
 s.frame_set(f);c=s.camera;c.data.lens*=1.115
 c.data.keyframe_insert('lens',frame=f)
bpy.context.preferences.filepaths.save_version=0;s.frame_set(1052);s.render.filepath=str(O/'frames/f')
bpy.ops.wm.save_as_mainfile(filepath=str(O/'SHIELD-r2.blend'))
(O/'occupancy_patch.json').write_text(json.dumps({'B02_focal_multiplier':1.56,'B02_local_y_degrees':2.0,'B06_focal_multiplier':1.115},indent=2))
for f in [1014,1135]:
 s.frame_set(f);s.render.filepath=str(O/'samples'/f'occupancy_{f}.png');bpy.ops.render.render(write_still=True)
