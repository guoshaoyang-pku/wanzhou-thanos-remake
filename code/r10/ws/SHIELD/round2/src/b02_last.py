import bpy
from pathlib import Path
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
for f in [1013,1014]:
 s.frame_set(f);c=s.camera;c.data.lens*=1.09;c.data.keyframe_insert('lens',frame=f)
s.frame_set(1052);bpy.context.preferences.filepaths.save_version=0
s.render.filepath=str(O/'frames/f');bpy.ops.wm.save_as_mainfile(filepath=str(O/'SHIELD-r2.blend'))
