"""FIX1-3  SEG5: Lindverne's spinning ring must lie IN the blade plane (saw blade), not perpendicular to it.
Blender -b SEG5/SEG5-r4.blend --disable-autoexec --python-exit-code 1 --python fix_seg5_ring.py -- OUT.blend
Blade (SB_LINDVERNE_PROP local): length along -X, width along Z (+-0.13), thickness along Y (+-0.027) -> blade plane = XZ.
The ring/petal rig 'SEG5 spinning ring / sword-local' was built in its local YZ plane and spins about local X (= blade axis).
Fix: left-multiply every rotation key by Rz(90deg): local X -> prop Y (blade normal), so the ring + petals lie in the XZ
(blade) plane and the existing spin keys now spin about the blade normal. Quaternion keys are mapped by a constant linear
map, so interpolation/timing/speed is identical. Nothing else is touched."""
import bpy, sys, math
from mathutils import Quaternion as Q
out = sys.argv[sys.argv.index('--') + 1:][0]
fx = bpy.data.objects['SEG5 spinning ring / sword-local']
assert fx.get('fix1_ring_plane') is None, 'already fixed'
R = Q((0, 0, 1), math.radians(90))
act = fx.animation_data.action
fcs = {fc.array_index: fc for fc in act.fcurves if fc.data_path == 'rotation_quaternion'}
assert sorted(fcs) == [0, 1, 2, 3]
n = len(fcs[0].keyframe_points)
assert all(len(fcs[i].keyframe_points) == n for i in range(4))
def remap(get, setv):
    for k in range(n):
        q = Q([get(fcs[i].keyframe_points[k]) for i in range(4)])
        q2 = R @ q
        for i in range(4): setv(fcs[i].keyframe_points[k], q2[i])
# same frames on all 4 channels?
for k in range(n):
    assert len({round(fcs[i].keyframe_points[k].co[0], 4) for i in range(4)}) == 1
remap(lambda p: p.co[1], lambda p, v: p.co.__setitem__(1, v))
remap(lambda p: p.handle_left[1], lambda p, v: p.handle_left.__setitem__(1, v))
remap(lambda p: p.handle_right[1], lambda p, v: p.handle_right.__setitem__(1, v))
for fc in fcs.values(): fc.update()
fx.rotation_quaternion = R @ fx.rotation_quaternion
fx['fix1_ring_plane'] = 'Rz90: ring in blade plane (FIX1 2026-12-10)'
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print('FIX5_DONE', n, 'keys remapped')
