"""SEG6 round4: father talks with a slightly open mouth (jaw opening scaled to 35%) in S2 f3030-3089 and S5 f3244-3381;
father library re-pointed to the round4 asset (sleeve stripes back, moustache over the mouth). Nothing else changes.
Blender -b SEG6/round3/<x>.blend --disable-autoexec --python-exit-code 1 --python fix_seg6_r4.py -- OUT.blend FATHER_LIB.blend
Every integer frame of the jaw channel is keyed: inside the windows slerp(rest, original, 0.35), outside the original value."""
import bpy, sys
from mathutils import Quaternion as Q
a = sys.argv[sys.argv.index('--') + 1:]; OUT, LIB = a[0], a[1]
K = 0.35
s = bpy.context.scene
FR = next(o for o in s.objects if o.type == 'ARMATURE' and o.name.startswith('FATHER_RIG'))
jaw = next(p for p in FR.pose.bones if p.name.startswith('C_jaw_'))
assert jaw.rotation_mode == 'QUATERNION'
WIN = [(3030, 3089), (3244, 3381)]
frames = list(range(s.frame_start, s.frame_end + 1))
rec = {}
for f in frames:
    s.frame_set(f); rec[f] = (jaw.rotation_quaternion.copy(), jaw.location.copy(), jaw.scale.copy())
mx = 0
for f in frames:
    q, l, sc = rec[f]
    if any(x <= f <= y for x, y in WIN):
        q2 = Q().slerp(q, K); mx = max(mx, q.angle); q = q2
    jaw.rotation_quaternion = q; jaw.location = l; jaw.scale = sc
    for p in ('rotation_quaternion', 'location', 'scale'): jaw.keyframe_insert(p, frame=f)
for L in bpy.data.libraries:
    if L.filepath.endswith('father.blend'): print('RELINK', L.filepath, '->', LIB); L.filepath = LIB; L.reload()
print('FIX1_R4 jaw max open deg before', round(mx * 57.2958, 2), 'after', round(mx * 57.2958 * K, 2))
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True, relative_remap=False)
print('FIX1_R4_DONE')
