import bpy,json,math
from pathlib import Path
O=Path(__file__).resolve().parents[1]
r=bpy.data.objects['TITAN_RIG'];s=bpy.data.objects['TITAN_SWORD_GRIP'];root=bpy.data.objects['TITAN_ROOT']
bpy.context.view_layer.update()
def b(n):return next(x for x in r.pose.bones if x.name.startswith(n+'_'))
def mx(m):return [list(a) for a in m]
out={'root_scale':list(root.scale),'rig_scale':list(r.matrix_world.to_scale()),'sword_scale':list(s.matrix_world.to_scale()),'sword_world':mx(s.matrix_world),'twohand':r['TwoHandGrip'],'hands':{},'finger_bases':{}}
for side in 'rl':
 h=b('hand_'+side);w=r.matrix_world@h.matrix;rel=s.matrix_world.inverted()@w
 out['hands'][side]={'wrist_world':mx(w),'sword_local_position':list(rel.translation),'sword_local_q':list(rel.to_quaternion())}
 for p in r.pose.bones:
  if any(p.name.startswith(x+'_') for x in ['index','middle','ring','pinky','thumb']) and '_'+side+'_' in p.name:out['finger_bases'][p.name]=mx(p.matrix_basis)
print(json.dumps(out,indent=1))
(O/'grip-template.json').write_text(json.dumps(out,indent=2))
