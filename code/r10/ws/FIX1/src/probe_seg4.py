import bpy, numpy as np
from mathutils import Vector as V
s = bpy.context.scene; O = bpy.data.objects
sw = O['TITAN_SWORD_GRIP']
print('SW', sw.rotation_mode, tuple(sw.location), tuple(sw.scale), sw.animation_data and sw.animation_data.action and sw.animation_data.action.name)
for c in sw.constraints: print(' CNS', c.type, c.name, c.target and c.target.name, c.subtarget, c.influence)
if sw.animation_data and sw.animation_data.action:
    for fc in sw.animation_data.action.fcurves: print(' FC', fc.data_path, fc.array_index, len(fc.keyframe_points))
for n in ('Line001_Sable_0', 'Line003_Sable_0', 'Cylinder001_Empunadura_0'):
    o = O[n]; me = o.data; co = np.array([v.co[:] for v in me.vertices])
    print('MESH', n, len(co), 'local bbox', co.min(0).round(3), co.max(0).round(3), 'parent', o.parent and o.parent.name, 'mats', [m.name for m in me.materials if m])
    Ml = np.array(sw.matrix_world.inverted() @ o.matrix_world); g = co @ Ml[:3, :3].T + Ml[:3, 3]
    print('   in grip space bbox', g.min(0).round(3), g.max(0).round(3))
print('FX4 objs', [o.name for o in s.objects if o.name.startswith('FX4') and ('thanos' in o.name.lower() or 'Sable' in o.name)][:20])
cam = O.get('SEG4_C00')
for f in (1883, 1904, 1906, 1912, 1920, 1922):
    s.frame_set(f)
    ta = O['TITAN_RIG']; hr = next(p for p in ta.pose.bones if p.name.startswith('hand_r'))
    print('F', f, 'cam', s.camera.name, tuple(round(x, 2) for x in s.camera.matrix_world.translation), 'grip', tuple(round(x, 3) for x in sw.matrix_world.translation),
          'scale', tuple(round(x, 3) for x in sw.matrix_world.to_scale()), 'hand_r', tuple(round(x, 3) for x in ta.matrix_world @ hr.head),
          'gripY', tuple(round(x, 2) for x in (sw.matrix_world.to_3x3().normalized() @ V((0, 1, 0)))))
cn = s.node_tree
print('COMP', [(n.bl_idname, n.name) for n in cn.nodes])
