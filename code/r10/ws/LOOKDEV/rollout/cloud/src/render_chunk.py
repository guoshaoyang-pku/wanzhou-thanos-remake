# Blender -b X.blend --disable-autoexec --python render_chunk.py -- outdir W H spp FRAMES
# Same settings as r10/src/render_seq.py (EEVEE, W x H, spp TAA samples, shadow_ray_count>=4, PNG RGB),
# FRAMES = "a-b" (inclusive range, rendered as one animation job) or "a,b,c" (list).
# Existing frames are not re-rendered (resume).
import bpy,sys,os,time
a=sys.argv[sys.argv.index('--')+1:]; out=a[0]; W=int(a[1]); H=int(a[2]); spp=int(a[3]); fr=a[4]
s=bpy.context.scene; s.render.resolution_x=W; s.render.resolution_y=H; s.render.resolution_percentage=100
s.eevee.taa_render_samples=spp
try: s.eevee.shadow_ray_count=max(s.eevee.shadow_ray_count,4)
except Exception: pass
s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGB'
os.makedirs(out,exist_ok=True); s.render.use_overwrite=False; s.render.use_placeholder=False
t=time.time()
if '-' in fr:
    f0,f1=map(int,fr.split('-')); s.frame_start=f0; s.frame_end=f1; s.render.filepath=out+'/f_'
    bpy.ops.render.render(animation=True)
else:
    for f in map(int,fr.split(',')):
        p=f'{out}/f_{f:04d}.png'
        if os.path.exists(p): continue
        s.frame_set(f); s.render.filepath=p; bpy.ops.render.render(write_still=True)
print('CHUNK_DONE',fr,round(time.time()-t,1),'s')
