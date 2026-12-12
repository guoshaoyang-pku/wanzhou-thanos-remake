"""Read-only native evaluated actor BVH pixel masks; independent ablations of environment."""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
s=bpy.context.scene;shot,w=sys.argv[sys.argv.index('--')+1:];w=Path(w)
W,H=320,180
frames=[1,61,106] if shot=='A1' else [20,50,103]
roots=[o for o in s.objects if o.name in ('TITAN_ROOT','TITAN_RIG','TITAN_SWORD_GRIP')]
actors=set(roots)
for o in roots:actors.update(o.children_recursive)
for c in bpy.data.collections:
 if c.name.startswith('TITAN |'):actors.update(c.all_objects)
for f in frames:
 s.frame_set(f);bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get();c=s.camera
 verts=[];faces=[];labels=[]
 for o in sorted(actors,key=lambda o:o.name):
  if o.type!='MESH' or o.hide_render:continue
  e=o.evaluated_get(deps);me=e.to_mesh();start=len(verts)
  verts.extend(e.matrix_world@v.co for v in me.vertices)
  name=o.name
  label=2 if name=='TITAN.face' else 3 if name in ('TITAN.shell.L','TITAN.shell.R') else 5 if name.startswith(('TITAN.shell.Chest','TITAN.shell.Abdomen')) else 4 if name.startswith(('Line001_Sable','Line003_Sable')) else 1
  faces.extend(tuple(start+i for i in p.vertices) for p in me.polygons)
  labels.extend([label]*len(me.polygons));e.to_mesh_clear()
 tree=BVHTree.FromPolygons(verts,faces,all_triangles=False)
 fr=c.data.view_frame(scene=s);xs=[p.x for p in fr];ys=[p.y for p in fr];z=fr[0].z
 origin=c.matrix_world.translation;rot=c.matrix_world.to_3x3();rows=[]
 for iy in range(H):
  row=[]
  for ix in range(W):
   u=(ix+.5)/W;v=1-(iy+.5)/H
   d=(rot@Vector((min(xs)+u*(max(xs)-min(xs)),min(ys)+v*(max(ys)-min(ys)),z))).normalized()
   loc,n,i,dist=tree.ray_cast(origin,d)
   row.append(labels[i] if i is not None else 0)
  rows.append(row)
 gf=f-1 if shot=='A1' else f+228
 (w/'logs'/f'mask_{gf:04}.json').write_text(json.dumps(rows))
 print('MASK',shot,gf,'verts',len(verts),'faces',len(faces),flush=True)
# Render actual visual contributions of soft gas, smoke and fog, same frame.
f=frames[1];s.frame_set(f);bpy.context.view_layer.update()
env=[o for o in s.objects if o.name.startswith('ENV14 ')]
initial={o:o.hide_render for o in env}
for tag,prefix in [('no_fire_volume',('ENV14 soft turbulent fire',)),('no_smoke',('ENV14 dark rising smoke',)),('no_haze',('ENV14 distant feathered dust air','ENV14 warm light bank')),('no_rim',('ENV14 large gold rim','ENV14 high soft left edge','ENV14 directional sun'))]:
 for o in env:o.hide_render=initial[o] or o.name.startswith(prefix)
 s.render.filepath=str(w/'logs'/f'{shot}_{tag}.png');bpy.ops.render.render(write_still=True)
for o in env:o.hide_render=initial[o]
