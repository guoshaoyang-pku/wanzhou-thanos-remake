# usage: Blender -b IN.blend --disable-autoexec --python render_variant.py -- VARIANT(orig|A|AB) FRAME OUT.png [W H SPP] [npr_json] [grade_json]
# Applies r10/src/npr_heroines.py (A) and r10/src/epic_grade.py (B) in memory, renders one still. Never saves the blend.
import bpy, sys, os, json, time
a = sys.argv[sys.argv.index('--') + 1:]
var, frame, out = a[0], int(a[1]), a[2]
W, H, SPP = (int(a[3]), int(a[4]), int(a[5])) if len(a) > 5 else (1920, 1080, 64)
npr_kw = json.loads(a[6]) if len(a) > 6 and a[6] else {}
grade_kw = json.loads(a[7]) if len(a) > 7 and a[7] else {}
sys.path.insert(0, os.path.expanduser('~/Desktop/workdir/Ideas/wanzhou-thanos-remake/r10/src'))
s = bpy.context.scene
s.frame_set(frame)
t0 = time.time()
if var == 'orig':
    # tiny warm-up render so orig follows the same render sequence as A/AB (which render a calibration frame first).
    # Not required: the apparent A3 offset turned out to be UV smoothing in the subdivision (fixed in npr_heroines).
    r = s.render; keep = (r.resolution_x, r.resolution_y, s.eevee.taa_render_samples)
    r.resolution_x, r.resolution_y, s.eevee.taa_render_samples = 240, 135, 1
    bpy.ops.render.render(write_still=False)
    r.resolution_x, r.resolution_y, s.eevee.taa_render_samples = keep
    s.frame_set(frame)
if 'A' in var:
    import npr_heroines
    npr_kw.setdefault('calib_frames', [frame])
    npr_heroines.apply(s, **npr_kw)
if 'B' in var:
    import epic_grade
    grade_kw.setdefault('calib_frames', [frame])
    epic_grade.apply(s, **grade_kw)
t1 = time.time()
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = W, H, 100
s.eevee.taa_render_samples = SPP
s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGB'
s.render.filepath = out
s.frame_set(frame)
bpy.ops.render.render(write_still=True)
print('RENDER_DONE', json.dumps(dict(variant=var, frame=frame, out=out, setup_s=round(t1 - t0, 1), render_s=round(time.time() - t1, 1))))
