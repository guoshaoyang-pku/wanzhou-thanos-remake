import bpy,json,math
from pathlib import Path
from mathutils import Vector
O=Path(__file__).resolve().parents[1];r=bpy.data.objects['TITAN_RIG'];sw=bpy.data.objects['TITAN_SWORD_GRIP']
b=lambda n:next(x for x in r.pose.bones if x.name.startswith(n+'_'))
bpy.context.view_layer.update();q=sw.matrix_world.to_quaternion();out={}
for side in 'rl':
 h=b('hand_'+side);e=b('lowerarm_'+side);u=b('upperarm_'+side)
 wh=r.matrix_world@h.head;we=r.matrix_world@e.head;wu=r.matrix_world@u.head
 out[side]={'wrist':list(sw.matrix_world.inverted()@wh),'elbow':list(sw.matrix_world.inverted()@we),'upper':list(sw.matrix_world.inverted()@wu),'wrist_q':list((sw.matrix_world.inverted()@r.matrix_world@h.matrix).to_quaternion()),'elbow_dir':list(q.inverted()@(we-wh).normalized())}
 print(side,out[side])
(O/'grip_calibration.json').write_text(json.dumps(out,indent=2))
