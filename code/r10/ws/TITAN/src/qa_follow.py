import bpy,pathlib,json,math
from mathutils import Vector,Quaternion
W=pathlib.Path(__file__).resolve().parent.parent
bpy.ops.wm.open_mainfile(filepath=str(W/'pose_f1000.blend'))
a=bpy.data.objects['TITAN_RIG'];s=bpy.data.objects['TITAN_SWORD_GRIP']
def b(p):return next(x for x in a.pose.bones if x.name.startswith(p+'_'))
def update():bpy.context.view_layer.update()
def sample():
 update()
 p=s.matrix_world.translation
 ax=(s.matrix_world.to_3x3()@Vector((0,1,0))).normalized()
 pr=a.matrix_world@b('weapon_r').head;pl=a.matrix_world@b('weapon_l').head
 return dict(right=float((p-pr).length),left=float((p+ax*.28-pl).length),p=list(p),l=list(pl),influences=[c.influence for c in b('lowerarm_l').constraints])
r={'base':sample()}
pb=b('hand_r');pb.rotation_mode='QUATERNION';pb.rotation_quaternion=pb.rotation_quaternion@Quaternion((0,1,0),.12);update();r['wrist_twist_0.12rad']=sample()
a['TwoHandGrip']=0.;a.update_tag();update();r['two_hand_off']=sample()
a['TwoHandGrip']=1.;a.update_tag();update();r['two_hand_on']=sample()
print(json.dumps(r));(W/'follow.json').write_text(json.dumps(r,indent=2))
