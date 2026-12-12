"""Build a portable, editable revision from the farm's frozen look2 pack."""

import json
import os
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wanzhou_highlights
import wanzhou_revision

with open(os.environ['WANZHOU_SHOT_TABLE'], encoding='utf-8') as source:
    table = json.load(source)
target = Path(os.environ['WANZHOU_REVIEW_SCENE'])
tag = table['tag']
scene = bpy.context.scene
wanzhou_highlights.apply(scene, table['npr'])
report = wanzhou_revision.apply(scene, tag)
scene.frame_set(870 if tag == 'SEG2' else 1312 if tag == 'SHIELD' else table['range'][0])
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.eevee.taa_render_samples = 64
scene.eevee.shadow_ray_count = max(scene.eevee.shadow_ray_count, 4)
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.filepath = bpy.path.relpath(str(target.parent.parent / 'renders' / tag / 'f_'))
for lib in bpy.data.libraries:
    if not lib.parent:
        lib.filepath = bpy.path.relpath(str(Path(bpy.path.abspath(lib.filepath)).resolve(strict=True)))
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True, relative_remap=True)
print('REVIEW_SCENE_OK', tag, json.dumps(report, default=str, ensure_ascii=False))
