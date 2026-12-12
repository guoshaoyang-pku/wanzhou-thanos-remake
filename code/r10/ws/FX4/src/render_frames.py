# Blender -b X.blend -P render_frames.py -- outdir f1,f2,... [W H spp]
import bpy, sys, os
a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]; frames = [int(x) for x in a[1].split(',')]
W = int(a[2]) if len(a) > 2 else 960; H = int(a[3]) if len(a) > 3 else 540; spp = int(a[4]) if len(a) > 4 else 12
s = bpy.context.scene; s.render.resolution_x = W; s.render.resolution_y = H; s.render.resolution_percentage = 100
s.eevee.taa_render_samples = spp
try: s.eevee.shadow_ray_count = max(s.eevee.shadow_ray_count, 4)
except Exception: pass
s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGB'
os.makedirs(out, exist_ok=True)
for f in frames:
    s.frame_set(f); s.render.filepath = '%s/f_%04d.png' % (out, f); bpy.ops.render.render(write_still=True)
