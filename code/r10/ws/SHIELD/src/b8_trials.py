import bpy,sys
from pathlib import Path
from mathutils import Vector
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
s.frame_set(1175);cam=s.camera
for i,(pos,look,lens) in enumerate([
 ((1.75,-.45,1.55),(-.23,.18,.99),34),
 ((1.5,-.65,1.65),(-.23,.16,1.03),36),
 ((1.9,-.95,1.95),(-.22,.22,.94),40),
 ((2.1,-1.15,1.58),(-.17,.16,1.10),42),
 ]):
 cam.location=pos;cam.rotation_quaternion=(Vector(look)-cam.location).to_track_quat('-Z','Y');cam.data.lens=lens
 cam.keyframe_insert('location',frame=1175);cam.keyframe_insert('rotation_quaternion',frame=1175);cam.data.keyframe_insert('lens',frame=1175);s.frame_set(1175);bpy.context.view_layer.update()
 s.render.filepath=str(O/'samples'/f'b8_trial{i}.png');bpy.ops.render.render(write_still=True)
