import bpy, numpy as np
O = bpy.data.objects
def pts(rn, mn):
    r = O[rn]; m = O[mn]; co = np.array([v.co[:] for v in m.data.vertices]); L = np.array(r.matrix_world.inverted() @ m.matrix_world)
    return co @ L[:3, :3].T + L[:3, 3]
p = pts('SB_ELDREDA_PROP', '武器_mesh.001')
print('SPEAR profile z: n, x-range, y-range')
for z in np.arange(0, 2.5, .05):
    q = p[(p[:, 2] >= z) & (p[:, 2] < z + .05)]
    if len(q): print('SP %.2f %4d x %.3f..%.3f y %.3f..%.3f' % (z, len(q), q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max()))
p = pts('SB_DRACAENE_PROP', '武器_mesh')
print('SHIELD y histogram (thickness axis)')
for y in np.arange(-.24, .01, .02):
    q = p[(p[:, 1] >= y) & (p[:, 1] < y + .02)]
    if len(q): print('SH y %.2f %4d x %.3f..%.3f z %.3f..%.3f' % (y, len(q), q[:, 0].min(), q[:, 0].max(), q[:, 2].min(), q[:, 2].max()))
print('SHIELD z slices')
for z in np.arange(-1.16, -.1, .05):
    q = p[(p[:, 2] >= z) & (p[:, 2] < z + .05)]
    if len(q): print('SZ %.2f %4d x %.3f..%.3f y %.3f..%.3f' % (z, len(q), q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max()))
p = pts('SB_LINDVERNE_PROP', '武器_mesh.002')
for x in np.arange(-1.3, .2, .05):
    q = p[(p[:, 0] >= x) & (p[:, 0] < x + .05)]
    if len(q): print('LS x %.2f %4d y %.3f..%.3f z %.3f..%.3f' % (x, len(q), q[:, 1].min(), q[:, 1].max(), q[:, 2].min(), q[:, 2].max()))
