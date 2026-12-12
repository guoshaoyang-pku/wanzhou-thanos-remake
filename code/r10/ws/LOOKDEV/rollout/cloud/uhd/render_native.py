"""Apply UHD-only render settings to the already-authored Look4 scene in memory."""
import bpy
import json
import hashlib
import os
from pathlib import Path
import struct
import sys

out, first, last = sys.argv[sys.argv.index('--')+1:]
first, last = int(first), int(last)
scene = bpy.context.scene
assert scene.render.engine == 'BLENDER_EEVEE_NEXT'
assert len(bpy.data.libraries) == sum(os.path.isfile(bpy.path.abspath(lib.filepath, library=lib.parent)) for lib in bpy.data.libraries)
assert scene.frame_start <= first <= last <= scene.frame_end, (first, last, scene.frame_start, scene.frame_end)
scene.render.resolution_x = 3840
scene.render.resolution_y = 2160
scene.render.resolution_percentage = 100
scene.eevee.taa_render_samples = 64
scene.eevee.shadow_ray_count = max(scene.eevee.shadow_ray_count, 4)
scene.eevee.shadow_pool_size = '1024'
sys.path.insert(0, str(Path(__file__).resolve().parent))
from scale_compositor import match_framing
match_framing(scene, scene.render.resolution_x)
assert scene.eevee.shadow_pool_size == '1024'
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.image_settings.color_depth = '16'
scene.render.image_settings.compression = 15
scene.render.use_overwrite = True
scene.render.use_placeholder = False
scene.render.use_file_extension = True
scene.frame_start, scene.frame_end = first, last
scene.render.filepath = str(Path(out) / 'f_')
with open(bpy.data.filepath, 'rb') as source_file:
    scene_sha256=hashlib.file_digest(source_file,'sha256').hexdigest()
print('NATIVE_UHD_CONFIG', json.dumps({'scene': bpy.data.filepath, 'scene_sha256':scene_sha256, 'resolution': [3840,2160], 'samples': 64,
      'pool_mib': 1024, 'png_bits': 16, 'first': first, 'last': last, 'view': scene.view_settings.view_transform,
      'display': scene.display_settings.display_device}),flush=True)
windows=json.loads(scene.get('look5_shadow_windows','[]'))
native_scale=scene.get('look5_shadow_native_default',scene.eevee.shadow_resolution_scale)
cuts=sorted({first,last+1}|{i for lo,hi,scale in windows for i in (lo,hi+1) if first<i<=last})
for a,b in zip(cuts,cuts[1:]):
    scale=next((scale for lo,hi,scale in reversed(windows) if lo<=a<=hi),native_scale)
    scene.eevee.shadow_resolution_scale=scale
    scene.frame_start,scene.frame_end=a,b-1
    print('NATIVE_SHADOW_RANGE',a,b-1,scene.eevee.shadow_resolution_scale,flush=True)
    bpy.ops.render.render(animation=True)
for frame in range(first,last+1):
    with open(Path(out)/f'f_{frame:04d}.png', 'rb') as f:
        header = f.read(29)
    assert header[:8] == b'\x89PNG\r\n\x1a\n' and header[12:16] == b'IHDR'
    assert struct.unpack('>IIBB',header[16:26]) == (3840,2160,16,2), (frame,header)
print('NATIVE_UHD_DONE',first,last,last-first+1,flush=True)
