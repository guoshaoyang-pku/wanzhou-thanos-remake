import bpy,math,json
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
r=bpy.data.objects['TITAN_RIG'];hr=bpy.data.objects['德蕾琪娜_arm'];S=bpy.data.objects['SB_DRACAENE_PROP']
V=Vector
def head(r,name):return r.matrix_world@next(p for p in r.pose.bones if p.name.startswith(name)).head
spec={
1052:[((-.80,-2.75,.48),(-.38,.32,1.25),38),((-.55,-2.9,.48),(-.28,.40,1.22),40),((-.85,-2.50,.48),(-.36,.35,1.14),37)],
1135:[((1.35,-2.12,.70),(.08,.63,1.56),32),((.78,-1.90,.70),(.06,.62,1.49),32),((1.75,-2.38,.70),(.15,.75,1.54),35),((.95,-2.40,.70),(.03,.65,1.48),35)],
1006:[((.52,-1.65,.28),(.65,2.0,2.25),29),((.54,-2.22,.28),(.55,2.0,2.35),32)],
1203:[((1.15,-.80,.36),(.25,1.3,2.13),31),((1.45,-.50,.36),(.36,1.3,2.25),33)],
1360:[((1.10,-2.35,.30),(.72,1.0,1.89),32),((1.35,-2.60,.30),(.72,.99,1.97),34)]
}
# Use R3 pose sample frames. Only shots that need a new asset fitting trial.
for f,choices in spec.items():
 s.frame_set(f);bpy.context.view_layer.update();c=s.camera
 for j,(pos,look,lens) in enumerate(choices):
  c.location=pos;c.rotation_mode='QUATERNION';c.rotation_quaternion=(V(look)-V(pos)).to_track_quat('-Z','Y');c.data.lens=lens
  c.keyframe_insert('location',frame=f);c.keyframe_insert('rotation_quaternion',frame=f);c.data.keyframe_insert('lens',frame=f)
  s.frame_set(f);bpy.context.view_layer.update()
  s.render.filepath=str(O/'samples'/f'ct_{f}_{j}.png');bpy.ops.render.render(write_still=True)
  def uv(p):a=world_to_camera_view(s,c,p);return [round(a.x,3),round(1-a.y,3)]
  print('CAM',f,j,'H',uv(hr.matrix_world@hr.pose.bones['頭'].head),'T',uv(head(r,'head_')),'S',uv(S.matrix_world@V((0,0,-.6287))),flush=True)
