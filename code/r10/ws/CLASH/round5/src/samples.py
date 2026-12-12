# Blender -b X.blend --python src/samples.py -- outdir f1,f2,... [W H spp]
import bpy,sys,os
a=sys.argv[sys.argv.index('--')+1:];out=a[0];fs=[int(x) for x in a[1].split(',')]
W=int(a[2]) if len(a)>2 else 480;H=int(a[3]) if len(a)>3 else 270;spp=int(a[4]) if len(a)>4 else 4
s=bpy.context.scene;s.render.resolution_x=W;s.render.resolution_y=H;s.render.resolution_percentage=100;s.eevee.taa_render_samples=spp
os.makedirs(out,exist_ok=True)
for f in fs:
 s.frame_set(f);s.render.filepath=f'{out}/f_{f:04d}.png';bpy.ops.render.render(write_still=True)
