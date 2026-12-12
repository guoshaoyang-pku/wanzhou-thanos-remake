# Blender -b X.blend -P inspect_blend.py -- out.json  : dumps scene info relevant to FX placement
import bpy, sys, json
out = sys.argv[sys.argv.index('--') + 1]
s = bpy.context.scene
info = {'engine': s.render.engine, 'frames': [s.frame_start, s.frame_end], 'fps': s.render.fps,
        'view': s.view_settings.view_transform, 'look': s.view_settings.look, 'exposure': s.view_settings.exposure,
        'use_nodes': s.use_nodes, 'markers': [(m.name, m.frame, m.camera.name if m.camera else None) for m in s.timeline_markers],
        'world': s.world.name if s.world else None, 'motion_blur': s.render.use_motion_blur}
try:
    info['eevee'] = {k: getattr(s.eevee, k) for k in ['taa_render_samples', 'use_bloom', 'use_raytracing', 'volumetric_tile_size', 'volumetric_start', 'volumetric_end', 'volumetric_samples'] if hasattr(s.eevee, k)}
except Exception as e:
    info['eevee'] = str(e)
if s.node_tree:
    info['comp'] = [(n.name, n.bl_idname, getattr(n, 'glare_type', None)) for n in s.node_tree.nodes]
info['objects'] = sorted([(o.name, o.type, o.hide_render, bool(o.animation_data and o.animation_data.action), o.parent.name if o.parent else None) for o in list(s.objects) if not o.name.startswith(('TITAN', ))])
pick = ['SEG3 giant star spear', 'SEG3 star spear energy fins', 'SEG3 spatial shock ring 0', 'SEG3 spatial shock ring 1', 'SEG3 slash beam 0', 'SEG3 actual impact point']
cams = [o for o in s.objects if o.type == 'CAMERA']
traj = {}
for f in range(1384, 1883):
    s.frame_set(f)
    d = {'cam': s.camera.name, 'cam_mw': [list(r) for r in s.camera.matrix_world], 'lens': s.camera.data.lens}
    for n in pick:
        o = bpy.data.objects.get(n)
        if o:
            d[n] = {'mw': [list(r) for r in o.matrix_world], 'hide': o.hide_render}
    for n in ['TITAN_ROOT', 'TITAN_SWORD_GRIP']:
        o = bpy.data.objects.get(n)
        if o: d[n] = list(o.matrix_world.translation)
    traj[f] = d
info['traj'] = traj
json.dump(info, open(out, 'w'), indent=0)
print('INSPECT_DONE')
