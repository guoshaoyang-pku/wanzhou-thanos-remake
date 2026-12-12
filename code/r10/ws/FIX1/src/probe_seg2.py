import bpy
from mathutils import Vector as V
s = bpy.context.scene
ov = {o.override_library.reference.name: o for o in s.objects if o.override_library}
ta = ov['TITAN_RIG']
names = [p.name for p in ta.pose.bones]
print('NBONES', len(names))
print('LBONES', [n for n in names if n.endswith('_l') or '_l_' in n or n.lower().endswith('.l')][:200])
paper = bpy.data.objects['R2 paper']
print('PAPER cons', [(c.type, c.subtarget, c.influence) for c in paper.constraints], tuple(paper.location), tuple(paper.rotation_euler))
act = ta.animation_data.action
print('ACT', act.name, len(act.fcurves))
lb = [fc.data_path for fc in act.fcurves if '_l' in fc.data_path and ('hand' in fc.data_path or 'finger' in fc.data_path.lower() or 'thumb' in fc.data_path or 'index' in fc.data_path)]
print('LFC', sorted(set(lb))[:80])
for f in (852, 870, 900, 940, 954):
    s.frame_set(f)
    def w(n): pb = ta.pose.bones[n]; return ta.matrix_world @ pb.head, ta.matrix_world @ pb.tail
    lo = next(p for p in ta.pose.bones if p.name.startswith('lowerarm_l')); h = next(p for p in ta.pose.bones if p.name.startswith('hand_l'))
    a = (ta.matrix_world.to_3x3() @ (lo.tail - lo.head)).normalized(); b = (ta.matrix_world.to_3x3() @ (h.tail - h.head)).normalized()
    print('F', f, 'lowerarm dir', tuple(round(x, 2) for x in a), 'hand dir', tuple(round(x, 2) for x in b), 'angle', round(a.angle(b) * 57.3, 1), 'hand head', tuple(round(x, 3) for x in ta.matrix_world @ h.head), 'paper', tuple(round(x, 3) for x in paper.matrix_world.translation))
    print('   hand rest vs lowerarm rest angle', round((lo.bone.matrix_local.to_3x3() @ V((0,1,0))).angle(h.bone.matrix_local.to_3x3() @ V((0,1,0))) * 57.3, 1))
