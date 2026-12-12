import bpy,sys,json,time
from pathlib import Path
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
mode=sys.argv[-1];assert mode in ('sample','full')
fs=[2516,2556,2640,2744,2852,2940] if mode=='sample' else list(range(2492,2980))
dst=O/('samples' if mode=='sample' else 'frames');dst.mkdir(exist_ok=True)
s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.eevee.taa_render_samples=8
cuts=[2492,2536,2605,2685,2799,2888,2919,2980]
cams=sorted((m.frame,m.camera) for m in s.timeline_markers if m.camera)
assert [f for f,c in cams]==cuts[:-1]
t=time.monotonic();r=[]
for f in fs:
 s.frame_set(f);s.camera=next(c for n,c in reversed(cams) if n<=f)
 s.render.filepath=str(dst/f'f{f:04d}.png');assert 'FINISHED' in bpy.ops.render.render(write_still=True)
 r.append({'f':f,'camera':s.camera.name,'path':str(s.render.filepath)})
 if len(r)%30==0 or mode=='sample':print('RENDER',f,len(r),round(time.monotonic()-t,2),flush=True)
(O/f'{mode}-receipt.json').write_text(json.dumps({'frames':r,'elapsed':time.monotonic()-t,'engine':s.render.engine,'spp':s.eevee.taa_render_samples},indent=2))
