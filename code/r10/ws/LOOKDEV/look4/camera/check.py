"""Exercise native look3 / look4 cameras and render identical EEVEE test windows on a farm GPU."""
import bpy, json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import wanzhou_camera

tag=os.environ['CAMERA_TAG']; frames=[int(s) for s in os.environ.get('CAMERA_FRAMES','').split(',') if s]
root=Path(os.environ['CAMERA_OUT'])/tag
scene=bpy.context.scene
def exposure_frames():
    return [(m.frame,m.camera.name) for m in scene.timeline_markers if m.camera]
def trace():
    snap={}
    for f in frames:
        scene.frame_set(f)
        cam=scene.camera
        snap[f]=dict(camera=cam.name,world=[round(x,7) for row in cam.matrix_world for x in row],lens=cam.data.lens,shift=[cam.data.shift_x,cam.data.shift_y])
    return snap
def draw(version):
    if not frames: return
    scene.render.resolution_x=384;scene.render.resolution_y=216;scene.render.resolution_percentage=100
    scene.eevee.taa_render_samples=12
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
    folder=root/version;folder.mkdir(exist_ok=True,parents=True)
    for f in frames:
        dest=folder/f'f_{f:04d}.png'
        if dest.exists():continue
        scene.frame_set(f);scene.render.filepath=str(dest);bpy.ops.render.render(write_still=True)
root.mkdir(exist_ok=True,parents=True)
markers=exposure_frames(); before=trace()
if not os.environ.get('CAMERA_SKIP_BASE'): draw('look3')
result=wanzhou_camera.apply(scene,tag)
after=trace()
assert markers==exposure_frames()
assert all(before[f]['camera']==after[f]['camera'] for f in frames)
double=wanzhou_camera.apply(scene,tag)
assert after==trace()
(root/'camera.json').write_text(json.dumps(dict(report=result,markers=markers,before=before,after=after,idempotence=double),indent=1))
draw('look4')
print('VERIFIED',tag,result,flush=True)
