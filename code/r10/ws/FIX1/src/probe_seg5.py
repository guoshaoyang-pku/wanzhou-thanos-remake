import bpy, numpy as np
from mathutils import Vector as V
s = bpy.context.scene; B = bpy.data.objects
fx = B['SEG5 spinning ring / sword-local']; pr = B['SB_LINDVERNE_PROP']; pm = B['武器_mesh']
print('fx loc', tuple(fx.location), fx.rotation_mode, tuple(fx.rotation_quaternion), tuple(fx.scale))
for fc in fx.animation_data.action.fcurves:
    k = fc.keyframe_points
    print('FC', fc.data_path, fc.array_index, len(k), [(round(p.co[0]), round(p.co[1], 3)) for p in list(k)[:4]], '...', [(round(p.co[0]), round(p.co[1], 3)) for p in list(k)[-2:]])
for c in fx.children:
    a = c.animation_data and c.animation_data.action
    print('CH', c.name, tuple(round(x, 3) for x in c.location), tuple(round(x, 3) for x in c.rotation_euler), tuple(round(x,3) for x in c.scale), [ (fc.data_path, [(round(p.co[0]), p.co[1]) for p in fc.keyframe_points][:8]) for fc in a.fcurves] if a else None)
for f in (2690, 2720, 2740):
    s.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); e = pm.evaluated_get(dg); n = len(e.data.vertices)
    co = np.empty(n * 3, np.float32); e.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(pr.matrix_world.inverted() @ pm.matrix_world)
    loc = co @ M[:3, :3].T + M[:3, 3]
    sel = loc[(loc[:, 0] < -1.0) & (loc[:, 0] > -1.45)]
    print('F', f, 'pm hide', pm.hide_render, 'fx children hide', [c.hide_render for c in fx.children][:2], 'prop-local mesh bbox', loc.min(0).round(3), loc.max(0).round(3), 'blade slice near fx', sel.min(0).round(3) if len(sel) else None, sel.max(0).round(3) if len(sel) else None)
    print('  fx world', tuple(round(x, 3) for x in fx.matrix_world.translation), 'fx rot', tuple(round(x, 3) for x in fx.rotation_quaternion))
