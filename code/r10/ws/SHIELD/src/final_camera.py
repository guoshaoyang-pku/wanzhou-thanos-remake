import bpy,math,json
from pathlib import Path
from mathutils import Vector,Euler
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
c=bpy.data.objects['B08']
# Trial 0 preserves source screen direction, unlike reverse-axis trial 2.
# Establish the hero's left-side reveal, with a short camera arc after contact.
for f in range(1166,1185):
 s.frame_set(f);t=(f-1166)/18
 c.location=Vector((1.75,-.45,1.55))+Vector((-.10,.14,.10))*(t-.5)
 q=(Vector((-.23,.18,.99))-c.location).to_track_quat('-Z','Y')
 c.rotation_quaternion=q@Euler((math.radians(-13*(t-.5)),math.radians(12*(t-.5)),math.radians(-4)),'XYZ').to_quaternion()
 c.data.lens=34
 c.keyframe_insert('location',frame=f);c.keyframe_insert('rotation_quaternion',frame=f);c.data.keyframe_insert('lens',frame=f)
s.frame_set(1175);s.render.filepath=str(O/'samples/f1175.png');bpy.ops.render.render(write_still=True)
s.render.filepath=str(O/'frames/f');bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(O/'SHIELD-blocking.blend'))
# Geometry-independent camera patch recorded in separate receipt.
(O/'camera_patch.json').write_text(json.dumps({'B08':'Trial 0 side view, 34mm','frames':[1166,1184]},indent=2))
