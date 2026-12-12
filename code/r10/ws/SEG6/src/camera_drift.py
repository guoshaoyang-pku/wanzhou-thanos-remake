"""Add lateral camera drift (pure translation along camera-local X, linear in time) so per-shot image motion
matches the source (phase-correlation medians: S1 1.08, S2 1.44, S4 1.76, S5 0.29 %W/s). Idempotent: the applied
amount is stored on the camera and only the difference is added. Blender -b SEG6.blend --python camera_drift.py"""
import bpy
from mathutils import Vector as V
DRIFT = {'S1': (2980, 3027, .045), 'S2': (3036, 3089, .17), 'S4': (3128, 3243, .39), 'S5': (3244, 3381, .05)}  # metres over span
for c in [o for o in bpy.context.scene.objects if o.type == 'CAMERA']:
    tag = c.name.split()[0]
    if tag not in DRIFT: continue
    a, b, d_total = DRIFT[tag]; done = c.get('drift_m', .03 if tag == 'S1' else (.34 if tag == 'S4' else (.17 if tag == 'S2' else .05)) if c.get('drift_done') else 0.0)
    d = d_total - done
    if abs(d) < 1e-6: continue
    fcs = c.animation_data.action.fcurves
    keys = sorted(set(int(k.co.x) for fc in fcs if fc.data_path == 'location' for k in fc.keyframe_points))
    keys = sorted(set(keys + list(range(a, b + 1, 6)) + [b]))   # dense keys => linear drift between sparse anchors
    base = {}
    for f in keys:
        bpy.context.scene.frame_set(f); base[f] = (c.location.copy(), (c.matrix_world.to_3x3().normalized() @ V((1, 0, 0))))
    for f in keys:
        u = min(max((f - a) / (b - a), 0), 1); loc, right = base[f]
        c.location = loc + right * d * u; c.keyframe_insert('location', frame=f)
    c['drift_m'] = d_total
    print('DRIFT', c.name, d_total)
bpy.ops.wm.save_mainfile()
