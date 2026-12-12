import bpy
from pathlib import Path
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
s.render.engine='BLENDER_EEVEE_NEXT';s.eevee.taa_render_samples=8;s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100
s.frame_start=990;s.frame_end=1383;s.render.filepath=str(O/'frames/f');s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
bpy.ops.render.render(animation=True)
