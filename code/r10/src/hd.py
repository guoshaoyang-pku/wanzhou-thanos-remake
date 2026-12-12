"""HD reverse render from the locked .blend. Keeps camera and editorial timing intact."""
from pathlib import Path
import sys, bpy
s=bpy.context.scene
p=Path(sys.argv[sys.argv.index('--')+1])
p.mkdir(parents=True,exist_ok=True)
assert s.frame_start==1 and s.frame_end==48 and s.render.fps==30
assert abs(s.camera.data.lens-28)<1e-6
assert s.render.resolution_x==910 and s.render.resolution_y==512
assert s.render.pixel_aspect_x==s.render.pixel_aspect_y==1
s.render.resolution_x=1920
s.render.resolution_y=1080
s.render.resolution_percentage=100
# Lossless intermediate files; no changes to original .blend or camera.
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.compression=6
s.render.filepath=str(p/'f_')
if 'canary' in sys.argv:
    s.frame_set(23);s.render.filepath=str(p/'canary.png');bpy.ops.render.render(write_still=True)
else:bpy.ops.render.render(animation=True)
