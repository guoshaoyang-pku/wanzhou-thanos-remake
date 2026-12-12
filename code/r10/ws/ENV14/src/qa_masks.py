"""Diagnostic only; never save or change the candidate. Native rays identify actor pixels, plus ablated fire/smoke witnesses."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
s=bpy.context.scene
shot,w=sys.argv[sys.argv.index('--')+1:];w=Path(w)
frames=[1,61,106] if shot=='A1' else [20,50,103]
W,H=160,90
for f in frames:
 s.frame_set(f);bpy.context.view_layer.update()
 deps=bpy.context.evaluated_depsgraph_get();c=s.camera
 # Render masks from scene rays at the centers of 6x6-pixel blocks. For actor only,
 # all environment additions are behind the actor and the original terrain is untouched.
 fr=c.data.view_frame(scene=s);xs=[p.x for p in fr];ys=[p.y for p in fr];z=fr[0].z
 r=[];origin=c.matrix_world.translation;rot=c.matrix_world.to_3x3()
 for iy in range(H):
  row=[]
  for ix in range(W):
   u=(ix+.5)/W;v=1-(iy+.5)/H
   d=(rot@Vector((min(xs)+u*(max(xs)-min(xs)),min(ys)+v*(max(ys)-min(ys)),z))).normalized()
   hit,loc,n,idx,o,m=s.ray_cast(deps,origin,d)
   name=o.name if hit else ''
   is_actor=hit and any(q.name.startswith('TITAN |') for q in o.users_collection)
   row.append(2 if name=='TITAN.face' else 3 if name.startswith('TITAN.shell.') else 4 if name.startswith(('Line001_Sable','Line003_Sable')) else 1 if is_actor else 0)
  r.append(row)
 globalf=f-1 if shot=='A1' else f+228
 (w/'logs'/f'mask_{globalf:04}.json').write_text(json.dumps(r))
 print('MASK',shot,globalf,flush=True)
# Smoke/fire A/B at middle frame, no file edits to candidate.
f=frames[1];s.frame_set(f);bpy.context.view_layer.update();gf=f-1 if shot=='A1' else f+228
allenv=[o for o in s.objects if o.name.startswith('ENV14 ')]
s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.eevee.taa_render_samples=12
for key,names in [('no_smoke',['ENV14 dark rising smoke']),('no_fire',['ENV14 fire lobe','ENV14 distant ember light']),('no_haze',['ENV14 distant feathered dust air','ENV14 warm light bank'])]:
 for o in allenv:o.hide_render=any(o.name.startswith(n) for n in names)
 s.render.filepath=str(w/'logs'/f'{shot}_{key}.png')
 bpy.ops.render.render(write_still=True)
for o in allenv:o.hide_render=False
