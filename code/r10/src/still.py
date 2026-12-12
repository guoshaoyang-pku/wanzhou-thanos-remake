# usage: blender -b X.blend --python still.py -- outdir f1,f2,...  (960x540, preview samples; does not save blend)
import bpy,sys,os
a=sys.argv[sys.argv.index('--')+1:]; out=a[0]; fr=[int(x) for x in a[1].split(',')]
s=bpy.context.scene; s.render.resolution_x=960; s.render.resolution_y=540; s.render.resolution_percentage=100
try: s.eevee.taa_render_samples=min(s.eevee.taa_render_samples,8)
except Exception: pass
s.render.image_settings.file_format='JPEG'; os.makedirs(out,exist_ok=True)
for f in fr:
    s.frame_set(f); s.render.filepath=f'{out}/f{f:04d}.jpg'; bpy.ops.render.render(write_still=True)
