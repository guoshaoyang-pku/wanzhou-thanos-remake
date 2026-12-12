# Blender -b X.blend --python render_seq.py -- outdir [W H samples]   -> PNG f_0001.. at preview res
import bpy,sys,os
a=sys.argv[sys.argv.index('--')+1:]; out=a[0]; W=int(a[1]) if len(a)>1 else 960; H=int(a[2]) if len(a)>2 else 540; spp=int(a[3]) if len(a)>3 else 12
s=bpy.context.scene; s.render.resolution_x=W; s.render.resolution_y=H; s.render.resolution_percentage=100
s.eevee.taa_render_samples=spp
# TITAN grain fix (2026-12-09): soft-shadow noise on armor needs more shadow rays
try: s.eevee.shadow_ray_count=max(s.eevee.shadow_ray_count,4)
except Exception: pass
s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGB'
os.makedirs(out,exist_ok=True); s.render.filepath=out+'/f_'
bpy.ops.render.render(animation=True)
