import bpy, numpy as np
from mathutils import Vector as V
s = bpy.context.scene; O = bpy.data.objects
sw = O['TITAN_SWORD_GRIP']; ta = O['TITAN_RIG']; root = O['TITAN_ROOT']
body = [o for o in s.objects if o.type == 'MESH' and o.name.startswith('TITAN.') and not o.hide_render]
print('BODY', [o.name for o in body])
print('BONES_R', [p.name for p in ta.pose.bones if p.name.endswith('_r') or '_r_' in p.name][:60])
for f in (1904, 1910, 1916, 1922):
    s.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    c = sw.matrix_world.translation.copy(); cam = s.camera.matrix_world.translation
    ax = (cam - c).normalized()
    pts = []
    for o in body:
        e = o.evaluated_get(dg); n = len(e.data.vertices); co = np.empty(n * 3, np.float32); e.data.vertices.foreach_get('co', co)
        M = np.array(o.matrix_world); p = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; pts.append(p)
    P = np.concatenate(pts); C = np.array(c); A = np.array(ax)
    d = P - C; along = d @ A; perp = np.linalg.norm(d - np.outer(along, A), axis=1)
    m = perp < 1.6
    print('F', f, 'grip', C.round(3), 'axis to cam', A.round(3), 'root fwd', tuple(round(x, 2) for x in (root.matrix_world.to_quaternion() @ V((0, -1, 0)))),
          'max along-axis (toward cam) of body within r1.6:', round(float(along[m].max()), 3), 'n', int(m.sum()),
          'body z range', P[:, 2].min().round(2), P[:, 2].max().round(2), 'head?')
    hd = next(p for p in ta.pose.bones if p.name.startswith('head'))
    print('   head', tuple(round(x, 2) for x in ta.matrix_world @ hd.head), 'cam', tuple(round(x, 2) for x in cam), 'lens', s.camera.data.lens)
