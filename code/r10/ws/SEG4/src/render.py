import bpy,sys,json,time
from pathlib import Path
W=Path(__file__).resolve().parents[1];S=bpy.context.scene
assert (S.frame_start,S.frame_end,S.render.fps,S.render.fps_base)==(1883,2491,30,1)
assert S.render.engine=='BLENDER_EEVEE_NEXT'
assert (S.render.resolution_x,S.render.resolution_y,S.render.resolution_percentage)==(960,540,100)
assert S.eevee.taa_render_samples<=12
try:S.eevee.shadow_ray_count=max(S.eevee.shadow_ray_count,4)
except AttributeError:pass
assert not any(x.source in ('MOVIE','SEQUENCE') for x in bpy.data.images)
assert not any(x.type in ('IMAGE','MOVIECLIP') for x in S.node_tree.nodes)
assert all(o.type!='MESH' or not any(i in o.name.lower() for i in ('gauntlet','gem')) or o.hide_render for o in S.objects)
q=json.loads((W/'src/shots.json').read_text());markers={x.frame:x.camera.name for x in S.timeline_markers}
assert markers=={x['a']:'SEG4_'+x['id'] for x in q},markers
if '--full' in sys.argv:
 start=time.monotonic()
 S.render.filepath=str(W/'frames/f_')
 bpy.ops.render.render(animation=True)
 print('FULL_WALL',time.monotonic()-start,flush=True)
else:
 for f in [1900,1945,2072,2252,2342,2472]:
  S.frame_set(f);bpy.context.view_layer.update()
  assert S.camera.name==next('SEG4_'+x['id'] for x in q if x['a']<=f<x['b'])
  S.render.filepath=str(W/'samples'/f'f_{f:04d}.png')
  start=time.monotonic();bpy.ops.render.render(write_still=True);print('SAMPLE',f,time.monotonic()-start,flush=True)
