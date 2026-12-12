"""Quick review stills with the shot cameras: Blender -b X.blend -P stills.py -- OUTDIR f1,f2,..  (480x270, 4 spp)"""
import bpy,sys,os
a=sys.argv[sys.argv.index('--')+1:];out=a[0];fs=[int(x) for x in a[1].split(',')]
s=bpy.context.scene;s.render.resolution_x=480;s.render.resolution_y=270;s.eevee.taa_render_samples=4
os.makedirs(out,exist_ok=True)
for f in fs:
    s.frame_set(f);s.render.filepath=f'{out}/f_{f:04d}.png';bpy.ops.render.render(write_still=True)
