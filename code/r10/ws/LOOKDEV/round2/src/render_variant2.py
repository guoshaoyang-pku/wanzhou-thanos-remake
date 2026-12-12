# usage: blender -b IN.blend --disable-autoexec --python render_variant2.py -- VARIANT FRAME OUT.png [W H SPP] [json_params]
# VARIANT: orig | r1AB (round-1 npr+grade, frozen copies in ./r1) | N (new npr) | NLG (new npr + epic_light + epic_grade)
# json_params: {"npr":{...},"light":{...},"grade":{...}} per-shot overrides. Never saves the blend.
# Script paths are resolved relative to this file so the same tree works on the Mac and on the remote mirror.
import bpy, sys, os, json, time, importlib
a = sys.argv[sys.argv.index('--') + 1:]
var, frame, out = a[0], int(a[1]), a[2]
W, H, SPP = (int(a[3]), int(a[4]), int(a[5])) if len(a) > 5 else (1920, 1080, 64)
prm = json.loads(a[6]) if len(a) > 6 and a[6] else {}
here = os.path.dirname(os.path.abspath(__file__))
src_new = os.path.normpath(os.path.join(here, '../../../../src'))
src_r1 = os.path.join(here, 'r1')
sys.path.insert(0, src_r1 if var == 'r1AB' else src_new)
s = bpy.context.scene
s.frame_set(frame)
t0 = time.time(); rep = {}
if var != 'orig':
    import npr_heroines
    kw = dict(prm.get('npr', {})); kw.setdefault('calib_frames', [frame])
    rep['npr'] = npr_heroines.apply(s, **kw).get('lref')
if var == 'NLG':
    import epic_light
    kw = dict(prm.get('light', {})); kw.setdefault('frames', [frame])
    rep['light'] = epic_light.apply(s, **kw)
if var in ('r1AB', 'NLG'):
    import epic_grade
    kw = dict(prm.get('grade', {})); kw.setdefault('calib_frames', [frame])
    if var == 'NLG':
        kw.setdefault('ghosts', 1.0); kw.setdefault('streak', 0.5); kw.setdefault('contrast', 1.0)
    epic_grade.apply(s, **kw)
t1 = time.time()
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = W, H, 100
s.eevee.taa_render_samples = SPP
try: s.eevee.shadow_ray_count = max(s.eevee.shadow_ray_count, 4)   # same as cloud/src/render_chunk.py
except Exception: pass
s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGB'
s.render.filepath = out
s.frame_set(frame)
bpy.ops.render.render(write_still=True)
print('RENDER_DONE', json.dumps(dict(variant=var, frame=frame, out=out, setup_s=round(t1 - t0, 1), render_s=round(time.time() - t1, 1), rep=rep), default=str))
