"""Render the original low-angle sword lighting between the existing 30 Hz source frames."""
import hashlib
import json
from pathlib import Path
import sys

import bpy

folder, start, end = sys.argv[sys.argv.index('--') + 1:]
folder, start, end = Path(folder), int(start), int(end)
assert 955 <= start <= end <= 989
sys.path.insert(0, str(Path(__file__).resolve().parent))
from scale_compositor import match_framing
scene = bpy.context.scene
with open(bpy.data.filepath, 'rb') as f:
    source = hashlib.file_digest(f, 'sha256').hexdigest()
assert source == '5eb9dc888b5e5ced0236e8545e896aca89a3944d5860a696788e024af6f7e10c'
assert not scene.get('wanzhou_solar_lighting')
assert all(Path(bpy.path.abspath(lib.filepath, library=lib.parent)).exists() for lib in bpy.data.libraries)
assert scene.render.engine == 'BLENDER_EEVEE_NEXT'
scene.frame_set(start)
camera = scene.camera
assert camera.name == 'B00'
scene.render.resolution_x, scene.render.resolution_y = 3840, 2160
scene.render.resolution_percentage = 100
scene.eevee.taa_render_samples = 64
scene.eevee.shadow_pool_size = '1024'
scene.eevee.shadow_ray_count = max(4, scene.eevee.shadow_ray_count)
match_framing(scene, 3840)
windows = json.loads(scene.get('look5_shadow_windows','[]'))
assert not any(a <= end and b >= start for a,b,scale in windows)
scene.eevee.shadow_resolution_scale = scene.get('look5_shadow_native_default', scene.eevee.shadow_resolution_scale)
for marker in scene.timeline_markers:
    if marker.camera:
        marker.camera = None
scene.camera = camera
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.image_settings.color_depth = '16'
scene.render.image_settings.compression = 15
scene.render.frame_map_old = 1
scene.render.frame_map_new = 2
scene.frame_step = 2
folder.mkdir(parents=True, exist_ok=True)
scene.render.filepath = str(folder/'f_#####')
ticks = list(range(2*start+1, 2*end+2, 2))
scene.frame_end = ticks[-1]
scene.frame_start = ticks[0]
scene.frame_set(ticks[0])
records = {}
def sample(s):
    tick = s.frame_current
    records[tick] = dict(time=s.frame_current_final, camera=s.camera.name)
bpy.app.handlers.render_pre.append(sample)
bpy.ops.render.render(animation=True)
assert set(records) == set(ticks)
assert all(records[t]['time'] == t/2 and records[t]['camera'] == camera.name for t in ticks)
receipt = dict(source=source, lighting='authored source scene', samples=64, size=[3840,2160], frames=records)
(folder.parent/f'odd-{start}-{end}.json').write_text(json.dumps(receipt,indent=1))
print('HERO_SHOT_OK', start, end, source, flush=True)
