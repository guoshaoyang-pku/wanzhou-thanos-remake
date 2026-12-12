# Blender -b X.blend --python render_range.py -- outdir W H spp f0 f1 [step]   (same settings as r10/src/render_seq.py, subset of frames)
import bpy, sys, os
a = sys.argv[sys.argv.index('--') + 1:]
out, W, H, spp, f0, f1 = a[0], int(a[1]), int(a[2]), int(a[3]), int(a[4]), int(a[5]); step = int(a[6]) if len(a) > 6 else 1
s = bpy.context.scene; s.render.resolution_x = W; s.render.resolution_y = H; s.render.resolution_percentage = 100
s.eevee.taa_render_samples = spp
try: s.eevee.shadow_ray_count = max(s.eevee.shadow_ray_count, 4)
except Exception: pass
s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGB'
os.makedirs(out, exist_ok=True)
s.frame_start, s.frame_end, s.frame_step = f0, f1, step
s.render.filepath = out + '/f_'
bpy.ops.render.render(animation=True)
