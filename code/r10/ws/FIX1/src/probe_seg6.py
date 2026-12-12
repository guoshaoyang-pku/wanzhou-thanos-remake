import bpy, numpy as np
from mathutils import Vector as V
s = bpy.context.scene; O = bpy.data.objects
s.frame_set(3200)
for rn, mn in [('SB_ELDREDA_PROP', '武器_mesh.001'), ('SB_DRACAENE_PROP', '武器_mesh'), ('SB_LINDVERNE_PROP', '武器_mesh.002')]:
    r = O[rn]; m = O[mn]
    print('PROP', rn, mn, 'cns', [(c.type, c.subtarget) for c in r.constraints], 'mods', [(md.type, getattr(md, 'object', None) and md.object.name) for md in m.modifiers])
    me = m.data; co = np.array([v.co[:] for v in me.vertices]); L = np.array(r.matrix_world.inverted() @ m.matrix_world)
    p = co @ L[:3, :3].T + L[:3, 3]
    print('  bbox (prop-local)', p.min(0).round(3), p.max(0).round(3), 'nverts', len(p))
    mats = [ms.material.name if ms.material else None for ms in m.material_slots]
    fm = np.array([pl.material_index for pl in me.polygons])
    for i, n in enumerate(mats):
        vids = sorted({v for pl in me.polygons if pl.material_index == i for v in pl.vertices})
        if not vids: continue
        q = p[vids]
        print('   MAT', i, n, len(vids), q.min(0).round(3), q.max(0).round(3))
    print('  world', tuple(round(x, 3) for x in r.matrix_world.translation), 'scale', tuple(round(x, 3) for x in r.matrix_world.to_scale()))
for k in ('SB_ELDREDA', 'SB_DRACAENE', 'SB_LINDVERNE'):
    o = O[k]; print('ROOT', k, tuple(round(x, 3) for x in o.matrix_world.translation), tuple(round(x, 3) for x in o.matrix_world.to_euler()), tuple(round(x,3) for x in o.scale))
c = s.camera; print('CAM', c.name, tuple(round(x, 2) for x in c.matrix_world.translation))
