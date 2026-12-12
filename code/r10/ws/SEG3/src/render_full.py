import bpy
from pathlib import Path
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.eevee.taa_render_samples=8
s.frame_start=1384;s.frame_end=1882;s.render.fps=30;s.render.image_settings.file_format='PNG';s.render.filepath=str(O/'frames/f')
bpy.ops.render.render(animation=True)
