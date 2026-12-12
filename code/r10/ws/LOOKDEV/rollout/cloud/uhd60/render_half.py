"""Render the 1/60-second exposures between authored 30 Hz scene frames."""
import json
import os
from pathlib import Path
import struct
import sys
import bpy

out, integers, first, last = sys.argv[sys.argv.index('--')+1:]
out, integers = Path(out), Path(integers)
first, last = int(first), int(last)
s=bpy.context.scene
bound_start,bound_end=s.frame_start,s.frame_end
assert bound_start <= first <= last <= bound_end
assert s.render.engine=='BLENDER_EEVEE_NEXT'
assert all(os.path.isfile(bpy.path.abspath(lib.filepath,library=lib.parent)) for lib in bpy.data.libraries)
width=int(os.environ.get('WANZHOU_TEST_WIDTH','3840'))
s.render.resolution_x=width
s.render.resolution_y=width*9//16
s.render.resolution_percentage=100
s.eevee.taa_render_samples=int(os.environ.get('WANZHOU_TEST_SAMPLES','64'))
s.eevee.shadow_ray_count=max(s.eevee.shadow_ray_count,4)
s.eevee.shadow_pool_size='1024'
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scale_compositor import match_framing
match_framing(s,width)
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.color_depth='16'
s.render.image_settings.compression=15
s.render.use_file_extension=True
s.render.use_placeholder=False
s.render.use_overwrite=True
s.render.use_sequencer=False if not s.sequence_editor else s.render.use_sequencer
windows=json.loads(s.get('look5_shadow_windows','[]'))
default=s.get('look5_shadow_native_default',s.eevee.shadow_resolution_scale)
markers={m.frame for m in s.timeline_markers if m.camera}
pairs=[]
def valid(p):
    if not p.is_file() or p.stat().st_size<100:return False
    with p.open('rb') as fd:
        h=fd.read(29)
        fd.seek(-12,2)
        ending=fd.read()
    return h[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>IIBB',h[16:26])==(width,width*9//16,16,2) and ending[4:8]==b'IEND'
def save(path):
    tmp=path.with_suffix('.partial.png')
    s.render.filepath=str(tmp)
    bpy.ops.render.render(write_still=True)
    if not valid(tmp):raise ValueError(tmp)
    tmp.replace(path)
def link(src,dest):
    if not dest.exists():os.symlink(src.resolve(),dest)
    assert dest.resolve()==src.resolve()
def render_batch():
    from itertools import groupby
    todo=[]
    cache=out.parent/'native-tmp'
    cache.mkdir(exist_ok=True)
    explicit_cam=s.camera
    by_frame=sorted((m.frame,m.camera) for m in s.timeline_markers if m.camera)
    # Resolve the original cameras before changing scene time or marker bindings.
    for frame in range(first,last+1):
        cam=next((c for t,c in reversed(by_frame) if t<=frame),by_frame[0][1] if by_frame else explicit_cam)
        even=integers/f'f_{frame:04d}.png'
        assert valid(even),str(even)
        link(even,out/f'p_{2*frame:05d}.png')
        odd=out/f'p_{2*frame+1:05d}.png'
        hold=frame==bound_end or frame+1 in markers
        scale=next((v for a,b,v in reversed(windows) if a<=frame<=b),default)
        if hold:link(even,odd)
        pairs.append(dict(frame=frame,hold=hold,camera=cam.name))
        todo.append((frame,cam,scale,not hold and not valid(odd)))
    for m in s.timeline_markers:
        if m.camera:m.camera=None
    assert s.render.frame_map_new==s.render.frame_map_old
    s.render.frame_map_old=1
    s.render.frame_map_new=2
    s.frame_step=2
    for (cam,scale,needed),group in groupby(todo,key=lambda r:r[1:]):
        batch=list(group)
        if not needed:continue
        s.camera=cam
        s.eevee.shadow_resolution_scale=scale
        lo,hi=batch[0][0],batch[-1][0]
        s.frame_end=2*hi+1
        s.frame_start=2*lo+1
        s.frame_set(s.frame_start)
        assert abs(s.frame_current_final-(lo+.5))<.001 and s.camera==cam
        s.render.filepath=str(cache/'p_#####')
        bpy.ops.render.render(animation=True)
        for frame,_,_,_ in batch:
            f=cache/f'p_{2*frame+1:05d}.png'
            assert valid(f),str(f)
            f.replace(out/f.name)
        print('HALF_BATCH',lo,hi,cam.name,scale,flush=True)
    (out.parent/'exposures.json').write_text(json.dumps(pairs))

if 'WANZHOU_TEST_WIDTH' not in os.environ and s.render.frame_map_new==s.render.frame_map_old:
    render_batch()
else:
    for frame in range(first,last+1):
        even=integers/f'f_{frame:04d}.png'
        if 'WANZHOU_TEST_WIDTH' in os.environ and not even.exists():
            s.frame_set(frame);save(even)
        assert valid(even),str(even)
        link(even,out/f'p_{2*frame:05d}.png')
        odd=out/f'p_{2*frame+1:05d}.png'
        s.eevee.shadow_resolution_scale=next((scale for a,b,scale in reversed(windows) if a<=frame<=b),default)
        s.frame_set(frame)
        camera=s.camera
        # Do not blend two separate setups across an editorial cut.
        hold=(frame==bound_end or frame+1 in markers)
        if hold:
            link(even,odd)
        else:
            s.frame_set(frame,subframe=.5)
            assert abs(s.frame_current_final-(frame+.5))<.001,(s.frame_current_final,frame)
            assert camera==s.camera
            if not valid(odd):save(odd)
        print('HALF_EXPOSURE',frame,'hold' if hold else 'scene',camera.name,flush=True)
        pairs.append(dict(frame=frame,hold=hold,camera=camera.name))
    (out.parent/'exposures.json').write_text(json.dumps(pairs))
