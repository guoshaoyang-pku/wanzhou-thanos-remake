"""One-off equivalent of build.py's corrected shield grip (0.45,0.10,-0.63)->(0.45,-0.12,-0.63) applied to an
already-built blend: basis' = basis @ T(gp_old - gp_new). Not needed after a fresh rebuild."""
import bpy
from mathutils import Vector as V, Matrix as M
s = bpy.context.scene; r = s.objects['SB_DRACAENE_PROP']
if not r.get('grip_patched'):
    d = V((0, 0.10 - (-0.12), 0))
    fcs = r.animation_data.action.fcurves
    keys = sorted(set(int(k.co.x) for fc in fcs if fc.data_path == 'location' for k in fc.keyframe_points))
    for f in keys:
        s.frame_set(f); b = r.matrix_basis.copy(); r.matrix_basis = b @ M.Translation(d)
        r.keyframe_insert('location', frame=f)
    r['grip_patched'] = 1; print('PATCHED', len(keys))
bpy.ops.wm.save_mainfile()
