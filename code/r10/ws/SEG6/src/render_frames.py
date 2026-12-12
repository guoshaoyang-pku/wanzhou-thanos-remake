# Blender -b X.blend --python render_frames.py -- outdir spp f1 f2 ...   (960x540 PNG f####.png)
import bpy,sys,os
a=sys.argv[sys.argv.index('--')+1:]; out=a[0]; spp=int(a[1]); fr=[int(x) for x in a[2:]]
s=bpy.context.scene; s.render.resolution_x=960; s.render.resolution_y=540; s.render.resolution_percentage=100
s.eevee.taa_render_samples=spp
try: s.eevee.shadow_ray_count=max(s.eevee.shadow_ray_count,4)
except Exception: pass
s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGB'; os.makedirs(out,exist_ok=True)
for f in fr:
    s.frame_set(f); s.render.filepath='%s/f%04d.png'%(out,f); bpy.ops.render.render(write_still=True)
